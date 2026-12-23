from pathlib import Path
import sys


path = Path(sys.argv[1]) / "TMessagesProj/src/main/java/org/telegram/ui/Stars/StarGiftSheet.java"
source = path.read_text(encoding="utf-8")


def patch(old, new):
    global source
    if source.count(old) != 1:
        raise RuntimeError(f"Unexpected source in {path}: {old.strip()}")
    source = source.replace(old, new, 1)


patch("import java.util.Arrays;", """import org.telegram.ui.Wallet.PasswordRequest;

import java.util.Arrays;""")
patch("""            .addIf(walletCollectible != null, R.drawable.menu_transfer, getString(R.string.Gift2TransferOption), this::openWalletTransfer)""",
      """            .addIf(isLocalWalletGift(), R.drawable.menu_transfer, getString(R.string.Gift2MoveToMyGifts), () -> openLocalWalletReturn(null))
            .addIf(walletCollectible != null, R.drawable.menu_transfer, getString(R.string.Gift2TransferOption), this::openWalletTransfer)""")
patch("""    private void openMoveToMyGiftsAlert(UserSelectorBottomSheet sheet) {
        final TL_stars.TL_starGiftUnique gift = getUniqueGift();""",
      """    private boolean isLocalWalletGift() {
        return walletCollectible != null && walletCollectible.address != null
                && walletCollectible.address.startsWith("kite-gift:");
    }

    private boolean returningLocalGift;

    private void openLocalWalletReturn(UserSelectorBottomSheet sheet) {
        final TL_stars.TL_starGiftUnique gift = getUniqueGift();
        if (!isLocalWalletGift() || gift == null || TextUtils.isEmpty(gift.slug) || returningLocalGift) return;
        new AlertDialog.Builder(getContext(), resourcesProvider)
                .setTitle(getString(R.string.Gift2MoveToMyGifts))
                .setMessage(getString(R.string.Gift2MoveToMyGiftsText))
                .setNegativeButton(getString(R.string.Cancel), null)
                .setPositiveButton(getString(R.string.Gift2Move), (di, which) -> {
                    returningLocalGift = true;
                    PasswordRequest.openWalletTransferPassword(currentAccount, (token, error) -> {
                        if (token == null || token.tmp_password == null || token.tmp_password.length != 32) {
                            returningLocalGift = false;
                            if (error != null) getBulletinFactory().showForError(error);
                            return;
                        }
                        final TL_stars.TL_inputSavedStarGiftSlug ref = new TL_stars.TL_inputSavedStarGiftSlug();
                        ref.slug = gift.slug;
                        final TL_stars.withdrawStarGift request = new TL_stars.withdrawStarGift();
                        request.flags = 1 << 1; // KiteGrams return from the internal wallet.
                        request.stargift = ref;
                        request.tmp_password = token.tmp_password;
                        ConnectionsManager.getInstance(currentAccount).sendRequestTyped(request, AndroidUtilities::runOnUIThread, (result, returnError) -> {
                            Arrays.fill(request.tmp_password, (byte) 0);
                            returningLocalGift = false;
                            if (!(result instanceof TLRPC.TL_boolTrue)) {
                                if (returnError != null) getBulletinFactory().showForError(returnError);
                                else BulletinFactory.showError("STARGIFT_RETURN_FAILED");
                                return;
                            }
                            final long selfId = UserConfig.getInstance(currentAccount).getClientUserId();
                            final GramWallet wallet = GramWallet.getInstance(currentAccount);
                            wallet.getCollectibles().invalidate();
                            wallet.invalidateState();
                            StarsController.getInstance(currentAccount).invalidateProfileGifts(selfId);
                            if (sheet != null) sheet.dismiss();
                            showGiftMovedBulletin(gift.getDocument(), getString(R.string.Gift2MovedToProfile), null);
                            dismiss();
                        });
                    }, () -> returningLocalGift = false);
                }).show();
    }

    private void openMoveToMyGiftsAlert(UserSelectorBottomSheet sheet) {
        if (isLocalWalletGift()) {
            openLocalWalletReturn(sheet);
            return;
        }
        final TL_stars.TL_starGiftUnique gift = getUniqueGift();""")

path.write_text(source, encoding="utf-8")
