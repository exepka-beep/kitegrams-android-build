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
    ("    private static final class RequestScope {", """    static <Result extends TLObject> void openWithPassword(
        int currentAccount,
        Utilities.CallbackReturn<TLRPC.InputCheckPasswordSRP, TLMethod<Result>> makeRequest,
        Utilities.Callback3<Result, TLRPC.TL_error, TLRPC.InputCheckPasswordSRP> done,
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
                    done.run(null, error, null);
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
            fragment.setDelegate(1, proof -> init(currentAccount, makeRequest, null, proof,
                fragment, done, false, true, scope));
            if (!owner.presentFragment(fragment)) {
                scope.close();
            }
        });
    }

    private static final class RequestScope {"""),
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

    boolean canSendKiteTransferTo(TLRPC.User user) {
        return user != null && !user.bot && !user.deleted && user.id > 0
            && user.id != UserConfig.getInstance(currentAccount).getClientUserId();
    }

    void sendKiteTransfer(TLRPC.User user, long amount, String comment, long randomId,
                          Utilities.Callback<String> completed) {
        if (!usesKiteInternalTransfers() || !canSendKiteTransferTo(user) || amount <= 0 || randomId == 0) {
            completed.run("USER_ID_INVALID");
            return;
        }

        final boolean[] dispatched = {false};
        PasswordRequest.<TL_account.tmpPassword>openWithPassword(currentAccount, proof -> {
            final TL_account.getTmpPassword request = new TL_account.getTmpPassword();
            request.password = proof;
            request.period = 60;
            return request;
        }, (token, error, proof) -> {
            dispatched[0] = true;
            if (token == null || token.tmp_password == null || token.tmp_password.length != 32) {
                completed.run(error == null ? "WALLET_TRANSFER_SEND_FAILED" : error.text);
                return;
            }
            final TL_wallet.sendTransfer request = new TL_wallet.sendTransfer();
            request.user_id = MessagesController.getInstance(currentAccount).getInputUser(user);
            request.random_id = randomId;
            try {
                request.data_normal = new JSONObject()
                    .put("version", 1)
                    .put("recipient_user_id", user.id)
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
            && (!wallet.usesKiteInternalTransfers() || wallet.canSendKiteTransferTo(recipientUser))
            && amount > 0"""),
    ("    private boolean sendingToUser;", """    private boolean sendingToUser;
    private long kiteRandomId;
    private long kiteRecipientId;
    private long kiteAmount;
    private String kiteComment;"""),
    ("""        if (fee >= 0 && _amount + fee > balance) {""",
     """        if (wallet.usesKiteInternalTransfers()) {
            sendKiteTransfer(wallet, _amount);
            return;
        }
        if (fee >= 0 && _amount + fee > balance) {"""),
    ("    private void returnToChat() {", """    private void sendKiteTransfer(GramWallet wallet, long amount) {
        if (!wallet.canSendKiteTransferTo(recipientUser)) return;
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
        if (kiteRandomId == 0 || kiteRecipientId != recipientUser.id || kiteAmount != amount
                || !TextUtils.equals(kiteComment, message)) {
            do {
                kiteRandomId = Utilities.random.nextLong();
            } while (kiteRandomId == 0);
            kiteRecipientId = recipientUser.id;
            kiteAmount = amount;
            kiteComment = message;
        }
        hideAmountKeyboard();
        sendingToUser = true;
        sendButton.setLoading(true);
        wallet.sendKiteTransfer(recipientUser, amount, message, kiteRandomId, error -> {
            sendingToUser = false;
            sendButton.setLoading(false);
            if (error != null) {
                if (!"PASSCODE_FAILED".equals(error) && getParentLayout() != null) {
                    BulletinFactory.of(WalletSendEnterAmount.this).showForError(error);
                }
                return;
            }
            kiteRandomId = 0;
            if (openChat) {
                returnToChat();
            } else {
                returnToWallet();
            }
        });
    }

    private void returnToChat() {"""),
])
