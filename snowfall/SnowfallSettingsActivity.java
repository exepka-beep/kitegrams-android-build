package org.telegram.ui;

import android.content.Context;
import android.util.TypedValue;
import android.view.Gravity;
import android.view.View;
import android.widget.FrameLayout;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.TextView;

import org.telegram.messenger.AndroidUtilities;
import org.telegram.messenger.R;
import org.telegram.ui.ActionBar.ActionBar;
import org.telegram.ui.ActionBar.BaseFragment;
import org.telegram.ui.ActionBar.Theme;
import org.telegram.ui.Cells.HeaderCell;
import org.telegram.ui.Cells.TextCheckCell2;
import org.telegram.ui.Components.LayoutHelper;
import org.telegram.ui.Components.SnowSlider;
import org.telegram.ui.Components.SnowfallConfig;

import java.util.ArrayList;
import java.util.Locale;

/**
 * Экран «Снежинки»: включение и три ползунка — размер, скорость, плотность,
 * плюс боковой ветер.
 *
 * Собирается вручную из LinearLayout, а не через UniversalAdapter: строк здесь
 * пять и они не переиспользуются, адаптер с UItem дал бы больше кода, чем пользы.
 */
public class SnowfallSettingsActivity extends BaseFragment {

    private TextCheckCell2 enableCell;
    private final ArrayList<View> sliderRows = new ArrayList<>();
    private TextView hintView;

    @Override
    public View createView(Context context) {
        actionBar.setBackButtonImage(R.drawable.ic_ab_back);
        actionBar.setAllowOverlayTitle(true);
        actionBar.setTitle("Снежинки");
        actionBar.setActionBarMenuOnItemClick(new ActionBar.ActionBarMenuOnItemClick() {
            @Override
            public void onItemClick(int id) {
                if (id == -1) {
                    finishFragment();
                }
            }
        });

        FrameLayout root = new FrameLayout(context);
        root.setBackgroundColor(Theme.getColor(Theme.key_windowBackgroundGray));

        ScrollView scrollView = new ScrollView(context);
        scrollView.setFillViewport(true);
        root.addView(scrollView, LayoutHelper.createFrame(LayoutHelper.MATCH_PARENT, LayoutHelper.MATCH_PARENT));

        LinearLayout content = new LinearLayout(context);
        content.setOrientation(LinearLayout.VERTICAL);
        scrollView.addView(content, new ScrollView.LayoutParams(
                ScrollView.LayoutParams.MATCH_PARENT, ScrollView.LayoutParams.WRAP_CONTENT));

        HeaderCell header = new HeaderCell(context);
        header.setText("СНЕЖИНКИ");
        content.addView(header, LayoutHelper.createLinear(LayoutHelper.MATCH_PARENT, LayoutHelper.WRAP_CONTENT));

        LinearLayout section = new LinearLayout(context);
        section.setOrientation(LinearLayout.VERTICAL);
        section.setBackgroundColor(Theme.getColor(Theme.key_windowBackgroundWhite));
        content.addView(section, LayoutHelper.createLinear(LayoutHelper.MATCH_PARENT, LayoutHelper.WRAP_CONTENT));

        enableCell = new TextCheckCell2(context);
        enableCell.setTextAndCheck("Снежинки на экране", SnowfallConfig.isEnabled(), true);
        enableCell.setOnClickListener(v -> {
            boolean next = !enableCell.isChecked();
            enableCell.setChecked(next);
            SnowfallConfig.setEnabled(next);
            updateEnabledState();
        });
        section.addView(enableCell, LayoutHelper.createLinear(LayoutHelper.MATCH_PARENT, LayoutHelper.WRAP_CONTENT));

        section.addView(buildSliderRow(context, "Размер", SnowfallConfig.KEY_SIZE,
                SnowfallConfig.getSize(), true, value -> "×" + String.format(Locale.US, "%.1f", 0.55f + value * 1.45f)));
        section.addView(buildSliderRow(context, "Скорость падения", SnowfallConfig.KEY_SPEED,
                SnowfallConfig.getSpeed(), true, value -> "×" + String.format(Locale.US, "%.1f", 0.45f + value * 1.55f)));
        section.addView(buildSliderRow(context, "Плотность", SnowfallConfig.KEY_DENSITY,
                SnowfallConfig.getDensity(), true, value -> String.format(Locale.US, "%d шт.", 24 + Math.round(value * 196))));
        section.addView(buildSliderRow(context, "Боковой ветер", SnowfallConfig.KEY_WIND,
                SnowfallConfig.getWind(), false, value -> String.format(Locale.US, "%d%%", Math.round(value * 100))));

        hintView = new TextView(context);
        hintView.setText("Снег рисуется поверх окон приложения и не выходит за его пределы. "
                + "На других экранах телефона и в уведомлениях его не будет.");
        hintView.setTextSize(TypedValue.COMPLEX_UNIT_DIP, 13);
        hintView.setTextColor(Theme.getColor(Theme.key_windowBackgroundWhiteGrayText2));
        hintView.setLineSpacing(AndroidUtilities.dp(2), 1f);
        hintView.setPadding(AndroidUtilities.dp(21), AndroidUtilities.dp(12), AndroidUtilities.dp(21), AndroidUtilities.dp(12));
        content.addView(hintView, LayoutHelper.createLinear(LayoutHelper.MATCH_PARENT, LayoutHelper.WRAP_CONTENT));

        fragmentView = root;
        updateEnabledState();
        return fragmentView;
    }

    private interface ValueFormatter {
        String format(float value);
    }

    private View buildSliderRow(Context context, String title, final String key, float initial,
                                boolean divider, final ValueFormatter formatter) {
        LinearLayout row = new LinearLayout(context);
        row.setOrientation(LinearLayout.VERTICAL);
        row.setPadding(AndroidUtilities.dp(21), AndroidUtilities.dp(10), AndroidUtilities.dp(21), AndroidUtilities.dp(6));

        LinearLayout titleRow = new LinearLayout(context);
        titleRow.setOrientation(LinearLayout.HORIZONTAL);
        titleRow.setGravity(Gravity.CENTER_VERTICAL);

        TextView titleView = new TextView(context);
        titleView.setText(title);
        titleView.setTextSize(TypedValue.COMPLEX_UNIT_DIP, 16);
        titleView.setTextColor(Theme.getColor(Theme.key_windowBackgroundWhiteBlackText));
        titleRow.addView(titleView, LayoutHelper.createLinear(0, LayoutHelper.WRAP_CONTENT, 1f));

        final TextView valueView = new TextView(context);
        valueView.setTextSize(TypedValue.COMPLEX_UNIT_DIP, 14);
        valueView.setTextColor(Theme.getColor(Theme.key_windowBackgroundWhiteGrayText2));
        valueView.setText(formatter.format(initial));
        titleRow.addView(valueView, LayoutHelper.createLinear(LayoutHelper.WRAP_CONTENT, LayoutHelper.WRAP_CONTENT));

        row.addView(titleRow, LayoutHelper.createLinear(LayoutHelper.MATCH_PARENT, LayoutHelper.WRAP_CONTENT));

        SnowSlider slider = new SnowSlider(context);
        slider.setValue(initial);
        slider.setOnValueChangedListener(value -> {
            valueView.setText(formatter.format(value));
            SnowfallConfig.set(key, value);
        });
        row.addView(slider, LayoutHelper.createLinear(LayoutHelper.MATCH_PARENT, 40));

        if (divider) {
            View line = new View(context);
            line.setBackgroundColor(Theme.getColor(Theme.key_divider));
            row.addView(line, new LinearLayout.LayoutParams(LinearLayout.LayoutParams.MATCH_PARENT, 1));
        }

        sliderRows.add(row);
        return row;
    }

    private void updateEnabledState() {
        boolean enabled = SnowfallConfig.isEnabled();
        for (View row : sliderRows) {
            row.setAlpha(enabled ? 1f : 0.45f);
            setRowEnabled(row, enabled);
        }
        if (hintView != null) {
            hintView.setAlpha(enabled ? 1f : 0.6f);
        }
    }

    private void setRowEnabled(View view, boolean enabled) {
        view.setEnabled(enabled);
        if (view instanceof SnowSlider) {
            return;
        }
        if (view instanceof android.view.ViewGroup) {
            android.view.ViewGroup group = (android.view.ViewGroup) view;
            for (int i = 0; i < group.getChildCount(); i++) {
                setRowEnabled(group.getChildAt(i), enabled);
            }
        }
    }
}
