from pathlib import Path
import sys
import shutil

root = Path(sys.argv[1])
def edit(file, *pairs):
    text = file.read_text(encoding="utf-8")
    for old, new in pairs:
        if text.count(old) != 1:
            raise RuntimeError(f"{file} ({text.count(old)}) {old[:90]}")
        text = text.replace(old, new)
    file.write_text(text, encoding="utf-8")

ui = root / "TMessagesProj/src/main/java/org/telegram/ui"
shutil.copyfile(Path(__file__).with_name("KiteStudio.java"), ui / "KiteStudio.java")
shutil.copyfile(Path(__file__).with_name("KiteEditor.java"), ui / "KiteEditor.java")
edit(ui / "SettingsActivity.java",
    ("items.add(SettingCell.Factory.of(120,", '''items.add(SettingCell.Factory.of(121, IconBackgroundColors.BLUE.top, IconBackgroundColors.BLUE.bottom,
            R.drawable.settings_account, "Оформление профиля"));
        items.add(SettingCell.Factory.of(120,'''),
    ("case 120: {", '''case 121: {
                final KiteEditor editor = new KiteEditor();
                editor.setCurrentAccount(currentAccount);
                presentSettingFragment(editor);
                break;
            }
            case 120: {'''))
edit(ui / "ProfileActivity.java",
    ("private long userId;", "private long userId;\n    private final KiteStudio kiteStudio = new KiteStudio();"),
    ("super.onResume();", """super.onResume();
        if (userId > 0) kiteStudio.start(userId,fragmentView,false,()->{
            if (topView != null) topView.invalidate();
            if (avatarContainer2 != null) avatarContainer2.invalidate();
            for (SimpleTextView title : nameTextView) if (title != null) title.invalidate();
        });"""),
    ("super.onPause();", "super.onPause();\n        kiteStudio.stop();"),
    ("""if (hasEmoji) {
                    final float loadedScale""", """kiteStudio.background(canvas,this,y1);
                if (hasEmoji) {
                    final float loadedScale"""),
    ("""final int wasRightDrawableX = getRightDrawableX();
                    super.onDraw(canvas);""", """final int wasRightDrawableX = getRightDrawableX();
                    android.graphics.Shader originalShader = getTextPaint().getShader();
                    kiteStudio.shader(this);
                    super.onDraw(canvas);
                    getTextPaint().setShader(originalShader);"""),
    ("""super.dispatchDraw(canvas);
                if (transitionOnlineText != null)""", """super.dispatchDraw(canvas);
                if (!isPulledDown) kiteStudio.overlay(canvas,this,avatarContainer,nameTextView[1],onlineTextView[1]);
                if (transitionOnlineText != null)"""))
edit(ui / "Wallet/WalletCardComponent.java",
    ("private FrameLayout frontFace;", """private FrameLayout frontFace;
    private final org.telegram.ui.KiteStudio kiteStudio = new org.telegram.ui.KiteStudio();
    private long kiteOwner;
    private void updateStudioOwner(long owner) {
        kiteOwner = owner;
        if (isAttachedToWindow()) kiteStudio.bindCard(frontFace,owner);
    }"""),
    ("super.onAttachedToWindow();","super.onAttachedToWindow();\n        if (kiteOwner > 0) kiteStudio.bindCard(frontFace,kiteOwner);"),
    ("super.onDetachedFromWindow();","kiteStudio.stop();\n        super.onDetachedFromWindow();"),
    ("if (currentWallet == null) return;", "if (currentWallet == null) return;\n        updateStudioOwner(UserConfig.getInstance(currentWallet.currentAccount).getClientUserId());"),
    ("TL_wallet.card profileCard) {","TL_wallet.card profileCard) {\n        updateStudioOwner(user.id);"))
