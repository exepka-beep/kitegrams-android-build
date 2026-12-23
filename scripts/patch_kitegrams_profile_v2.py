from pathlib import Path
import sys

ui = Path(sys.argv[1]) / "TMessagesProj/src/main/java/org/telegram/ui"


def patch(path, pairs):
    source = path.read_text(encoding="utf-8")
    for before, after in pairs:
        if source.count(before) != 1:
            raise RuntimeError(f"Unexpected code in {path}: {before[:100]}")
        source = source.replace(before, after, 1)
    path.write_text(source, encoding="utf-8")


patch(ui / "MainTabsActivity.java", [
    ("""            args.putBoolean("my_profile", true);
            // args.putBoolean("expandPhoto", true);
            args.putBoolean("hasMainTabs", true);
            return new ProfileActivity(args);""",
     """            args.putBoolean("is_main", true);
            return new ProfileActivity2(args);"""),
])

patch(ui / "DialogsActivity.java", [
    ("""                args.putLong(isChat ? "chat_id" : "user_id", isChat ? chat.id : user.id);
                presentFragment(new ProfileActivity(args));""",
     """                args.putLong(isChat ? "chat_id" : "user_id", isChat ? chat.id : user.id);
                if (!isChat && !user.bot) {
                    final ProfileActivity2 profile = new ProfileActivity2(args);
                    profile.setCurrentAccount(currentAccount);
                    presentFragment(profile);
                } else {
                    presentFragment(new ProfileActivity(args));
                }"""),
])

patch(ui / "Components/ChatAvatarContainer.java", [
    ("import org.telegram.ui.ProfileActivity;",
     "import org.telegram.ui.ProfileActivity;\nimport org.telegram.ui.ProfileActivity2;"),
    ("""                final ProfileActivity fragment = new ProfileActivity(args, sharedMediaPreloader);
                if (!monoforum) {
                    fragment.setUserInfo""",
     """                if (!monoforum && !user.bot && !parentFragment.hasReportSpam()
                        && parentFragment.getChatMode() == 0
                        && parentFragment.getCurrentEncryptedChat() == null) {
                    final ProfileActivity2 profile = new ProfileActivity2(args, sharedMediaPreloader);
                    profile.setCurrentAccount(parentFragment.getCurrentAccount());
                    parentFragment.presentFragment(profile, removeLast);
                    return;
                }
                final ProfileActivity fragment = new ProfileActivity(args, sharedMediaPreloader);
                if (!monoforum) {
                    fragment.setUserInfo"""),
])

patch(ui / "SettingsActivity.java", [
    ("""        items.add(SettingCell.Factory.of(1, IconBackgroundColors.BLUE.top, IconBackgroundColors.BLUE.bottom,""",
     """        items.add(SettingCell.Factory.of(120, IconBackgroundColors.BLUE.top, IconBackgroundColors.BLUE.bottom,
            R.drawable.settings_account, getString(R.string.MyProfile)));
        items.add(SettingCell.Factory.of(1, IconBackgroundColors.BLUE.top, IconBackgroundColors.BLUE.bottom,"""),
    ("""        switch (item.id) {
            case 1:
                presentSettingFragment(new UserInfoActivity());""",
     """        switch (item.id) {
            case 120: {
                final ProfileActivity2 profile = ProfileActivity2.of(getUserConfig().getClientUserId());
                profile.setCurrentAccount(currentAccount);
                presentSettingFragment(profile);
                break;
            }
            case 1:
                presentSettingFragment(new UserInfoActivity());"""),
])

patch(ui / "ProfileActivity2.java", [
    ("import org.telegram.ui.Components.SizeNotifierFrameLayout;",
     """import org.telegram.ui.Components.SizeNotifierFrameLayout;
import org.telegram.ui.Components.ProfileBalanceView;
import org.telegram.ui.Wallet.ProfileWalletCardDialog;"""),
    ("    private SimpleTextView title;", """    private SimpleTextView title;
    private ProfileBalanceView kiteBalance;
    private FrameLayout kiteBalanceRow;"""),
    ("""        final ActionBarMenu menu = actionBar.createMenu();

        final ContainerView""",
     """        if (isMain) {
            actionBar.setBackButtonImage(0);
        }
        final ActionBarMenu menu = actionBar.createMenu();
        final org.telegram.ui.ActionBar.ActionBarMenuItem details = menu.addItem(1, R.drawable.ic_ab_other);
        details.addSubItem(2, R.drawable.settings_account, getString(R.string.OpenProfile));
        details.addSubItem(3, R.drawable.settings_gift, getString(R.string.ProfileGifts));
        actionBar.setActionBarMenuOnItemClick(new ActionBar.ActionBarMenuOnItemClick() {
            @Override
            public void onItemClick(int id) {
                if (id == -1) {
                    finishFragment();
                } else if (id == 2 || id == 3) {
                    openDetailedProfile(id == 3);
                }
            }
        });

        kiteBalance = new ProfileBalanceView(context, resourceProvider);
        kiteBalanceRow = new FrameLayout(context);
        kiteBalanceRow.addView(kiteBalance, LayoutHelper.createFrame(
            LayoutHelper.WRAP_CONTENT, LayoutHelper.WRAP_CONTENT, Gravity.CENTER));
        kiteBalance.setOnClickListener(v -> {
            if (user != null && userInfo != null && userInfo.wallet_card != null && getParentActivity() != null) {
                showDialog(new ProfileWalletCardDialog(this, kiteBalance, user, userInfo.wallet_card));
            }
        });

        final ContainerView"""),
    ("""    private void updateLayout() {""",
     """    private void openDetailedProfile(boolean gifts) {
        if (dialogId <= 0) return;
        final Bundle args = new Bundle();
        args.putLong("user_id", dialogId);
        args.putBoolean("my_profile", isSelf());
        args.putBoolean("open_gifts", gifts);
        final ProfileActivity profile = new ProfileActivity(args, sharedMediaPreloader);
        profile.setCurrentAccount(currentAccount);
        presentFragment(profile);
    }

    private void updateLayout() {"""),
    ("""        items.add(UItem.asSpace(ID_MUSIC, dp(30)));""",
     """        if (user != null && userInfo != null && userInfo.wallet_card != null) {
            kiteBalance.setBalance(userInfo.wallet_card.balance);
            items.add(UItem.asCustom(kiteBalanceRow, 44));
        } else {
            items.add(UItem.asSpace(ID_MUSIC, dp(30)));
        }"""),
    ("""            if (userInfo != null) {
                if (userInfo.birthday != null) {""",
     """            if (userInfo != null) {
                if (!TextUtils.isEmpty(userInfo.about)) {
                    items.add(TextDetailCell.Factory.of(ID_BIO, userInfo.about, getString(R.string.UserBio)));
                }
                if (userInfo.birthday != null) {"""),
    ("    private static final int ID_NOTE = 11;",
     "    private static final int ID_NOTE = 11;\n    private static final int ID_BIO = 12;"),
    ("""            if (sharedMediaLayout != null) {
                sharedMediaLayout.setUserInfo(userInfo);
            }

        } else if""",
     """            if (sharedMediaLayout != null) {
                sharedMediaLayout.setUserInfo(userInfo);
            }
            if (listView != null) {
                listView.adapter.update(true);
            }

        } else if"""),
])
