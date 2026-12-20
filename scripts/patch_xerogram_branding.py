#!/usr/bin/env python3
"""Finish the XeroGram branding of the Forkgram Android source tree.

rebrand_forkgram.py only patches the default English strings, so Russian
devices still show "Fork Client" and the "Fork" section header. This script
also installs the supplied Telegram-style logo as every launcher/adaptive
icon and as the splash logo.

Usage: patch_xerogram_branding.py <source-dir> <assets-dir>
"""
import pathlib
import re
import shutil
import sys

DENSITIES = {
    "mdpi": 1,
    "hdpi": 1.5,
    "xhdpi": 2,
    "xxhdpi": 3,
    "xxxhdpi": 4,
}

LAUNCHER_FILES = [
    "ic_launcher.png",
    "ic_launcher_round.png",
    "icon_01_launcher.png",
    "icon_01_launcher_round.png",
    "icon_01_launcher_adaptive.png",
    "icon_01_launcher_sa.png",
    "icon_2_launcher.png",
    "icon_2_launcher_round.png",
    "icon_3_launcher.png",
    "icon_3_launcher_round.png",
    "icon_4_launcher.png",
    "icon_4_launcher_round.png",
    "icon_5_launcher.png",
    "icon_5_launcher_round.png",
    "icon_6_launcher.png",
    "icon_6_launcher_round.png",
]

FOREGROUND_FILES = [
    "icon_01_foreground.png",
    "icon_01_foreground_round.png",
    "icon_01_foreground_sa.png",
    "icon_3_foreground.png",
    "icon_3_foreground_round.png",
    "icon_3_foreground_sa.png",
    "icon_5_foreground.png",
    "icon_5_foreground_round.png",
    "icon_5_foreground_sa.png",
    "icon_6_foreground.png",
    "icon_6_foreground_round.png",
    "icon_6_foreground_sa.png",
    "icon_foreground.png",
    "icon_foreground_round.png",
    "icon_foreground_sa.png",
]

ADAPTIVE_ICON = """<?xml version="1.0" encoding="utf-8"?>
<adaptive-icon xmlns:android="http://schemas.android.com/apk/res/android">
    <background android:drawable="@drawable/xerogram_background" />
    <foreground android:drawable="@mipmap/icon_01_foreground" />
    <monochrome android:drawable="@mipmap/icon_01_foreground" />
</adaptive-icon>
"""

BACKGROUND = """<?xml version="1.0" encoding="utf-8"?>
<shape xmlns:android="http://schemas.android.com/apk/res/android">
    <solid android:color="#000000" />
</shape>
"""


def write(path: pathlib.Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")


def patch_exact(path: pathlib.Path, old: str, new: str) -> None:
    text = path.read_text(encoding="utf-8")
    count = text.count(old)
    if count == 0:
        if new in text:
            print(f"  already branded: {path.name}")
            return
        raise SystemExit(f"{path}: anchor not found: {old!r}")
    if count != 1:
        raise SystemExit(f"{path}: expected 1 anchor, found {count}: {old!r}")
    write(path, text.replace(old, new, 1))


def copy_icons(root: pathlib.Path, assets: pathlib.Path) -> None:
    res = root / "TMessagesProj" / "src" / "main" / "res"
    copied = 0
    for density in DENSITIES:
        mipmap = res / f"mipmap-{density}"
        launcher = assets / "launcher" / f"{density}.png"
        foreground = assets / "foreground" / f"{density}.png"
        if not launcher.exists() or not foreground.exists():
            raise SystemExit(f"missing icon assets for {density}")
        for name in LAUNCHER_FILES:
            target = mipmap / name
            if target.exists():
                shutil.copyfile(launcher, target)
                copied += 1
        for name in FOREGROUND_FILES:
            target = mipmap / name
            if target.exists():
                shutil.copyfile(foreground, target)
                copied += 1
    if copied == 0:
        raise SystemExit("no launcher resources found to brand")

    splash = assets / "splash"
    splash_targets = [
        ("mdpi", "logo_middle.webp", "mdpi.webp"),
        ("hdpi", "logo_middle.webp", "hdpi.webp"),
        ("xhdpi", "logo_middle.png", "xhdpi.png"),
        ("xxhdpi", "logo_middle.png", "xxhdpi.png"),
    ]
    for density, target_name, asset_name in splash_targets:
        target = res / f"drawable-{density}" / target_name
        if target.exists():
            shutil.copyfile(splash / asset_name, target)

    for density in ("mdpi", "hdpi"):
        target = res / f"drawable-{density}" / "ic_launcher_dr.png"
        if target.exists():
            shutil.copyfile(assets / "launcher" / f"{density}.png", target)
    print(f"  installed XeroGram logo into {copied} icon resources")


def patch_adaptive_icons(root: pathlib.Path) -> None:
    res = root / "TMessagesProj" / "src" / "main" / "res"
    write(res / "drawable" / "xerogram_background.xml", BACKGROUND)
    anydpi = res / "mipmap-anydpi-v26"
    count = 0
    for path in sorted(anydpi.glob("*.xml")):
        write(path, ADAPTIVE_ICON)
        count += 1
    print(f"  rewrote {count} adaptive icon definitions")


def patch_strings(root: pathlib.Path) -> None:
    res = root / "TMessagesProj" / "src" / "main" / "res"
    changed = 0
    for path in sorted(res.glob("values*/strings.xml")):
        text = path.read_text(encoding="utf-8")
        original = text
        text = text.replace("Fork Client", "XeroGram")
        text = text.replace("Forkgram", "XeroGram")
        text, _ = re.subn(
            r'(<string name="AppName(?:Beta|Fdroid)?">)[^<]*(</string>)',
            r"\1XeroGram\2",
            text,
        )
        if text != original:
            write(path, text)
            changed += 1
    if changed == 0:
        raise SystemExit("no string resources were rebranded")

    leftovers = []
    for path in sorted(res.glob("values*/strings.xml")):
        text = path.read_text(encoding="utf-8")
        if "Fork Client" in text or "Forkgram" in text:
            leftovers.append(str(path))
    if leftovers:
        raise SystemExit("leftover Fork branding in: " + ", ".join(leftovers))
    print(f"  rebranded {changed} string resource files")


def patch_headers(root: pathlib.Path) -> None:
    java = root / "TMessagesProj" / "src" / "main" / "java" / "org" / "telegram" / "ui"
    patch_exact(java / "SettingsActivity.java", 'UItem.asHeader("Fork")', 'UItem.asHeader("XeroGram")')
    patch_exact(java / "ProfileActivity.java", 'headerCell.setText("Fork")', 'headerCell.setText("XeroGram")')
    print("  renamed Fork section headers to XeroGram")


def patch_code(root: pathlib.Path) -> None:
    code_root = root / "TMessagesProj" / "src" / "main" / "java"
    changed = 0
    for path in sorted(code_root.rglob("*")):
        if path.suffix not in (".java", ".kt"):
            continue
        text = path.read_text(encoding="utf-8")
        original = text
        text = text.replace("Fork Client", "XeroGram")
        text = text.replace("Forkgram", "XeroGram")
        if text != original:
            write(path, text)
            changed += 1
    leftovers = []
    for path in sorted(code_root.rglob("*")):
        if path.suffix not in (".java", ".kt"):
            continue
        text = path.read_text(encoding="utf-8")
        if "Fork Client" in text or "Forkgram" in text:
            leftovers.append(str(path.relative_to(root)))
    if leftovers:
        raise SystemExit("leftover Fork branding in code: " + ", ".join(leftovers))
    print(f"  rebranded {changed} Java/Kotlin source files")


def patch_reply_icons(root: pathlib.Path) -> None:
    base = root / "TMessagesProj/src/main/java/org/telegram"
    media = base / "messenger/MediaDataController.java"
    dialog = base / "ui/SelectAnimatedEmojiDialog.java"
    text = media.read_text(encoding="utf-8")
    start = text.index("    public void loadReplyIcons() {")
    end = text.index("    public TLRPC.TL_emojiList restrictedStatusEmojis;", start)
    body = text[start:end]
    if "loadReplyIcons(Runnable" in body:
        return
    body = body.replace("public void loadReplyIcons() {", """public void loadReplyIcons() {
        loadReplyIcons(null);
    }

    public void loadReplyIcons(Runnable refreshed) {""")
    body = body.replace("if (emojiList == null ||", "if (emojiList == null || emojiList.document_id.isEmpty() ||")
    body = body.replace("if (emojiList != null) {", "if (emojiList != null && !emojiList.document_id.isEmpty()) {")
    body = body.replace("                    editor.apply();", """                    editor.apply();
                    if (refreshed != null) refreshed.run();
                } else if (response instanceof TLRPC.TL_emojiListNotModified) {
                    preferences.edit().putLong("replyicons_last_check", System.currentTimeMillis()).apply();""")
    ui = dialog.read_text(encoding="utf-8")
    anchor = "        isAttached = true;"+chr(10)+"        NotificationCenter.getInstance(currentAccount).addObserver(this, NotificationCenter.featuredEmojiDidLoad);"
    if ui.count(anchor) != 1 or "refreshed.run()" not in body or "emojiList.document_id.isEmpty()" not in body:
        raise RuntimeError("Unexpected Forkgram reply icon implementation")
    extra = """
        if (type == TYPE_SET_REPLY_ICON || type == TYPE_SET_REPLY_ICON_BOTTOM) {
            MediaDataController controller = MediaDataController.getInstance(currentAccount);
            controller.loadReplyIcons(() -> {
                if (isAttached) updateRows(false, false);
            });
            updateRows(false, false);
        }"""
    media.write_text(text[:start] + body + text[end:], encoding="utf-8")
    dialog.write_text(ui.replace(anchor, anchor + extra), encoding="utf-8")


def main() -> int:
    if len(sys.argv) != 3:
        print("usage: patch_xerogram_branding.py <source-dir> <assets-dir>", file=sys.stderr)
        return 2
    root = pathlib.Path(sys.argv[1])
    assets = pathlib.Path(sys.argv[2])
    if not root.is_dir() or not assets.is_dir():
        raise SystemExit("source or assets directory does not exist")
    copy_icons(root, assets)
    patch_adaptive_icons(root)
    patch_strings(root)
    patch_headers(root)
    patch_code(root)
    patch_reply_icons(root)
    print("OK: XeroGram branding applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
