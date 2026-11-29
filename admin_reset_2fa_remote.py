#!/usr/bin/env python3
"""Idempotently add admin reset-cloud-password support to the VPS source tree."""
import os
import re
from pathlib import Path

ROOT = Path(os.environ.get("KG_SERVER_SRC", "/root/gramsrv-src"))


def must_replace(text, old, new, label):
    count = text.count(old)
    if count != 1:
        raise SystemExit("anchor %s: expected 1 occurrence, got %d" % (label, count))
    return text.replace(old, new, 1)


def after_function(text, signature, block, label):
    start = re.search(signature, text, re.M)
    if not start:
        raise SystemExit("anchor %s: function not found" % label)
    next_func = re.search(r"^func ", text[start.end():], re.M)
    if not next_func:
        raise SystemExit("anchor %s: next function not found" % label)
    pos = start.end() + next_func.start()
    return text[:pos] + block + "\n" + text[pos:]


def patch_account_service(text):
    anchor = "// GetPasswordSettings validates the password and returns private 2FA settings."
    block = """// ClearCloudPassword removes the 2FA/cloud-password factor for admin recovery.
// The login email is preserved so the user can still sign in and recover access;
// all SRP material, the password hint and the 2FA recovery email are cleared.
func (s *Service) ClearCloudPassword(ctx context.Context, userID int64) error {
    if s == nil || s.passwords == nil || userID == 0 {
        return fmt.Errorf("password store not configured")
    }
    settings, err := s.GetPasswordWithoutRefresh(ctx, userID)
    if err != nil {
        return err
    }
    settings.HasPassword = false
    settings.HasRecovery = false
    settings.CurrentAlgo = nil
    settings.SRPB = nil
    settings.SRPID = 0
    settings.Hint = ""
    settings.EmailUnconfirmedPattern = ""
    settings.RecoveryEmail = ""
    settings.NewAlgo = domain.PasswordKDFAlgo{}
    settings.NewSecureAlgo = domain.SecurePasswordKDFAlgo{}
    settings.PendingResetDate = 0
    settings.SRPVerifier = nil
    settings.SRPBSecret = nil
    return s.passwords.Save(ctx, userID, normalizePasswordSettings(settings))
}

"""
    return must_replace(text, anchor, block + anchor, "account service")


def patch_admin_service(text):
    match = re.search(r'(?m)^(\tActionSetLoginEmail\s+= "account\.set_login_email"\n)', text)
    if not match:
        raise SystemExit("admin action anchor not found")
    text = text[:match.end()] + '\tActionResetCloudPassword      = "account.reset_cloud_password"\n' + text[match.end():]

    line = "\tLoginEmail(ctx context.Context, userID int64) (string, bool, error)\n"
    extra = (
        "\tGetPasswordWithoutRefresh(ctx context.Context, userID int64) (domain.PasswordSettings, error)\n"
        "\tClearCloudPassword(ctx context.Context, userID int64) error\n"
    )
    text = must_replace(text, line, line + extra, "admin AccountService")

    match = re.search(r"(?s)type SetLoginEmailRequest struct \{.*?\n\}\n", text)
    if not match:
        raise SystemExit("admin request struct not found")
    request_block = match.group(0) + """
// ResetCloudPasswordRequest removes a user's two-step verification factor.
// RevokeSessions additionally logs the user out of every device.
type ResetCloudPasswordRequest struct {
    CommandMeta
    UserID         int64 `json:"user_id"`
    RevokeSessions bool  `json:"revoke_sessions,omitempty"`
}
"""
    text = text[:match.start()] + request_block + text[match.end():]

    method = """func (s *Service) ResetCloudPassword(ctx context.Context, req ResetCloudPasswordRequest) (CommandResult, error) {
    if req.UserID <= 0 {
        return CommandResult{}, fmt.Errorf("user_id is required")
    }
    if s == nil || s.users == nil || s.account == nil {
        return CommandResult{}, fmt.Errorf("admin account dependencies are not configured")
    }
    if req.RevokeSessions && (s.auth == nil || s.revoker == nil) {
        return CommandResult{}, fmt.Errorf("admin auth dependencies are not configured")
    }
    return s.runCommand(ctx, req.CommandMeta, ActionResetCloudPassword, req.UserID, domain.Peer{}, req, func() (CommandResult, error) {
        u, found, err := s.users.AdminUser(ctx, req.UserID)
        if err != nil {
            return CommandResult{}, err
        }
        if !found {
            return CommandResult{}, domain.ErrUserNotFound
        }
        if u.Bot || domain.IsSystemUserID(u.ID) {
            return CommandResult{}, fmt.Errorf("cannot reset cloud password for bots or system users")
        }
        settings, err := s.account.GetPasswordWithoutRefresh(ctx, req.UserID)
        if err != nil {
            return CommandResult{}, err
        }
        items := []domain.Authorization(nil)
        if req.RevokeSessions {
            items, err = s.auth.ListAuthorizations(ctx, req.UserID)
            if err != nil {
                return CommandResult{}, err
            }
        }
        details := map[string]any{
            "had_cloud_password": settings.HasPassword,
            "had_recovery_email": settings.RecoveryEmail != "",
            "revoke_sessions":    req.RevokeSessions,
        }
        if req.RevokeSessions {
            details["session_count"] = len(items)
        }
        if req.DryRun {
            return CommandResult{Message: "cloud password reset validated", Details: details}, nil
        }
        if err := s.account.ClearCloudPassword(ctx, req.UserID); err != nil {
            return CommandResult{Details: details}, err
        }
        if req.RevokeSessions {
            deleted, err := s.auth.ResetAuthorizations(ctx, req.UserID, 0)
            if err != nil {
                return CommandResult{Details: details}, err
            }
            for _, a := range deleted {
                if err := s.revoker.RevokeAuthorizationAuthKey(ctx, a.AuthKeyID, req.UserID); err != nil {
                    return CommandResult{Details: details}, err
                }
            }
            details["revoked_sessions"] = len(deleted)
        }
        return CommandResult{Message: "cloud password reset", Details: details}, nil
    })
}

"""
    return after_function(text, r"^func \(s \*Service\) SetLoginEmail\(ctx context\.Context, req SetLoginEmailRequest\)", method, "admin SetLoginEmail")


def patch_adminapi(text):
    line = "\tSetLoginEmail(ctx context.Context, req admin.SetLoginEmailRequest) (admin.CommandResult, error)\n"
    text = must_replace(text, line, line + "\tResetCloudPassword(ctx context.Context, req admin.ResetCloudPasswordRequest) (admin.CommandResult, error)\n", "adminapi interface")

    line = '\tmux.HandleFunc("POST /v1/accounts/set-login-email", s.authenticated(s.handleSetLoginEmail))\n'
    text = must_replace(text, line, line + '\tmux.HandleFunc("POST /v1/accounts/reset-cloud-password", s.authenticated(s.handleResetCloudPassword))\n', "adminapi route")

    handler = """func (s *Server) handleResetCloudPassword(w http.ResponseWriter, r *http.Request) {
    var req admin.ResetCloudPasswordRequest
    if !decodeJSON(w, r, &req) {
        return
    }
    result, err := s.svc.ResetCloudPassword(r.Context(), req)
    writeCommandResult(w, result, err)
}

"""
    return after_function(text, r"^func \(s \*Server\) handleSetLoginEmail\(", handler, "adminapi handler")


def patch_admin_ui_api(text):
    line = '\tmux.Handle("POST /api/actions/set-account-login-email", s.scopedRoute(permissionAccountsManage, http.HandlerFunc(s.handleSetLoginEmailAPI)))\n'
    text = must_replace(text, line, line + '\tmux.Handle("POST /api/actions/reset-cloud-password", s.scopedRoute(permissionAccountsManage, http.HandlerFunc(s.handleResetCloudPasswordAPI)))\n', "admin UI route")

    handler = """type resetCloudPasswordAPIRequest struct {
    CommandID      string `json:"command_id"`
    Reason         string `json:"reason"`
    Confirm        bool   `json:"confirm"`
    UserID         int64  `json:"user_id"`
    RevokeSessions bool   `json:"revoke_sessions"`
}

func (s *server) handleResetCloudPasswordAPI(w http.ResponseWriter, r *http.Request) {
    var body resetCloudPasswordAPIRequest
    if !decodeAction(w, r, &body) {
        return
    }
    req := admin.ResetCloudPasswordRequest{
        CommandMeta:    s.commandMetaFromAPI(r, body.CommandID, body.Reason, body.Confirm, "reset-cloud-password"),
        UserID:         body.UserID,
        RevokeSessions: body.RevokeSessions,
    }
    result, err := s.callAdminAPI(r.Context(), "/v1/accounts/reset-cloud-password", req)
    writeCommandResultAPI(w, result, err)
}

"""
    return after_function(text, r"^func \(s \*server\) handleSetLoginEmailAPI\(", handler, "admin UI handler")


def patch_frontend(text):
    match = re.search(r'(?m)^(\s*)<LoginEmailAction id=\{account\.ID\} current=\{detail\.LoginEmail\} onDone=\{load\} />\n', text)
    if not match:
        raise SystemExit("frontend LoginEmailAction anchor not found")
    indent = match.group(1)
    block = match.group(0) + """
""" + indent + """<div className="dock-title">Двухфакторная защита</div>
""" + indent + """<ActionButton
""" + indent + """  label="Сбросить облачный пароль"
""" + indent + """  icon={<CircleAlert size={15} />}
""" + indent + """  tone="danger"
""" + indent + """  path="/api/actions/reset-cloud-password"
""" + indent + """  payload={() => ({ user_id: account.ID, revoke_sessions: true })}
""" + indent + """  onDone={load}
""" + indent + """/>
"""
    return text[:match.start()] + block + text[match.end():]


PATCHES = [
    ("internal/app/account/service.go", "func (s *Service) ClearCloudPassword", patch_account_service),
    ("internal/admin/service.go", "ActionResetCloudPassword", patch_admin_service),
    ("internal/adminapi/server.go", "handleResetCloudPassword", patch_adminapi),
    ("cmd/telesrv-admin/server.go", "handleResetCloudPasswordAPI", patch_admin_ui_api),
    ("cmd/telesrv-admin/web/src/pages/AccountDetailPage.tsx", "/api/actions/reset-cloud-password", patch_frontend),
]


def main():
    for rel, marker, fn in PATCHES:
        path = ROOT / rel
        text = path.read_text(encoding="utf-8")
        if marker in text:
            print("skip %s (already patched)" % rel)
            continue
        backup = path.with_name(path.name + ".bak-reset2fa")
        if not backup.exists():
            backup.write_text(text, encoding="utf-8")
        new = fn(text)
        if new == text:
            raise SystemExit("no change produced for %s" % rel)
        path.write_text(new, encoding="utf-8")
        print("patched %s" % rel)


if __name__ == "__main__":
    main()
