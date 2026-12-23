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
    ("import android.view.View;", """import android.view.View;
import android.view.ViewConfiguration;"""),
    ("        this.active = f;", """        this.active = f;
        if (!f && dialogId > 0) finishGlassTouch(false);
        invalidate();"""),
    ("        super.onDetachedFromWindow();", """        if (dialogId > 0) finishGlassTouch(false);
        super.onDetachedFromWindow();"""),
    ("        public final RectF bounds = new RectF();", """        private Paint bubbleFill;
        private Paint bubbleRim;
        private AnimatedFloat bubblePress;
        private AnimatedFloat bubbleReturn;
        private float releasedX, releasedY;
        private boolean returning;
        public final RectF bounds = new RectF();"""),
    ("            position = b.position;", """            position = b.position;
            bounds.set(b.bounds);
            if (color == b.color) {
                bubbleFill = b.bubbleFill;
                bubbleRim = b.bubbleRim;
            }
            bubblePress = b.bubblePress;
            bubbleReturn = b.bubbleReturn;
            releasedX = b.releasedX;
            releasedY = b.releasedY;
            returning = b.returning;
            if (pressedGift == b && dialogId > 0) pressedGift = this;"""),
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
            if (bubblePress == null) {
                bubblePress = new AnimatedFloat(ProfileGiftsView.this, 0, 180, CubicBezierInterpolator.EASE_OUT_QUINT);
                bubbleReturn = new AnimatedFloat(ProfileGiftsView.this, 0, 460, CubicBezierInterpolator.EASE_OUT_QUINT);
            }
            final float pressed = bubblePress.set(pressedGift == this ? 1f : 0f);
            final float radius = dp(24) * scale * (1f + pressed * 0.70f);
            if (pressedGift == this && draggingGlass) {
                cx = Math.max(radius, Math.min(getWidth() - radius, dragX));
                cy = Math.max(radius, Math.min(expandY - radius, dragY));
            } else if (returning) {
                final float remaining = bubbleReturn.set(0f);
                cx = lerp(cx, releasedX, remaining);
                cy = lerp(cy, releasedY, remaining);
                returning = remaining > 0f;
            }
            bounds.set(cx - radius, cy - radius, cx + radius, cy + radius);
            if (bubbleFill == null) {
                final int tint = androidx.core.graphics.ColorUtils.blendARGB(color, 0xFFFFFFFF, 0.68f);
                bubbleFill = new Paint(Paint.ANTI_ALIAS_FLAG);
                bubbleFill.setShader(new RadialGradient(-0.40f, -0.48f, 1.56f,
                    new int[] {0xF5FFFFFF, 0xA0FFFFFF, (tint & 0x00FFFFFF) | 0x88000000, 0xBDFFFFFF},
                    new float[] {0f, 0.32f, 0.76f, 1f}, Shader.TileMode.CLAMP));
                bubbleRim = new Paint(Paint.ANTI_ALIAS_FLAG);
                bubbleRim.setStyle(Paint.Style.STROKE);
                bubbleRim.setStrokeWidth(0.042f);
                bubbleRim.setShader(new android.graphics.LinearGradient(-0.8f, -0.8f, 0.8f, 0.8f,
                    new int[] {0xFFFFFFFF, 0x4AFFFFFF, 0xCCFFFFFF},
                    new float[] {0f, 0.58f, 1f}, Shader.TileMode.CLAMP));
            }
            canvas.save();
            canvas.translate(cx, cy);
            canvas.scale(radius, radius);
            bubbleFill.setAlpha((int) (255 * alpha));
            canvas.drawCircle(0f, 0f, 1f, bubbleFill);
            bubbleRim.setAlpha((int) (255 * alpha));
            canvas.drawCircle(0f, 0f, 0.977f, bubbleRim);
            canvas.restore();
            if (emojiDrawable != null) {
                final int half = Math.round(radius * 0.69f);
                emojiDrawable.setBounds(Math.round(cx) - half, Math.round(cy) - half,
                    Math.round(cx) + half, Math.round(cy) + half);
                emojiDrawable.setAlpha((int) (255 * alpha));
                emojiDrawable.draw(canvas);
            }
        }
    }

    private StarsController.GiftsList list;"""),
    ("                g.emojiDrawable.removeView(this);\n                g.emojiDrawable = null;", """                if (pressedGift == g && dialogId > 0) finishGlassTouch(false);
                g.emojiDrawable.removeView(this);
                g.emojiDrawable = null;"""),
    ("""        for (int i = 0; i < gifts.size(); ++i) {
            final Gift gift = gifts.get(i);
            final float enter""",
     """        final boolean animateGlass = dialogId > 0 && active && isShown()
            && (android.os.Build.VERSION.SDK_INT < 26 || android.animation.ValueAnimator.areAnimatorsEnabled());
        final double seconds = (android.os.SystemClock.uptimeMillis() % 60000) / 1000.0;
        boolean animateFrame = false;
        final Gift topGift = dialogId > 0 ? pressedGift : null;
        for (int i = 0; i <= gifts.size(); ++i) {
            final Gift gift = i == gifts.size() ? topGift : gifts.get(i);
            if (gift == null || gift == topGift && i < gifts.size()) continue;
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
    ("    private Gift pressedGift;", """    private Gift pressedGift;
    private int glassPointer = -1;
    private boolean draggingGlass;
    private float downX, downY, grabOffsetX, grabOffsetY, dragX, dragY;

    private boolean onGlassTouch(MotionEvent event) {
        final int action = event.getActionMasked();
        if (action == MotionEvent.ACTION_DOWN) {
            finishGlassTouch(false);
            if (expandProgress >= 1f || collapseProgress <= 0f || event.getY() >= expandY) return false;
            downX = event.getX();
            downY = event.getY();
            for (int i = gifts.size() - 1; i >= 0; --i) {
                final Gift gift = gifts.get(i);
                final float dx = downX - gift.bounds.centerX();
                final float dy = downY - gift.bounds.centerY();
                final float radius = gift.bounds.width() / 2f;
                if (dx * dx + dy * dy >= radius * radius) continue;
                pressedGift = gift;
                glassPointer = event.getPointerId(0);
                grabOffsetX = -dx;
                grabOffsetY = -dy;
                getParent().requestDisallowInterceptTouchEvent(true);
                invalidate();
                return true;
            }
            return false;
        }
        if (pressedGift == null) return false;
        if (action == MotionEvent.ACTION_CANCEL) {
            finishGlassTouch(false);
            return true;
        }
        final int pointerIndex = event.findPointerIndex(glassPointer);
        if (pointerIndex < 0) {
            finishGlassTouch(false);
            return true;
        }
        if (action == MotionEvent.ACTION_MOVE || action == MotionEvent.ACTION_UP
                || action == MotionEvent.ACTION_POINTER_UP && event.getActionIndex() == pointerIndex) {
            final float x = event.getX(pointerIndex);
            final float y = event.getY(pointerIndex);
            final float dx = x - downX;
            final float dy = y - downY;
            final int slop = ViewConfiguration.get(getContext()).getScaledTouchSlop();
            draggingGlass |= dx * dx + dy * dy > slop * slop;
            dragX = x + grabOffsetX;
            dragY = y + grabOffsetY;
            if (action == MotionEvent.ACTION_MOVE) {
                invalidate();
            } else {
                finishGlassTouch(action == MotionEvent.ACTION_UP && !draggingGlass);
            }
        }
        return true;
    }

    private void finishGlassTouch(boolean openGift) {
        final Gift gift = pressedGift;
        if (gift == null) return;
        if (draggingGlass && gift.bubbleReturn != null && !gift.bounds.isEmpty()) {
            gift.releasedX = gift.bounds.centerX();
            gift.releasedY = gift.bounds.centerY();
            gift.returning = true;
            gift.bubbleReturn.force(1f);
        }
        pressedGift = null;
        draggingGlass = false;
        glassPointer = -1;
        if (getParent() != null) getParent().requestDisallowInterceptTouchEvent(false);
        invalidate();
        if (openGift) onGiftClick(gift);
    }"""),
    ("        if (!active) return false;", """        if (!active) return false;
        if (dialogId > 0) return onGlassTouch(event);"""),
])
