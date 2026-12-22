from pathlib import Path
import sys

base = Path(sys.argv[1]) / "TMessagesProj/src/main/java/org/telegram/ui"


def patch(path, replacements):
    source = path.read_text(encoding="utf-8")
    for before, after in replacements:
        if source.count(before) != 1:
            raise RuntimeError(f"Unexpected source in {path}: {before.strip()}")
        source = source.replace(before, after, 1)
    path.write_text(source, encoding="utf-8")


patch(base / "Wallet/GramWallet.java", [
    ("    public static boolean addressEquals(String first, String second) {\n",
     """    public static boolean addressEquals(String first, String second) {
        if (first != null && first.startsWith("kite-gift:")) {
            return first.equals(second);
        }
"""),
])

patch(base / "Stars/StarGiftSheet.java", [
    ("    private boolean keepOnProfile = true;\n", ""),
    ("        keepOnProfile = true;\n", ""),
    ("""        keepCell.setOnClickListener(v -> {
            keepOnProfile = !keepOnProfile;
            keepCell.setChecked(keepOnProfile, true);
        });
""", ""),
    ("            r.keep_on_profile = keepOnProfile;", "            r.keep_on_profile = true;"),
])
