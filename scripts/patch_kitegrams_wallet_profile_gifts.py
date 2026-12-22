from pathlib import Path
import sys

path = Path(sys.argv[1]) / "TMessagesProj/src/main/java/org/telegram/ui/Stars/StarGiftSheet.java"
source = path.read_text(encoding="utf-8")


def replace(before, after):
    global source
    if source.count(before) != 1:
        raise RuntimeError(f"Unexpected StarGiftSheet source: {before[:100]}")
    source = source.replace(before, after, 1)


replace(
    "getUniqueGift() != null && isMineWithActions(currentAccount, DialogObject.getPeerDialogId(getUniqueGift().owner_id)) && giftsList instanceof StarsController.GiftsList",
    "getUniqueGift() != null && (isMineWithActions(currentAccount, DialogObject.getPeerDialogId(getUniqueGift().owner_id)) || isMyKiteWalletProfileGift()) && giftsList instanceof StarsController.GiftsList",
)
replace(
    """            .addIf(walletCollectible != null, R.drawable.menu_transfer, getString(R.string.Gift2TransferOption), this::openWalletTransfer)""",
    """            .addIf(walletCollectible != null, R.drawable.menu_transfer, getString(R.string.Gift2TransferOption), this::openWalletTransfer)
            .addIf(walletCollectible != null && isMyKiteWalletProfileGift(), R.drawable.menu_wear,
                getString(isWorn(currentAccount, getUniqueGift()) ? R.string.Gift2ActionWearOff : R.string.Gift2ActionWear),
                () -> onWearPressed(topView))""",
)
replace(
    """        topView.setShowOptions(false);
        if (walletCollectible != null) {""",
    """        topView.setShowOptions(walletCollectible != null && isMyKiteWalletProfileGift());
        if (walletCollectible != null) {""",
)
replace(
    """    private long getDialogId() {
        if (messageObject != null) {""",
    """    private boolean isMyKiteWalletProfileGift() {
        final TL_stars.TL_starGiftUnique gift = getUniqueGift();
        return gift != null && !gift.burned && !TextUtils.isEmpty(gift.owner_address)
            && TextUtils.isEmpty(gift.gift_address)
            && DialogObject.getPeerDialogId(gift.host_id) == UserConfig.getInstance(currentAccount).getClientUserId();
    }

    private long getDialogId() {
        if (isMyKiteWalletProfileGift()) {
            return UserConfig.getInstance(currentAccount).getClientUserId();
        }
        if (messageObject != null) {""",
)
path.write_text(source, encoding="utf-8")
