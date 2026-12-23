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
patch(gifts, [
    ("        public final RectF bounds = new RectF();", """        private Paint bubbleFill;
        private final AnimatedFloat bubblePress = new AnimatedFloat(ProfileGiftsView.this, 0, 240, null);
        public final RectF bounds = new RectF();"""),
    ("""            if (alpha <= 0.0f) return;
            final float gsz = dp(45);""",
     """            if (alpha <= 0.0f) {
                bounds.setEmpty();
                return;
            }
            if (dialogId > 0) {
                drawGlassBubble(canvas, cx, cy, ascale, alpha);
                return;
            }
            final float gsz = dp(45);"""),
    ("""            canvas.restore();
        }
    }

    private StarsController.GiftsList list;""",
     """            canvas.restore();
        }

        private void drawGlassBubble(Canvas canvas, float cx, float cy, float scale, float alpha) {
            final float pressed = bubblePress.set(pressedGift == this ? 1f : 0f);
            final float radius = dp(24) * scale * (1f + pressed * 0.70f);
            bounds.set(cx - radius, cy - radius, cx + radius, cy + radius);
            if (bubbleFill == null) {
                bubbleFill = new Paint(Paint.ANTI_ALIAS_FLAG);
                bubbleFill.setShader(new RadialGradient(-0.33f, -0.43f, 1.48f,
                    new int[] {0xD4FFFFFF, (color & 0x00FFFFFF) | 0x48000000,
                        (color & 0x00FFFFFF) | 0x98000000, 0xB8FFFFFF},
                    new float[] {0f, 0.27f, 0.79f, 1f}, android.graphics.Shader.TileMode.CLAMP));
            }
            canvas.save();
            canvas.translate(cx, cy);
            canvas.scale(radius, radius);
            bubbleFill.setAlpha((int) (255 * alpha));
            canvas.drawCircle(0f, 0f, 1f, bubbleFill);
            canvas.restore();
            if (emojiDrawable != null) {
                final int half = Math.round(radius * 0.55f);
                emojiDrawable.setBounds(Math.round(cx) - half, Math.round(cy) - half,
                    Math.round(cx) + half, Math.round(cy) + half);
                emojiDrawable.setAlpha((int) (255 * alpha));
                emojiDrawable.draw(canvas);
            }
        }
    }

    private StarsController.GiftsList list;"""),
    ("""        for (int i = 0; i < gifts.size(); ++i) {
            final Gift gift = gifts.get(i);
            final float enter""",
     """        final boolean animateGlass = dialogId > 0 && active && isShown()
            && (android.os.Build.VERSION.SDK_INT < 26 || android.animation.ValueAnimator.areAnimatorsEnabled());
        final double seconds = (android.os.SystemClock.uptimeMillis() % 60000) / 1000.0;
        boolean animateFrame = false;
        for (int i = 0; i < gifts.size(); ++i) {
            final Gift gift = gifts.get(i);
            if (gift.position < 0) {
                gift.bounds.setEmpty();
                continue;
            }
            final float enter"""),
    ("            final float collapseProgressWithEnter;", """            if (dialogId > 0) {
                final int slot = gift.position % 6;
                final int row = slot % 3;
                final double phase = slot * (Math.PI / 3.0);
                final double drift = animateGlass ? seconds * (Math.PI / 5.0) + phase : phase;
                final float radius = Math.max(0, Math.min(aw * 0.5f + dp(25),
                    Math.min(acx, getWidth() - acx) - dp(47)));
                gx = acx + (slot < 3 ? -radius : radius) + dp(9) * (float) Math.sin(drift);
                gy = acy + (row == 1 ? -ah * 0.43f : row == 2 ? ah * 0.43f : 0)
                    + dp(8) * (float) Math.cos(drift);
                scale *= 0.88f + 0.12f * (float) Math.cos(drift);
                animateFrame |= animateGlass && alpha > 0f;
            }

            final float collapseProgressWithEnter;"""),
    ("""        canvas.restore();
    }

    public Gift getGiftUnder""",
     """        canvas.restore();
        if (animateFrame) {
            postInvalidateOnAnimation();
        }
    }

    public Gift getGiftUnder"""),
    ("        final Gift hit = getGiftUnder(event.getX(), event.getY());",
     """        final Gift hit = getGiftUnder(event.getX(), event.getY());
        final boolean hadPressedGift = pressedGift != null;"""),
    ("        return pressedGift != null;",
     """        if (hadPressedGift || pressedGift != null) invalidate();
        return hadPressedGift || pressedGift != null;"""),
])
