from pathlib import Path
import sys

root = Path(sys.argv[1]) / "TMessagesProj/src/main/java/org/telegram"
wallet = root / "ui/Wallet"


def patch(path, pairs):
    source = path.read_text(encoding="utf-8")
    for before, after in pairs:
        if source.count(before) != 1:
            raise RuntimeError(f"Unexpected code in {path}: {before[:100]}")
        source = source.replace(before, after, 1)
    path.write_text(source, encoding="utf-8")


patch(root / "tgnet/tl/TL_account.java", [
    ("""    public static class getTmpPassword extends TLObject {
        public static final int constructor = 0x449e0b51;

        public TLRPC.InputCheckPasswordSRP password;
        public int period;

        public TLObject deserializeResponse(InputSerializedData stream, int constructor, boolean exception) {""",
     """    public static class getTmpPassword extends TLMethod<tmpPassword> {
        public static final int constructor = 0x449e0b51;

        public TLRPC.InputCheckPasswordSRP password;
        public int period;

        @Override
        public tmpPassword deserializeResponseT(InputSerializedData stream, int constructor, boolean exception) {"""),
])

patch(wallet / "PasswordRequest.java", [
    ("    private static final class RequestScope {", """    public static void openWalletTransferPassword(
        int currentAccount,
        Utilities.Callback2<TL_account.tmpPassword, TLRPC.TL_error> done,
        Runnable cleanup
    ) {
        final RequestScope scope = new RequestScope(cleanup);
        final BaseFragment owner = LaunchActivity.getSafeLastFragment();
        if (owner == null || owner.getContext() == null) {
            scope.close();
            return;
        }
        ConnectionsManager.getInstance(currentAccount).sendRequestTyped(new TL_account.getPassword(),
                AndroidUtilities::runOnUIThread, (password, error) -> {
            if (LaunchActivity.getSafeLastFragment() != owner) {
                scope.close();
                return;
            }
            if (password == null) {
                try {
                    done.run(null, error);
                } finally {
                    scope.close();
                }
                return;
            }
            if (!password.has_password) {
                scope.close();
                final AlertDialog.Builder dialog = new AlertDialog.Builder(owner.getContext());
                dialog.setMessage(LocaleController.getString(R.string.EditAdminTransferSetPassword));
                dialog.setNegativeButton(LocaleController.getString(R.string.Cancel), null);
                dialog.setPositiveButton(LocaleController.getString(R.string.OK), (d, which) ->
                    owner.presentFragment(new TwoStepVerificationSetupActivity(
                        TwoStepVerificationSetupActivity.TYPE_INTRO, null)));
                owner.showDialog(dialog.create());
                return;
            }
            final TwoStepVerificationActivity fragment = scope.passwordFragment();
            fragment.setCurrentAccount(currentAccount);
            fragment.setPassword(password);
            fragment.setWalletTransferDelegate(token -> {
                scope.delivering = true;
                try {
                    fragment.finishFragment();
                    done.run(token, null);
                } finally {
                    scope.close();
                }
            });
            if (!owner.presentFragment(fragment)) {
                scope.close();
            }
        });
    }

    private static final class RequestScope {"""),
])


password_screen = root / "ui/TwoStepVerificationActivity.java"
patch(password_screen, [
    ("    private int delegateType;", """    private Utilities.Callback<TL_account.tmpPassword> walletTransferDelegate;
    private boolean walletSrpRefreshAttempted;

    public void setWalletTransferDelegate(Utilities.Callback<TL_account.tmpPassword> callback) {
        this.walletTransferDelegate = callback;
    }

    private int delegateType;"""),
    ("if (!passwordEntered || delegate != null) {",
     "if (!passwordEntered || delegate != null || walletTransferDelegate != null) {"),
    ("if (passwordEntered && delegate == null) {",
     "if (passwordEntered && delegate == null && walletTransferDelegate == null) {"),
    ("""        if (delegate != null) {
            titleTextView.setText(getString(R.string.YourPassword));""",
     """        if (delegate != null || walletTransferDelegate != null) {
            titleTextView.setText(getString(R.string.YourPassword));"""),
    ("""                            if ("SRP_ID_INVALID".equals(error.text)) {
                                TL_account.getPassword getPasswordReq""",
     """                            if ("SRP_ID_INVALID".equals(error.text)) {
                                if (walletTransferDelegate != null && walletSrpRefreshAttempted) {
                                    walletSrpRefreshAttempted = false;
                                    needHideProgress();
                                    showAlertWithText(getString(R.string.AppName), error.text);
                                    return;
                                }
                                walletSrpRefreshAttempted = walletTransferDelegate != null;
                                TL_account.getPassword getPasswordReq"""),
    ("""                                        processDone();
                                    }
                                }), ConnectionsManager.RequestFlagWithoutLogin);
                                return;
                            }
                            needHideProgress();""",
     """                                        processDone();
                                    } else if (walletTransferDelegate != null) {
                                        walletSrpRefreshAttempted = false;
                                        needHideProgress();
                                        showAlertWithText(getString(R.string.AppName), error2.text);
                                    }
                                }), ConnectionsManager.RequestFlagWithoutLogin);
                                return;
                            }
                            walletSrpRefreshAttempted = false;
                            needHideProgress();"""),
    ("""                    ConnectionsManager.getInstance(currentAccount).sendRequest(req, requestDelegate, ConnectionsManager.RequestFlagFailOnServerErrors | ConnectionsManager.RequestFlagWithoutLogin);
                } else {
                    TLRPC.TL_error error = new TLRPC.TL_error();
                    error.text = "PASSWORD_HASH_INVALID";
                    requestDelegate.run(null, error);
                }
            });""",
     """                    if (walletTransferDelegate != null) {
                        final TL_account.getTmpPassword tokenRequest = new TL_account.getTmpPassword();
                        tokenRequest.password = req.password;
                        tokenRequest.period = 60;
                        ConnectionsManager.getInstance(currentAccount).sendRequestTyped(tokenRequest, AndroidUtilities::runOnUIThread, (token, error) -> {
                            if (token != null) {
                                walletSrpRefreshAttempted = false;
                                needHideProgress();
                                AndroidUtilities.hideKeyboard(passwordEditText);
                                walletTransferDelegate.run(token);
                            } else {
                                requestDelegate.run(null, error);
                            }
                        }, ConnectionsManager.RequestFlagFailOnServerErrors | ConnectionsManager.RequestFlagWithoutLogin);
                    } else {
                        ConnectionsManager.getInstance(currentAccount).sendRequest(req, requestDelegate, ConnectionsManager.RequestFlagFailOnServerErrors | ConnectionsManager.RequestFlagWithoutLogin);
                    }
                } else {
                    TLRPC.TL_error error = new TLRPC.TL_error();
                    error.text = "PASSWORD_HASH_INVALID";
                    requestDelegate.run(null, error);
                }
            });"""),
])

patch(root / "messenger/AppGlobalConfig.java", [
    ("    public final ConfigLong walletTransferMinNanos",
     """    public final ConfigBoolean walletInternalGram = ofBoolean("wallet_internal_gram", true);
    public final ConfigLong walletTransferMinNanos"""),
])

patch(wallet / "GramWallet.java", [
    ("import org.telegram.messenger.ApplicationLoader;", "import org.telegram.messenger.ApplicationLoader;\nimport org.telegram.messenger.AppGlobalConfig;"),
    ("import org.telegram.tgnet.tl.TL_toncenter;", "import org.telegram.tgnet.tl.TL_account;\nimport org.telegram.tgnet.tl.TL_toncenter;"),
    ("    public boolean canSend() {", """    public boolean usesKiteInternalTransfers() {
        return AppGlobalConfig.getInstance(currentAccount).walletInternalGram.get();
    }

    boolean canSendKiteTransferTo(TLRPC.User user, String address) {
        if (user == null) {
            return WalletEngine2.isValidRecipientAddress(address) && !addressEquals(getAddress(), address);
        }
        return !user.bot && !user.deleted && user.id > 0
            && user.id != UserConfig.getInstance(currentAccount).getClientUserId();
    }

    void sendKiteTransfer(TLRPC.User user, String address, long amount, String comment, long randomId,
                          Utilities.Callback<String> completed) {
        if (!usesKiteInternalTransfers() || !canSendKiteTransferTo(user, address) || amount <= 0 || randomId == 0) {
            completed.run("USER_ID_INVALID");
            return;
        }

        final boolean[] dispatched = {false};
        PasswordRequest.openWalletTransferPassword(currentAccount, (token, error) -> {
            dispatched[0] = true;
            if (token == null || token.tmp_password == null || token.tmp_password.length != 32) {
                completed.run(error == null ? "WALLET_TRANSFER_SEND_FAILED" : error.text);
                return;
            }
            final TL_wallet.sendTransfer request = new TL_wallet.sendTransfer();
            request.user_id = user == null ? new TLRPC.TL_inputUserEmpty()
                : MessagesController.getInstance(currentAccount).getInputUser(user);
            request.random_id = randomId;
            try {
                final JSONObject body = new JSONObject().put("version", 1);
                if (user == null) {
                    body.put("recipient_address", address);
                } else {
                    body.put("recipient_user_id", user.id);
                }
                request.data_normal = body
                    .put("random_id", randomId)
                    .put("amount_nanoton", amount)
                    .put("comment", comment)
                    .put("tmp_password", android.util.Base64.encodeToString(token.tmp_password, android.util.Base64.NO_WRAP))
                    .toString().getBytes(StandardCharsets.UTF_8);
            } catch (org.json.JSONException exception) {
                completed.run("WALLET_TRANSFER_DATA_INVALID");
                return;
            } finally {
                Arrays.fill(token.tmp_password, (byte) 0);
            }
            getConnectionsManager().sendRequestTyped(request, AndroidUtilities::runOnUIThread, (updates, sendError) -> {
                Arrays.fill(request.data_normal, (byte) 0);
                if (updates != null) {
                    processTransferUpdates(updates);
                    invalidateState();
                }
                if (getSentTransaction(updates) != null) {
                    completed.run(null);
                } else {
                    completed.run(sendError == null ? "WALLET_TRANSFER_SEND_FAILED" : sendError.text);
                }
            });
        }, () -> {
            if (!dispatched[0]) {
                completed.run("PASSCODE_FAILED");
            }
        });
    }

    public boolean canSend() {"""),
    ("return state.backup_enabled || storage != null && storage.containsSecretPhrase(state.public_key);",
     "return usesKiteInternalTransfers() || state.backup_enabled || storage != null && storage.containsSecretPhrase(state.public_key);"),
])

patch(wallet / "WalletActivity.java", [
    ("""            if (sendButton.isLoading()) return;
            sendButton.setLoading(true);
            wallet.makeSureSecretPhraseBackedUpLocally""",
     """            if (sendButton.isLoading()) return;
            if (wallet.usesKiteInternalTransfers()) {
                presentFragment(new WalletSendSelectSender());
                return;
            }
            sendButton.setLoading(true);
            wallet.makeSureSecretPhraseBackedUpLocally"""),
])

patch(wallet / "WalletSendEnterAmount.java", [
    ("import org.telegram.messenger.AndroidUtilities;",
     "import org.telegram.messenger.AndroidUtilities;\nimport org.telegram.messenger.Utilities;"),
    ("""        fee = -1;
        updateBalance();

        final GramWallet wallet = GramWallet.getInstance(currentAccount);""",
     """        fee = -1;
        updateBalance();

        final GramWallet wallet = GramWallet.getInstance(currentAccount);
        if (wallet.usesKiteInternalTransfers()) return;"""),
    ("""            && !loadingRecipient
            && amount > 0""",
     """            && !loadingRecipient
            && (!wallet.usesKiteInternalTransfers() || wallet.canSendKiteTransferTo(recipientUser, getAddress()))
            && amount > 0"""),
    ("    private boolean sendingToUser;", """    private boolean sendingToUser;
    private long kiteRandomId;
    private long kiteRecipientId;
    private String kiteRecipientAddress;
    private long kiteAmount;
    private String kiteComment;"""),
    ("""        if (fee >= 0 && _amount + fee > balance) {""",
     """        if (wallet.usesKiteInternalTransfers()) {
            sendKiteTransfer(wallet, _amount);
            return;
        }
        if (fee >= 0 && _amount + fee > balance) {"""),
    ("final boolean showFee = !(wallet.isGaslessAvailable() && !GramWallet.addressEquals(wallet.getAddress(), getAddress())) && hasEnteredAmount;",
     "final boolean showFee = !wallet.usesKiteInternalTransfers() && !(wallet.isGaslessAvailable() && !GramWallet.addressEquals(wallet.getAddress(), getAddress())) && hasEnteredAmount;"),
    ("    private void returnToChat() {", """    private void sendKiteTransfer(GramWallet wallet, long amount) {
        if (!wallet.canSendKiteTransferTo(recipientUser, getAddress())) return;
        if (comment_encrypted && getPublicKey() != null && !TextUtils.isEmpty(comment)) {
            if (getContext() == null) return;
            final AlertDialog.Builder dialog = new AlertDialog.Builder(getContext());
            dialog.setMessage(getString(R.string.WalletMakeCommentPublic));
            dialog.setNegativeButton(getString(R.string.Cancel), null);
            dialog.setPositiveButton(getString(R.string.OK), (d, which) -> openAddCommentAlert());
            showDialog(dialog.create());
            return;
        }

        final String message = comment == null ? "" : comment;
        final String address = getAddress();
        final long recipientId = recipientUser == null ? 0 : recipientUser.id;
        if (kiteRandomId == 0 || kiteRecipientId != recipientId || kiteAmount != amount
                || !TextUtils.equals(kiteRecipientAddress, address) || !TextUtils.equals(kiteComment, message)) {
            do {
                kiteRandomId = Utilities.random.nextLong();
            } while (kiteRandomId == 0);
            kiteRecipientId = recipientId;
            kiteRecipientAddress = address;
            kiteAmount = amount;
            kiteComment = message;
        }
        hideAmountKeyboard();
        sendingToUser = true;
        sendButton.setLoading(true);
        wallet.sendKiteTransfer(recipientUser, address, amount, message, kiteRandomId, error -> {
            sendingToUser = false;
            sendButton.setLoading(false);
            if (error != null) {
                if (!"PASSCODE_FAILED".equals(error) && getParentLayout() != null) {
                    BulletinFactory.of(WalletSendEnterAmount.this).showForError(error);
                }
                return;
            }
            kiteRandomId = 0;
            if (openChat && recipientUser != null) {
                returnToChat();
            } else {
                returnToWallet();
            }
        });
    }

    private void returnToChat() {"""),
])
