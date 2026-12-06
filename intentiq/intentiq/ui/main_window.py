from __future__ import annotations

from PySide6.QtCore import QSize, Qt
from PySide6.QtGui import QFont, QKeySequence, QShortcut
from PySide6.QtWidgets import (QButtonGroup, QComboBox, QFrame, QHBoxLayout, QLabel, QMainWindow, QPushButton,
                               QScrollArea, QStackedWidget, QVBoxLayout, QWidget)

from intentiq.config import APP_NAME, COUNTRIES, LANGUAGES, TAGLINE
from intentiq.core.status import engine_status
from intentiq.ui import tokens as t
from intentiq.ui.context import AppContext
from intentiq.ui.icons import icon
from intentiq.ui.pages.base import PhasePage
from intentiq.ui.pages.import_page import ImportPage
from intentiq.ui.pages.overview import OverviewPage
from intentiq.ui.pages.settings import SettingsPage
from intentiq.ui.project_dialogs import ProjectManagerDialog
from intentiq.ui.widgets import ClickableCard, LogoTile, app_icon, chip, label, repolish, set_chip

C = t.COLORS

# (group, key, label, icon, factory)
def _phase(title, sub, phase, scope):
    return lambda ctx: PhasePage(ctx, title, sub, phase, scope)

NAV = [
    ("Workspace", "overview", "Overview", "grid", OverviewPage),
    ("Workspace", "import", "Import Keywords", "upload", ImportPage),
    ("Workspace", "clusters", "Keyword Clusters", "layers", _phase(
        "Keyword Clusters", "Hybrid clustering with manual control and a review queue.", 3,
        ["Offline semantic clustering with strict / balanced / broad modes", "Primary keyword selection and confidence scores",
         "Manual editing: merge, split, move, lock, undo/redo", "Review tab for uncertain keywords"])),
    ("Workspace", "buyer", "Buyer Intelligence", "target", _phase(
        "Buyer Intelligence", "Transparent buyer-intent scoring per keyword and cluster.", 3,
        ["Intent categories, subtypes and customer journey stages", "Buyer Score (0–100) with visible factors and editable weights"])),
    ("Workspace", "market", "Market Research", "chart", _phase(
        "Market Research", "Summaries computed from your own data.", 5,
        ["Demand by cluster, intent and journey stage", "Difficulty vs demand, country comparison, content gaps"])),
    ("Content strategy", "planner", "Content Planner", "file", _phase(
        "Content Planner", "Actionable page-by-page SEO content plan.", 5,
        ["Page recommendations, titles, slugs, headings, priority scoring"])),
    ("Content strategy", "architecture", "Site Architecture", "sitemap", _phase(
        "Site Architecture", "SEO-friendly hierarchy from approved clusters.", 5,
        ["Tree, table, diagram and URL views; orphan and depth detection"])),
    ("Content strategy", "linking", "Internal Linking", "link", _phase(
        "Internal Linking", "Relevant internal link recommendations.", 6,
        ["Source/destination pages, anchor text, relationship type, relevance"])),
    ("Content strategy", "cannibal", "Cannibalization", "alert", _phase(
        "Cannibalization", "Detect competing pages before publishing.", 5,
        ["Risk levels with explanations and recommended actions"])),
    ("Preferences", "export", "Export Center", "download", _phase(
        "Export Center", "XLSX and CSV exports.", 6,
        ["Complete project workbook, cluster, plan, duplicate and raw-data exports"])),
    ("Preferences", "settings", "Settings & API", "sliders", SettingsPage),
]


class NavButton(QPushButton):
    def __init__(self, text: str, icon_name: str):
        super().__init__()
        self.setObjectName("NavButton")
        self.setCheckable(True)
        self.setCursor(Qt.PointingHandCursor)
        self._text, self._icon = text, icon_name
        self.setToolTip(text)
        self.setAccessibleName(text)
        self.setIconSize(QSize(18, 18))
        self.toggled.connect(self._sync)
        self._sync(False)
        self.set_collapsed(False)

    def _sync(self, checked: bool):
        self.setIcon(icon(self._icon, C["text_primary"] if checked else C["text_secondary"], 18))

    def set_collapsed(self, collapsed: bool):
        self.setText("" if collapsed else "  " + self._text.replace("&", "&&"))


class Sidebar(QFrame):
    def __init__(self, on_project_click):
        super().__init__()
        self.setObjectName("Sidebar")
        self.collapsed = False
        self.setFixedWidth(t.SIDEBAR_WIDTH)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(12, 12, 12, 14)
        lay.setSpacing(4)
        top = QHBoxLayout()
        self.toggle = QPushButton()
        self.toggle.setObjectName("IconButton")
        self.toggle.setToolTip("Collapse sidebar (Ctrl+B)")
        self.toggle.setAccessibleName("Collapse or expand sidebar")
        self.toggle.setIcon(icon("chev_left", C["text_secondary"], 18))
        self.toggle.setCursor(Qt.PointingHandCursor)
        top.addStretch()
        top.addWidget(self.toggle)
        lay.addLayout(top)
        self.group = QButtonGroup(self)
        self.group.setExclusive(True)
        self.buttons: dict[str, NavButton] = {}
        self.section_labels: list[QLabel] = []
        current = None
        for grp, key, text, ic, _ in NAV:
            if grp != current:
                current = grp
                sl = label(grp, "section")
                sl.setContentsMargins(14, 12, 0, 4)
                self.section_labels.append(sl)
                lay.addWidget(sl)
            b = NavButton(text, ic)
            self.group.addButton(b)
            self.buttons[key] = b
            lay.addWidget(b)
        lay.addStretch()
        self.card = ClickableCard()
        self.card.setAccessibleName("Current project. Open the project manager.")
        cl = QHBoxLayout(self.card)
        cl.setContentsMargins(14, 10, 14, 10)
        self.card_icon = QLabel()
        self.card_icon.setPixmap(icon("folder", C["text_secondary"], 18).pixmap(18, 18))
        self.card_icon.hide()
        col = QVBoxLayout()
        col.setSpacing(1)
        self.card_label = label("Current project", "section")
        self.project_name = QLabel("")
        self.project_name.setStyleSheet("font-weight: 700;")
        self.project_sub = label("Keyword workspace", "small")
        for w in (self.card_label, self.project_name, self.project_sub):
            col.addWidget(w)
        cl.addWidget(self.card_icon)
        cl.addLayout(col)
        self.card.clicked.connect(on_project_click)
        lay.addWidget(self.card)
        self.toggle.clicked.connect(lambda: self.set_collapsed(not self.collapsed))

    def set_collapsed(self, c: bool):
        self.collapsed = c
        self.setFixedWidth(t.SIDEBAR_COLLAPSED_WIDTH if c else t.SIDEBAR_WIDTH)
        for b in self.buttons.values():
            b.set_collapsed(c)
        for s in self.section_labels:
            s.setVisible(not c)
        for w in (self.card_label, self.project_name, self.project_sub):
            w.setVisible(not c)
        self.card_icon.setVisible(c)
        self.toggle.setIcon(icon("chev_right" if c else "chev_left", C["text_secondary"], 18))
        self.toggle.setToolTip(("Expand" if c else "Collapse") + " sidebar (Ctrl+B)")

    def set_project(self, name: str, sub: str):
        self.project_name.setText(name)
        self.project_sub.setText(sub)
        self.card.setToolTip(f"{name} — click to manage projects")


class MainWindow(QMainWindow):
    def __init__(self, ctx: AppContext):
        super().__init__()
        self.ctx = ctx
        self.setWindowTitle(f"{APP_NAME} — {TAGLINE}")
        self.setWindowIcon(app_icon())
        self.setMinimumSize(1100, 700)
        self.resize(1360, 860)
        root = QWidget()
        root.setObjectName("Root")
        self.setCentralWidget(root)
        outer = QVBoxLayout(root)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        # Header
        header = QFrame()
        header.setObjectName("Header")
        hl = QHBoxLayout(header)
        hl.setContentsMargins(20, 10, 24, 10)
        hl.setSpacing(12)
        hl.addWidget(LogoTile(40))
        col = QVBoxLayout()
        col.setSpacing(0)
        word = QLabel(f'INTENT<span style="color:{C["text_secondary"]}">IQ</span>')
        wf = QFont(word.font())
        wf.setPointSizeF(13.5)
        wf.setWeight(QFont.ExtraBold)
        wf.setLetterSpacing(QFont.AbsoluteSpacing, 1.6)
        word.setFont(wf)
        word.setAccessibleName("IntentIQ")
        sub = label(TAGLINE, "section")
        col.addWidget(word)
        col.addWidget(sub)
        hl.addLayout(col)
        hl.addStretch()
        text, kind = engine_status()
        self.pill = chip(text, kind)
        self.pill.setToolTip("Local semantic model status. IntentIQ only says “Offline ready” when the model is installed.")
        hl.addWidget(self.pill)
        outer.addWidget(header)

        body = QHBoxLayout()
        body.setSpacing(0)
        outer.addLayout(body, 1)
        self.sidebar = Sidebar(self.open_project_manager)
        body.addWidget(self.sidebar)

        right = QVBoxLayout()
        right.setContentsMargins(0, 0, 0, 0)
        # Top control bar
        bar = QHBoxLayout()
        bar.setContentsMargins(32, 16, 32, 10)
        bar.setSpacing(10)
        self.country = QComboBox()
        self.country.addItems(COUNTRIES)
        self.country.setAccessibleName("Target country")
        self.language = QComboBox()
        self.language.addItems(LANGUAGES)
        self.language.setAccessibleName("Target language")
        bar.addWidget(label("Country", "muted"))
        bar.addWidget(self.country)
        bar.addWidget(label("Language", "muted"))
        bar.addWidget(self.language)
        bar.addStretch()
        self.demo_badge = label("Demo", "small")   # shown only when a labeled sample workspace is open
        self.demo_badge.setStyleSheet(f"border: 1px solid {C['text_secondary']}; border-radius: 10px; padding: 2px 10px;")
        self.demo_badge.hide()
        bar.addWidget(self.demo_badge)
        right.addLayout(bar)
        self.stack = QStackedWidget()
        right.addWidget(self.stack, 1)
        body.addLayout(right, 1)

        self.pages: dict[str, QWidget] = {}
        for _, key, _, _, factory in NAV:
            page = factory(ctx)
            self.pages[key] = page
            self.stack.addWidget(page)
            self.sidebar.buttons[key].clicked.connect(lambda _=False, k=key: self.show_page(k))
        self.country.currentTextChanged.connect(lambda v: self._save_bar(country=v))
        self.language.currentTextChanged.connect(lambda v: self._save_bar(language=v))
        ctx.project_changed.connect(lambda *_: self._sync_project())
        ctx.data_changed.connect(self._sync_project)

        QShortcut(QKeySequence("Ctrl+B"), self, activated=lambda: self.sidebar.set_collapsed(not self.sidebar.collapsed))
        QShortcut(QKeySequence("Ctrl+O"), self, activated=self.open_project_manager)
        QShortcut(QKeySequence("Ctrl+I"), self, activated=lambda: (self.show_page("import"), self.pages["import"].browse()))
        self.show_page("overview")
        self._sync_project()

    def show_page(self, key: str):
        self.sidebar.buttons[key].setChecked(True)
        self.stack.setCurrentWidget(self.pages[key])
        self.pages[key].refresh()

    def _save_bar(self, **fields):
        if self.ctx.project_id is not None and any(self.ctx.project[k] != v for k, v in fields.items()):
            self.ctx.update_project(**fields)

    def _sync_project(self):
        p = self.ctx.project
        if not p:
            return
        self.sidebar.set_project(p["name"], p["seed_keyword"] or "Keyword workspace")
        for cb, v in ((self.country, p["country"]), (self.language, p["language"])):
            cb.blockSignals(True)
            cb.setCurrentText(v)
            cb.blockSignals(False)
        self.setWindowTitle(f"{p['name']} — {APP_NAME}")

    def open_project_manager(self):
        dlg = ProjectManagerDialog(self.ctx, self)
        dlg.project_opened.connect(self.ctx.open_project)
        dlg.exec()
        self._sync_project()
