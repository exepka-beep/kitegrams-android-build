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
art = Path(__file__).resolve().parents[1] / "assets/studio"
dest = root / "TMessagesProj/src/main/assets/kite_studio"
dest.mkdir(parents=True, exist_ok=True)
for kind, count in (("avatar",36),("name",6)):
    for i in range(1,count+1):
        if kind=="avatar" and i==32: continue
        name=f"{kind}{i}.png"
        shutil.copyfile(art/name, dest/name)
shutil.copyfile(Path(__file__).with_name("KiteStudio.java"), ui / "KiteStudio.java")
shutil.copyfile(Path(__file__).with_name("KiteEditor.java"), ui / "KiteEditor.java")
edit(ui / "SettingsActivity.java",
    ("""        {
            items.add(UItem.asShadow(null));
            items.add(UItem.asHeader("KiteGrams"));
            items.add(SettingCell.Factory.of(98, IconBackgroundColors.PURPLE.top, IconBackgroundColors.PURPLE.bottom, R.drawable.settings_fork, getString(R.string.ForkSettingsTitle)));
            items.add(SettingCell.Factory.of(99, IconBackgroundColors.BLUE_DEEP.top, IconBackgroundColors.BLUE_DEEP.bottom, R.drawable.settings_check_update, getString(R.string.ForkCheckUpdate)));
        }""", ""),
    ("        items.add(SettingCell.Factory.of(17, IconBackgroundColors.ORANGE.top, IconBackgroundColors.ORANGE.bottom, R.drawable.settings_ask, getString(R.string.AskAQuestion)));", ""),
    ("""            case 98:
                presentFragment(new ForkSettingsActivity());
                break;
            case 99:
                ((LaunchActivity) getParentActivity()).checkAppUpdate(true, null);
                break;

            case 17:
                showDialog(AlertsCreator.createSupportAlert(this, resourceProvider));
                break;""", ""),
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
profile = ui / "ProfileActivity.java"
lines = profile.read_text(encoding="utf-8").splitlines(True)
lines = [line for line in lines if not ("new SearchResult(" in line and any(k in line for k in ("ForkSettings", "AskAQuestion", "ForkCheckUpdate")))]
profile.write_text("".join(lines), encoding="utf-8")
edit(profile,
    ("""                forkHeaderRow = rowCount++;
                forkRow = rowCount++;
                if (BuildVars.CHECK_UPDATES) {
                    forkCheckUpdateRow = rowCount++;
                }
                forkSectionCell = rowCount++;""", ""),
    ("                questionRow = rowCount++;", ""),
    ("private int numberRow;", """private int numberRow;
    private int kiteTagsRow = -1;
    private String kiteTags = "";
    private boolean kiteFramed;"""),
    ("        numberRow = -1;", """        numberRow = -1;
        kiteTagsRow = -1;"""),
    ("if (!hidePhone || !hideUsername || !hideId || !hideBio)", "if (!hidePhone || !hideUsername || !hideId || !hideBio || !kiteTags.isEmpty())"),
    ("""                    numberRow = rowCount++;
                }""", """                    numberRow = rowCount++;
                }
                if (!kiteTags.isEmpty()) kiteTagsRow = rowCount++;"""),
    ("""                    phoneRow = rowCount++;
                }""", """                    phoneRow = rowCount++;
                }
                if (!kiteTags.isEmpty()) kiteTagsRow = rowCount++;"""),
    ("put(++pointer, phoneRow, sparseIntArray);", """put(++pointer, phoneRow, sparseIntArray);
            put(++pointer, kiteTagsRow, sparseIntArray);"""),
    ("boolean containsGift = false;\n                    if (position == birthdayRow)", """boolean containsGift = false;
                    if (position == kiteTagsRow) {
                        detailCell.setTextAndValue(kiteTags, "Теги", position != infoEndRow);
                    } else if (position == birthdayRow)"""),
    ("position == noteRow) {\n                return VIEW_TYPE_TEXT_DETAIL_MULTILINE_2;", "position == noteRow || position == kiteTagsRow) {\n                return VIEW_TYPE_TEXT_DETAIL_MULTILINE_2;"),
    ("public boolean isEnabled(RecyclerView.ViewHolder holder) {\n            if (notificationRow", """public boolean isEnabled(RecyclerView.ViewHolder holder) {
            if (holder.getAdapterPosition() == kiteTagsRow) return false;
            if (notificationRow"""),
    ("int maxWidth = startWidth != 0 ? startWidth : (int) (maxOnlineWidth / maxScale);", """int maxWidth = startWidth != 0 ? startWidth : (int) (maxOnlineWidth / maxScale);
        if (kiteFramed && startWidth == 0) {
            int available = avatarContainer2.getWidth();
            maxWidth = Math.min(maxWidth, (int) (Math.max(dp(72), (available > 0 ? available : viewWidth) - dp(126)) / Math.max(1f, maxScale)));
        }"""),
    ("params.leftMargin + nameTextView[a].getExactWidth() * nameScale", "params.leftMargin + (kiteFramed && a == 1 && params.width > 0 ? Math.min(params.width, nameTextView[a].getExactWidth()) : nameTextView[a].getExactWidth()) * nameScale"),
    ("private long userId;", "private long userId;\n    private final KiteStudio kiteStudio = new KiteStudio();"),
    ("super.onResume();", """super.onResume();
        if (userId > 0) kiteStudio.start(currentAccount,userId,fragmentView,false,()->{
            if (fragmentView == null || listView == null) return;
            if (!kiteTags.equals(kiteStudio.tags())) {
                kiteTags = kiteStudio.tags();
                updateRowsIds();
                if (listAdapter != null) listAdapter.notifyDataSetChanged();
            }
            if (kiteFramed != kiteStudio.hasNameFrame() && nameTextView[1] != null) {
                kiteFramed = kiteStudio.hasNameFrame();
                nameTextView[1].setScrollNonFitText(!kiteFramed);
                fixLayout();
                fragmentView.requestLayout();
            }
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
                if (!isPulledDown) kiteStudio.overlay(canvas,this,avatarContainer,nameTextView[1]);
                if (transitionOnlineText != null)"""))
edit(ui / "Wallet/WalletCardComponent.java",
    ("private FrameLayout frontFace;", """private FrameLayout frontFace;
    private final org.telegram.ui.KiteStudio kiteStudio = new org.telegram.ui.KiteStudio();
    private long kiteOwner;
    private int kiteAccount;\n    private void updateStudioOwner(int account,long owner) {\n        kiteAccount = account;
        kiteOwner = owner;
        if (isAttachedToWindow()) kiteStudio.bindCard(kiteAccount,frontFace,owner);
    }"""),
    ("super.onAttachedToWindow();","super.onAttachedToWindow();\n        if (kiteOwner > 0) kiteStudio.bindCard(kiteAccount,frontFace,kiteOwner);"),
    ("super.onDetachedFromWindow();","kiteStudio.stop();\n        super.onDetachedFromWindow();"),
    ("if (currentWallet == null) return;", "if (currentWallet == null) return;\n        updateStudioOwner(currentWallet.currentAccount,UserConfig.getInstance(currentWallet.currentAccount).getClientUserId());"),
    ("TL_wallet.card profileCard) {","TL_wallet.card profileCard) {\n        updateStudioOwner(account,user.id);"))
