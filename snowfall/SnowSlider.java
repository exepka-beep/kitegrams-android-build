package org.telegram.ui.Components;

import android.content.Context;
import android.graphics.Canvas;
import android.graphics.Paint;
import android.view.MotionEvent;
import android.view.View;

import org.telegram.messenger.AndroidUtilities;
import org.telegram.ui.ActionBar.Theme;

/**
 * Ползунок в стиле настроек: тонкая дорожка, залитая часть и круглый бегунок.
 *
 * Свой, а не SeekBarView: тот сделан под плеер — с метками времени, пузырьком и
 * перемоткой по тапу вне ползунка. Здесь нужен обычный «0..1».
 */
public class SnowSlider extends View {

    public interface OnValueChangedListener {
        void onValueChanged(float value);
    }

    private final Paint trackPaint = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final Paint activePaint = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final Paint thumbPaint = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final Paint thumbStrokePaint = new Paint(Paint.ANTI_ALIAS_FLAG);

    private float value;
    private boolean dragging;
    private long lastNotifyTime;
    private OnValueChangedListener listener;

    public SnowSlider(Context context) {
        super(context);
        trackPaint.setStyle(Paint.Style.FILL);
        activePaint.setStyle(Paint.Style.FILL);
        thumbPaint.setStyle(Paint.Style.FILL);
        thumbStrokePaint.setStyle(Paint.Style.STROKE);
        thumbStrokePaint.setStrokeWidth(AndroidUtilities.dp(1.6f));
    }

    public void setOnValueChangedListener(OnValueChangedListener listener) {
        this.listener = listener;
    }

    public void setValue(float value) {
        this.value = Math.max(0f, Math.min(1f, value));
        invalidate();
    }

    public float getValue() {
        return value;
    }

    private float trackLeft() {
        return AndroidUtilities.dp(3f);
    }

    private float trackRight() {
        return getWidth() - AndroidUtilities.dp(3f);
    }

    @Override
    protected void onMeasure(int widthMeasureSpec, int heightMeasureSpec) {
        super.onMeasure(widthMeasureSpec, MeasureSpec.makeMeasureSpec(AndroidUtilities.dp(40f), MeasureSpec.EXACTLY));
    }

    @Override
    protected void onDraw(Canvas canvas) {
        float centerY = getHeight() / 2f;
        float half = AndroidUtilities.dp(2f);
        float left = trackLeft();
        float right = trackRight();
        if (right <= left) {
            return;
        }
        float radius = half;

        trackPaint.setColor(Theme.getColor(Theme.key_switchTrack));
        canvas.drawRoundRect(left, centerY - half, right, centerY + half, radius, radius, trackPaint);

        float thumbX = left + (right - left) * value;
        activePaint.setColor(Theme.getColor(Theme.key_switchTrackChecked));
        canvas.drawRoundRect(left, centerY - half, Math.max(left + radius, thumbX), centerY + half, radius, radius, activePaint);

        float thumbRadius = AndroidUtilities.dp(dragging ? 10f : 9f);
        thumbPaint.setColor(Theme.getColor(Theme.key_windowBackgroundWhite));
        canvas.drawCircle(thumbX, centerY, thumbRadius, thumbPaint);

        thumbStrokePaint.setColor(Theme.getColor(Theme.key_switchTrackChecked));
        canvas.drawCircle(thumbX, centerY, thumbRadius, thumbStrokePaint);
    }

    @Override
    public boolean onTouchEvent(MotionEvent event) {
        if (!isEnabled()) {
            return false;
        }
        switch (event.getActionMasked()) {
            case MotionEvent.ACTION_DOWN:
                dragging = true;
                if (getParent() != null) {
                    getParent().requestDisallowInterceptTouchEvent(true);
                }
                updateFromX(event.getX(), true);
                invalidate();
                return true;
            case MotionEvent.ACTION_MOVE:
                if (dragging) {
                    updateFromX(event.getX(), false);
                    invalidate();
                }
                return true;
            case MotionEvent.ACTION_UP:
            case MotionEvent.ACTION_CANCEL:
                dragging = false;
                if (getParent() != null) {
                    getParent().requestDisallowInterceptTouchEvent(false);
                }
                updateFromX(event.getX(), true);
                invalidate();
                return true;
        }
        return false;
    }

    private void updateFromX(float x, boolean force) {
        float left = trackLeft();
        float right = trackRight();
        if (right <= left) {
            return;
        }
        float next = Math.max(0f, Math.min(1f, (x - left) / (right - left)));
        if (next == value) {
            return;
        }
        value = next;
        // Слушатель пишет в SharedPreferences, а оттуда читает оверлей на каждом
        // кадре. На каждый пиксель движения писать нельзя — только 20 раз в секунду.
        long now = System.currentTimeMillis();
        if (force || now - lastNotifyTime >= 50L) {
            lastNotifyTime = now;
            if (listener != null) {
                listener.onValueChanged(value);
            }
        }
    }
}
