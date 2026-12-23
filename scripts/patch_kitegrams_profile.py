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
                final Bundle profileArgs = new Bundle();
                profileArgs.putLong("user_id", getUserConfig().getClientUserId());
                profileArgs.putBoolean("my_profile", true);
                final ProfileActivity profile = new ProfileActivity(profileArgs);
                profile.setCurrentAccount(currentAccount);
                presentSettingFragment(profile);
                break;
            }
            case 1:
                presentSettingFragment(new UserInfoActivity());"""),
])

profile = ui / "ProfileActivity.java"
patch(profile, [
    ("""    private int getHeaderOnlyExtraHeight() {
        if (getActionsExtraHeight() == 0) {
            return dp(168f);
        }
        return dp(152f);
    }""",
     """    private int getHeaderOnlyExtraHeight() {
        if (getActionsExtraHeight() == 0) {
            return dp(168f);
        }
        // The personal profile header keeps room for the collectible arc.
        return dp(userId > 0 && !isTopic ? 174f : 152f);
    }"""),
])

gifts = ui / "Stars/ProfileGiftsView.java"
source = gifts.read_text(encoding="utf-8")
anchor = "            final float collapseProgressWithEnter;"
assert source.count(anchor) == 1
source = source.replace(anchor, """            if (dialogId > 0) {
                // Arrange the six profile ornaments in mirrored columns around the photo.
                final int slot = gift.position;
                final boolean right = slot >= 3;
                final int row = slot % 3;
                final float inset = row == 0 ? dp(24) : dp(12);
                final float radius = Math.max(0, Math.min(aw * 0.5f + inset,
                    Math.min(acx, getWidth() - acx) - dp(19)));
                gx = acx + (right ? radius : -radius);
                gy = acy + (row == 1 ? -ah * 0.42f : row == 2 ? ah * 0.42f : 0);
            }

""" + anchor, 1)
# Keep an empty or stale slot from drawing over the avatar on reconfiguration.
anchor = "            final Gift gift = gifts.get(i);\n            final float enter"
assert source.count(anchor) == 1
source = source.replace(anchor, "            final Gift gift = gifts.get(i);\n            if (gift.position < 0) continue;\n            final float enter", 1)
gifts.write_text(source, encoding="utf-8")
