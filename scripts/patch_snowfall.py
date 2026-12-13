#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Добавляет снегопад в исходники Forkgram 13.1.1.

Что делает:
  1. кладёт четыре новых класса и иконку в дерево;
  2. в LaunchActivity вешает оверлей последним ребёнком корневого FrameLayout;
  3. в SettingsActivity добавляет строку «Снежинки» и обработчик её нажатия.

Почему оверлей в LaunchActivity, а не в каждом экране: LaunchActivity — это
единственное окно, в котором живут все фрагменты (чаты, настройки, профиль).
Один View поверх корневого контейнера даёт снег сразу везде и ровно один раз.

Скрипт идемпотентен: повторный запуск на уже пропатченном дереве ничего не
ломает, а если якорь не найден — падает с внятным сообщением. Молча «не
пропатчилось» здесь дороже ошибки: сборка идёт сорок минут.
"""

from __future__ import annotations

import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
SNOW_DIR = HERE / "snowfall"

COMPONENTS_DIR = "TMessagesProj/src/main/java/org/telegram/ui/Components"
UI_DIR = "TMessagesProj/src/main/java/org/telegram/ui"
DRAWABLE_DIR = "TMessagesProj/src/main/res/drawable"

COPIES = {
    "SnowfallConfig.java": COMPONENTS_DIR,
    "SnowfallView.java": COMPONENTS_DIR,
    "SnowSlider.java": COMPONENTS_DIR,
    "SnowfallSettingsActivity.java": UI_DIR,
    "ic_snowfall.xml": DRAWABLE_DIR,
}

IMPORT_ANCHOR = "import org.telegram.ui.Components.SizeNotifierFrameLayout;\n"
IMPORT_LINE = "import org.telegram.ui.Components.SnowfallView;\n"

FIELD_ANCHOR = "    public ActionBarLayout actionBarLayout;\n"
FIELD_LINE = "    private SnowfallView snowfallView;\n"

CREATE_ANCHOR = "        checkFrameMetrics();\n"
CREATE_BLOCK = """        // KiteGrams: снегопад поверх всего окна. View не clickable, поэтому
        // касания проходят сквозь него к экрану под ним.
        snowfallView = new SnowfallView(this);
        frameLayout.addView(snowfallView, new FrameLayout.LayoutParams(
                FrameLayout.LayoutParams.MATCH_PARENT, FrameLayout.LayoutParams.MATCH_PARENT));
        checkFrameMetrics();
"""

ROW_ANCHOR = (
    "        items.add(SettingCell.Factory.of(10, IconBackgroundColors.PURPLE.top, "
    "IconBackgroundColors.PURPLE.bottom, R.drawable.settings_language, "
    "getString(R.string.SettingsLanguage), LocaleController.getCurrentLanguageName()));\n"
)
ROW_LINE = (
    '        items.add(SettingCell.Factory.of(27, 0xFF6FB7E8, 0xFF3B82C4, '
    'R.drawable.ic_snowfall, "Снежинки", "Падающий снег на экране"));\n'
)

CASE_ANCHOR = (
    "            case 10:\n"
    "                presentSettingFragment(new LanguageSelectActivity());\n"
    "                break;\n"
)
CASE_BLOCK = """            case 27:
                presentSettingFragment(new SnowfallSettingsActivity());
                break;
"""

problems: list[str] = []


def read(path: Path) -> str:
    # newline="" — иначе Python на Windows превратит LF в CRLF и весь файл
    # покажет diff целиком. В CI Linux это незаметно, локально — ломает проверку.
    with open(path, encoding="utf-8", newline="") as handle:
        return handle.read()


def write(path: Path, text: str) -> None:
    with open(path, "w", encoding="utf-8", newline="") as handle:
        handle.write(text)


def copy_sources(tree: Path) -> None:
    for name, target_dir in COPIES.items():
        source = SNOW_DIR / name
        if not source.is_file():
            problems.append("нет исходника: %s" % source)
            continue
        destination_dir = tree / target_dir
        destination_dir.mkdir(parents=True, exist_ok=True)
        destination = destination_dir / name
        shutil.copyfile(source, destination)
        print("  + %s" % destination.relative_to(tree))


def replace_once(path: Path, anchor: str, addition: str, marker: str, label: str) -> None:
    """Вставляет addition вместо anchor, но только если правки ещё нет."""
    text = read(path)
    if marker in text:
        print("  = %s: уже пропатчено" % label)
        return
    count = text.count(anchor)
    if count != 1:
        problems.append("%s: якорь найден %d раз вместо одного в %s"
                        % (label, count, path.name))
        return
    write(path, text.replace(anchor, addition))
    print("  ~ %s" % label)


def patch_launch_activity(tree: Path) -> None:
    path = tree / UI_DIR / "LaunchActivity.java"
    if not path.is_file():
        problems.append("нет файла: %s" % path)
        return

    replace_once(path, IMPORT_ANCHOR, IMPORT_ANCHOR + IMPORT_LINE,
                 IMPORT_LINE, "LaunchActivity: import")

    replace_once(path, FIELD_ANCHOR, FIELD_ANCHOR + FIELD_LINE,
                 FIELD_LINE, "LaunchActivity: поле оверлея")

    replace_once(path, CREATE_ANCHOR, CREATE_BLOCK,
                 "snowfallView = new SnowfallView(this);", "LaunchActivity: создание оверлея")


def patch_settings_activity(tree: Path) -> None:
    path = tree / UI_DIR / "SettingsActivity.java"
    if not path.is_file():
        problems.append("нет файла: %s" % path)
        return

    replace_once(path, ROW_ANCHOR, ROW_ANCHOR + ROW_LINE,
                 'R.drawable.ic_snowfall', "SettingsActivity: строка «Снежинки»")

    replace_once(path, CASE_ANCHOR, CASE_ANCHOR + CASE_BLOCK,
                 "new SnowfallSettingsActivity()", "SettingsActivity: обработчик нажатия")


def main() -> int:
    if len(sys.argv) != 2:
        print("usage: patch_snowfall.py <путь к дереву forkgram>", file=sys.stderr)
        return 2
    tree = Path(sys.argv[1])
    if not (tree / "TMessagesProj").is_dir():
        print("не похоже на дерево Telegram: %s" % tree, file=sys.stderr)
        return 2

    print("снегопад: копирую классы")
    copy_sources(tree)
    print("снегопад: правлю LaunchActivity")
    patch_launch_activity(tree)
    print("снегопад: правлю SettingsActivity")
    patch_settings_activity(tree)

    if problems:
        print("\nНЕ ПРОПАТЧЕНО:", file=sys.stderr)
        for problem in problems:
            print("  - %s" % problem, file=sys.stderr)
        return 1

    print("снегопад: готово")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
