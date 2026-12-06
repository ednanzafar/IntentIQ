import re

import pytest

from intentiq.ui import tokens, theme


def test_qss_uses_only_palette_colours_and_no_gradients():
    qss = theme.build_qss("arrow.png")
    assert "gradient" not in qss.lower()
    found = {h.upper() for h in re.findall(r"#[0-9A-Fa-f]{6}\b", qss)}
    assert found <= tokens.allowed_hex(), found - tokens.allowed_hex()
    for exact in ["#FFFFFF", "#F7F8FA", "#E9EBEF", "#D9DCE1", "#777E89", "#202329"]:
        assert exact in found


def test_palette_values_are_the_specified_ones():
    assert tokens.COLORS == {"surface": "#FFFFFF", "background": "#F7F8FA", "platinum": "#E9EBEF",
                             "border": "#D9DCE1", "text_secondary": "#777E89", "text_primary": "#202329"}


def _luminance(hexcol):
    r, g, b = [int(hexcol[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    f = lambda c: c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b)


def contrast(a, b):
    la, lb = sorted([_luminance(a), _luminance(b)], reverse=True)
    return (la + 0.05) / (lb + 0.05)


def test_contrast_tokens():
    assert contrast(tokens.COLORS["text_primary"], tokens.COLORS["surface"]) >= 7
    assert contrast(tokens.TEXT_SECONDARY_SMALL, tokens.COLORS["surface"]) >= 4.5   # small text
    assert contrast(tokens.TEXT_SECONDARY_SMALL, tokens.COLORS["background"]) >= 4.5
    for bg, fg in [*tokens.INTENT_CHIPS.values(), *tokens.STATES.values()]:
        assert contrast(fg, bg) >= 4.5, (fg, bg)


@pytest.fixture
def window(home, qtbot=None):
    from PySide6.QtWidgets import QApplication
    app = QApplication.instance() or QApplication([])
    theme.install(app)
    from intentiq.core.database import Database
    from intentiq.ui.context import AppContext
    from intentiq.ui.main_window import MainWindow
    ctx = AppContext(Database(home / "ui.db"))
    pid = ctx.projects.create("UI test", "capcut mod apk")
    win = MainWindow(ctx)
    ctx.open_project(pid)
    yield win, ctx
    win.close()


def test_shell_navigation_and_collapse(window):
    from intentiq.ui.main_window import NAV
    win, ctx = window
    assert [b for b in win.sidebar.buttons] == [k for _, k, *_ in NAV]
    for key in win.sidebar.buttons:
        win.show_page(key)
        assert win.stack.currentWidget() is win.pages[key]
    win.sidebar.set_collapsed(True)
    assert win.sidebar.width() == 68 and win.sidebar.buttons["overview"].text() == ""
    win.sidebar.set_collapsed(False)
    assert win.sidebar.buttons["overview"].text().strip() == "Overview"
    assert win.sidebar.buttons["settings"].text().strip() == "Settings && API"   # && renders as a literal &
    assert win.pill.text() == "Model not installed"     # honest: no model bundled in Phase 1


def test_overview_reflects_real_data_and_min_volume(window, home):
    from intentiq.core import importer as imp
    win, ctx = window
    f = home / "k.csv"
    f.write_text("Keyword,Volume\ncapcut,1000\nCAPCUT,900\nvideo editor,50\nunknown vol,\n")
    pf = imp.parse_file(f)
    det = imp.detect_columns(pf.sheets[0])
    imp.import_sheet(ctx.db, ctx.project_id, imp.SheetSelection(pf, pf.sheets[0], det.mapping, det.source_tool))
    ctx.data_changed.emit()
    ov = win.pages["overview"]
    assert ov.stat["active"][0].text() == "3"          # capcut, video editor, unknown vol
    assert ov.stat["demand"][0].text() == "1,050"      # 1000 + 50, never 1900
    ov.min_vol.setValue(100)
    ov.min_vol.editingFinished.emit()
    assert ctx.project["min_volume"] == 100
    assert ov.stat["active"][0].text() == "2"          # capcut + unknown-volume keyword
    assert ov.analyze.isEnabled() is False


def test_country_language_autosave_and_explorer(window, home):
    win, ctx = window
    win.country.setCurrentText("Pakistan")
    win.language.setCurrentText("Urdu")
    assert (ctx.project["country"], ctx.project["language"]) == ("Pakistan", "Urdu")
    page = win.pages["import"]
    assert page.model.total == 0
