package org.telegram.ui.Components;

import android.content.Context;
import android.content.SharedPreferences;
import android.graphics.Bitmap;
import android.graphics.Canvas;
import android.graphics.Color;
import android.graphics.Matrix;
import android.graphics.Paint;
import android.graphics.PorterDuff;
import android.graphics.PorterDuffColorFilter;
import android.view.Choreographer;
import android.view.View;

import org.telegram.messenger.AndroidUtilities;
import org.telegram.ui.ActionBar.Theme;

import java.util.ArrayList;
import java.util.Random;

/**
 * Снегопад поверх окна приложения.
 *
 * Рисуется как обычный View, положенный последним ребёнком в корневой
 * FrameLayout LaunchActivity: так снежинки оказываются над любым экраном —
 * списком чатов, чатом, настройками — но не выходят за пределы приложения.
 * Кликов не перехватывает: View не clickable, поэтому касания уходят ниже.
 *
 * Кадры берутся из Choreographer, а не из ValueAnimator: нужен ровный шаг по
 * времени, а не по количеству кадров, иначе на 120 Гц снег летит вдвое быстрее,
 * чем на 60.
 */
public class SnowfallView extends View implements SharedPreferences.OnSharedPreferenceChangeListener {

    private static final int SPRITE_SIZE = 96;
    /** Доля спрайта, которую занимает сама снежинка (остальное — поля под размытие). */
    private static final float SPRITE_FILL = 0.86f;

    private static final int MIN_FLAKES = 24;
    private static final int MAX_FLAKES = 220;

    private static class Flake {
        float x;
        float y;
        float radius;
        float speed;
        float drift;
        float phase;
        float alpha;
        float angle;
        float spin;
    }

    private final ArrayList<Flake> flakes = new ArrayList<>();
    private final Random random = new Random();

    private final Paint paint = new Paint(Paint.ANTI_ALIAS_FLAG | Paint.FILTER_BITMAP_FLAG);
    private final Matrix matrix = new Matrix();
    private final Bitmap sprite;

    private float sizeScale = 1f;
    private float speedScale = 1f;
    private float windScale = 0.3f;
    private int targetCount = MIN_FLAKES;

    private boolean running;
    private boolean attached;
    private long lastFrameNanos;

    private final Choreographer.FrameCallback frameCallback = new Choreographer.FrameCallback() {
        @Override
        public void doFrame(long frameTimeNanos) {
            if (!running) {
                return;
            }
            long deltaMs = lastFrameNanos == 0 ? 16L : (frameTimeNanos - lastFrameNanos) / 1000000L;
            lastFrameNanos = frameTimeNanos;
            // После свёрнутого приложения или смены экрана дельта может быть
            // огромной; такой скачок телепортирует снежинки вниз одним кадром.
            if (deltaMs > 60L) {
                deltaMs = 16L;
            }
            step(deltaMs);
            postInvalidateOnAnimation();
            Choreographer.getInstance().postFrameCallback(this);
        }
    };

    public SnowfallView(Context context) {
        super(context);
        setWillNotDraw(false);
        setClickable(false);
        setLongClickable(false);
        setFocusable(false);
        setImportantForAccessibility(IMPORTANT_FOR_ACCESSIBILITY_NO);

        paint.setColorFilter(new PorterDuffColorFilter(
                Theme.isCurrentThemeDark() ? Color.WHITE : 0xFF8FB8DD,
                PorterDuff.Mode.SRC_IN));
        sprite = buildSprite();
    }

    /** Снежинка рисуется один раз в битмап: 200 drawBitmap дешевле 1200 drawLine. */
    private static Bitmap buildSprite() {
        Bitmap bitmap = Bitmap.createBitmap(SPRITE_SIZE, SPRITE_SIZE, Bitmap.Config.ARGB_8888);
        Canvas canvas = new Canvas(bitmap);
        Paint p = new Paint(Paint.ANTI_ALIAS_FLAG);
        p.setColor(Color.WHITE);
        p.setStyle(Paint.Style.STROKE);
        p.setStrokeWidth(SPRITE_SIZE * 0.042f);
        p.setStrokeCap(Paint.Cap.ROUND);

        float cx = SPRITE_SIZE / 2f;
        float cy = SPRITE_SIZE / 2f;
        float radius = SPRITE_SIZE * SPRITE_FILL / 2f;

        for (int i = 0; i < 6; i++) {
            double angle = Math.PI / 3d * i;
            float ex = cx + (float) (Math.cos(angle) * radius);
            float ey = cy + (float) (Math.sin(angle) * radius);
            canvas.drawLine(cx, cy, ex, ey, p);

            float bx = cx + (float) (Math.cos(angle) * radius * 0.60f);
            float by = cy + (float) (Math.sin(angle) * radius * 0.60f);
            for (int branch = -1; branch <= 1; branch += 2) {
                double branchAngle = angle + branch * Math.PI / 5d;
                canvas.drawLine(bx, by,
                        bx + (float) (Math.cos(branchAngle) * radius * 0.26f),
                        by + (float) (Math.sin(branchAngle) * radius * 0.26f), p);
            }
        }
        return bitmap;
    }

    @Override
    protected void onAttachedToWindow() {
        super.onAttachedToWindow();
        attached = true;
        SharedPreferences prefs = SnowfallConfig.listenerTarget();
        if (prefs != null) {
            prefs.registerOnSharedPreferenceChangeListener(this);
        }
        reload();
    }

    @Override
    protected void onDetachedFromWindow() {
        attached = false;
        SharedPreferences prefs = SnowfallConfig.listenerTarget();
        if (prefs != null) {
            prefs.unregisterOnSharedPreferenceChangeListener(this);
        }
        stop();
        flakes.clear();
        super.onDetachedFromWindow();
    }

    @Override
    public void onSharedPreferenceChanged(SharedPreferences sharedPreferences, String key) {
        reload();
    }

    /** Перечитывает настройки; вызывается при старте и на каждое изменение слайдера. */
    public void reload() {
        boolean enabled = SnowfallConfig.isEnabled();
        sizeScale = 0.55f + SnowfallConfig.getSize() * 1.45f;
        speedScale = 0.45f + SnowfallConfig.getSpeed() * 1.55f;
        windScale = SnowfallConfig.getWind();
        targetCount = MIN_FLAKES + Math.round(SnowfallConfig.getDensity() * (MAX_FLAKES - MIN_FLAKES));

        if (!enabled || !attached) {
            stop();
            flakes.clear();
            invalidate();
            return;
        }
        if (getWidth() > 0 && getHeight() > 0) {
            ensureFlakes();
            start();
        }
        invalidate();
    }

    @Override
    protected void onSizeChanged(int w, int h, int oldw, int oldh) {
        super.onSizeChanged(w, h, oldw, oldh);
        flakes.clear();
        if (SnowfallConfig.isEnabled() && attached) {
            ensureFlakes();
            start();
        }
    }

    private void ensureFlakes() {
        while (flakes.size() > targetCount) {
            flakes.remove(flakes.size() - 1);
        }
        while (flakes.size() < targetCount) {
            Flake flake = new Flake();
            resetFlake(flake, false);
            flakes.add(flake);
        }
        for (Flake flake : flakes) {
            applySettings(flake);
        }
    }

    private void applySettings(Flake flake) {
        flake.radius = AndroidUtilities.dp((2.0f + sizeScale * 4.4f)) * (0.75f + random.nextFloat() * 0.5f);
        flake.speed = AndroidUtilities.dp(38f + sizeScale * 14f) * speedScale * (0.8f + random.nextFloat() * 0.4f);
        flake.drift = AndroidUtilities.dp(0.12f + random.nextFloat() * 0.35f);
        flake.spin = (random.nextFloat() - 0.5f) * 0.6f;
        flake.alpha = 0.55f + random.nextFloat() * 0.45f;
    }

    private void resetFlake(Flake flake, boolean fromTop) {
        int width = Math.max(getWidth(), 1);
        int height = Math.max(getHeight(), 1);
        flake.x = random.nextFloat() * width;
        flake.y = fromTop ? -random.nextFloat() * AndroidUtilities.dp(40f) - AndroidUtilities.dp(20f)
                : random.nextFloat() * height;
        flake.phase = random.nextFloat() * (float) Math.PI * 2f;
        flake.angle = random.nextFloat() * 360f;
        applySettings(flake);
    }

    private void step(long deltaMs) {
        int width = getWidth();
        int height = getHeight();
        if (width <= 0 || height <= 0) {
            return;
        }
        float frame = deltaMs / 16.666f;
        for (int i = 0; i < flakes.size(); i++) {
            Flake flake = flakes.get(i);
            flake.y += flake.speed * deltaMs / 1000f;
            flake.phase += 0.035f * frame * (1f + Math.abs(flake.spin));
            flake.angle += flake.spin * 12f * frame;
            flake.x += (float) Math.sin(flake.phase) * flake.drift * (0.35f + windScale) * frame;

            float margin = flake.radius * 2f;
            if (flake.x < -margin) {
                flake.x = width + margin;
            } else if (flake.x > width + margin) {
                flake.x = -margin;
            }
            if (flake.y - flake.radius > height) {
                resetFlake(flake, true);
            }
        }
    }

    private void start() {
        if (running) {
            return;
        }
        running = true;
        lastFrameNanos = 0;
        Choreographer.getInstance().postFrameCallback(frameCallback);
    }

    private void stop() {
        running = false;
        Choreographer.getInstance().removeFrameCallback(frameCallback);
    }

    @Override
    protected void onDraw(Canvas canvas) {
        if (flakes.isEmpty()) {
            return;
        }
        final float spriteRadius = SPRITE_SIZE * SPRITE_FILL / 2f;
        for (int i = 0; i < flakes.size(); i++) {
            Flake flake = flakes.get(i);
            float scale = flake.radius / spriteRadius;
            matrix.reset();
            matrix.postTranslate(-SPRITE_SIZE / 2f, -SPRITE_SIZE / 2f);
            matrix.postScale(scale, scale);
            matrix.postRotate(flake.angle);
            matrix.postTranslate(flake.x, flake.y);
            paint.setAlpha((int) (flake.alpha * 255));
            canvas.drawBitmap(sprite, matrix, paint);
        }
        paint.setAlpha(255);
    }
}
