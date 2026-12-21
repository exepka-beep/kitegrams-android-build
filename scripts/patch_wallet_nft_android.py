from pathlib import Path
import sys
root=Path(sys.argv[1])
def update(path,old,new):
 p=root/path
 s=p.read_text(encoding="utf-8")
 if s.count(old)!=1: raise RuntimeError(f"Unexpected source in {p}")
 p.write_text(s.replace(old,new,1),encoding="utf-8")
java="TMessagesProj/src/main/java/org/telegram/"
update(java+"ui/Wallet/GramWallet.java",
"""    public static boolean addressEquals(String first, String second) {
        String a""",
"""    public static boolean addressEquals(String first, String second) {
        // Internal XeroGram gifts use opaque identifiers rather than TON addresses.
        if (first != null && first.startsWith("xero-gift:")) return first.equals(second);
        String a""")
update(java+"ui/Stars/StarGiftSheet.java",
"""    private void openWalletTransfer() {
        final TL_stars.TL_starGiftUnique gift""",
"""    private void openWalletTransfer() {
        final String localAddress = walletCollectible == null ? null : walletCollectible.address;
        if (localAddress != null && localAddress.startsWith("xero-gift:")) {
            final long selfId = UserConfig.getInstance(currentAccount).getClientUserId();
            new AlertDialog.Builder(getContext(), resourcesProvider)
                .setTitle("Вернуть NFT в профиль")
                .setMessage("Подарок исчезнет из коллекции кошелька и с карточки.")
                .setNegativeButton(getString(R.string.Cancel), null)
                .setPositiveButton("Вернуть", (dialog, button) -> {
                    final TL_stars.depositStarGift request = new TL_stars.depositStarGift();
                    request.peer = new TLRPC.TL_inputPeerSelf();
                    request.slug = localAddress;
                    ConnectionsManager.getInstance(currentAccount).sendRequestTyped(request, AndroidUtilities::runOnUIThread, (res, err) -> {
                        if (res == null || !localAddress.equals(res.nft_address) || res.amount != 0) {
                            new AlertDialog.Builder(getContext(), resourcesProvider)
                                .setMessage("Не удалось вернуть NFT. Обнови коллекцию и проверь подарок.")
                                .setPositiveButton(getString(R.string.OK), null).show();
                            return;
                        }
                        GramWallet.getInstance(currentAccount).getCollectibles().invalidate();
                        StarsController.getInstance(currentAccount).invalidateProfileGifts(selfId);
                        dismiss();
                    });
                }).show();
            return;
        }
        final TL_stars.TL_starGiftUnique gift""")
