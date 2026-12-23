from pathlib import Path
import sys

ui = Path(sys.argv[1]) / "TMessagesProj/src/main/java/org/telegram/ui"


def patch(path, old, new, count=1):
    source = path.read_text(encoding="utf-8")
    if source.count(old) != count:
        raise RuntimeError(f"Unexpected source in {path}")
    path.write_text(source.replace(old, new), encoding="utf-8")


patch(ui / "Components/TableView.java",
      """    public TableRow addWalletAddressRow(CharSequence title, CharSequence text, Runnable onCopy) {
        FrameLayout""",
      """    public TableRow addWalletAddressRow(CharSequence title, CharSequence text, Runnable onCopy) {
        return addWalletAddressRow(title, text, text, onCopy);
    }

    public TableRow addWalletAddressRow(CharSequence title, CharSequence text, CharSequence address, Runnable onCopy) {
        FrameLayout""")
patch(ui / "Components/TableView.java",
      """                    AndroidUtilities.addToClipboard(text);
                    onCopy.run();""",
      """                    AndroidUtilities.addToClipboard(address);
                    onCopy.run();""")
patch(ui / "Stars/StarGiftSheet.java",
      """        ownerTextView = null;
        tableView.clear();
        if (!refunded) {
            if (gift.host_id != null) {""",
      """        final String walletOwnerLabel = gift.owner_name != null && gift.owner_name.endsWith(".kite")
                ? gift.owner_name : gift.owner_address;
        ownerTextView = null;
        tableView.clear();
        if (!refunded) {
            if (gift.host_id != null) {""")
patch(ui / "Stars/StarGiftSheet.java",
      """gift.owner_address, () -> {
                        getBulletinFactory().createSimpleBulletin(R.raw.copy, getString(R.string.WalletAddressCopied))""",
      """walletOwnerLabel, gift.owner_address, () -> {
                        getBulletinFactory().createSimpleBulletin(R.raw.copy, getString(R.string.WalletAddressCopied))""",
      count=2)
