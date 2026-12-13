package org.telegram.ui.Components;

import android.content.Context;
import android.content.SharedPreferences;

import org.telegram.messenger.ApplicationLoader;

/**
 * Настройки снегопада.
 *
 * Отдельный файл SharedPreferences, а не общие настройки приложения: их читает
 * оверлей на каждом кадре, и лишние ключи в общем файле только мешают.
 *
 * Значения слайдеров нормализованы в 0..1 — экран настроек ничего не знает о
 * пикселях, а оверлей сам переводит их в dp и в снежинки в секунду.
 */
public class SnowfallConfig {

    public static final String PREFS = "kitegram_snowfall";

    public static final String KEY_ENABLED = "enabled";
    public static final String KEY_SIZE = "size";
    public static final String KEY_SPEED = "speed";
    public static final String KEY_DENSITY = "density";
    public static final String KEY_WIND = "wind";

    public static final float DEFAULT_SIZE = 0.45f;
    public static final float DEFAULT_SPEED = 0.35f;
    public static final float DEFAULT_DENSITY = 0.50f;
    public static final float DEFAULT_WIND = 0.30f;

    private static SharedPreferences prefs() {
        Context context = ApplicationLoader.applicationContext;
        if (context == null) {
            return null;
        }
        return context.getSharedPreferences(PREFS, Context.MODE_PRIVATE);
    }

    public static boolean isEnabled() {
        SharedPreferences p = prefs();
        return p != null && p.getBoolean(KEY_ENABLED, false);
    }

    public static void setEnabled(boolean value) {
        SharedPreferences p = prefs();
        if (p != null) {
            p.edit().putBoolean(KEY_ENABLED, value).apply();
        }
    }

    public static float get(String key, float fallback) {
        SharedPreferences p = prefs();
        return p == null ? fallback : p.getFloat(key, fallback);
    }

    public static void set(String key, float value) {
        SharedPreferences p = prefs();
        if (p != null) {
            p.edit().putFloat(key, value).apply();
        }
    }

    public static float getSize() {
        return get(KEY_SIZE, DEFAULT_SIZE);
    }

    public static float getSpeed() {
        return get(KEY_SPEED, DEFAULT_SPEED);
    }

    public static float getDensity() {
        return get(KEY_DENSITY, DEFAULT_DENSITY);
    }

    public static float getWind() {
        return get(KEY_WIND, DEFAULT_WIND);
    }

    /** Тот же экземпляр SharedPreferences, что и у оверлея, — иначе слушатель молчит. */
    public static SharedPreferences listenerTarget() {
        return prefs();
    }
}
