"""Central QSS built only from design tokens. No gradients anywhere."""
from __future__ import annotations

from PySide6.QtGui import QColor, QPalette
from PySide6.QtWidgets import QApplication

from intentiq.config import data_dir
from intentiq.ui import tokens as t
from intentiq.ui.icons import pixmap

C = t.COLORS


def _arrow_url() -> str:
    path = data_dir() / "cache"
    path.mkdir(exist_ok=True)
    f = path / "chev_down.png"
    pixmap("chev_down", C["text_secondary"], 14).save(str(f), "PNG")
    return f.as_posix()


def build_qss(arrow_url: str = "") -> str:
    chips = "\n".join(
        f'QLabel[chip="{k}"] {{ background: {bg}; color: {fg}; }}'
        for k, (bg, fg) in {**t.INTENT_CHIPS, **t.STATES}.items())
    return f"""
QMainWindow, QDialog, QWidget#Root {{ background: {C['background']}; }}
QWidget {{ font-family: {t.FONT_STACK}; font-size: 14px; color: {C['text_primary']}; }}
QLabel {{ background: transparent; }}
QLabel[role="h1"] {{ font-size: 26px; font-weight: 700; }}
QLabel[role="h2"] {{ font-size: 16px; font-weight: 600; }}
QLabel[role="stat"] {{ font-size: 30px; font-weight: 700; }}
QLabel[role="muted"] {{ color: {C['text_secondary']}; }}
QLabel[role="small"] {{ color: {t.TEXT_SECONDARY_SMALL}; font-size: 12px; }}
QLabel[role="section"] {{ color: {t.TEXT_SECONDARY_SMALL}; font-size: 11px; font-weight: 600; }}
QLabel[role="error"] {{ color: {t.STATES['error'][1]}; }}
QLabel[chip] {{ border-radius: 11px; padding: 3px 12px; font-size: 12px; font-weight: 600; }}
{chips}

QFrame#Card, QFrame#DropZone {{ background: {C['surface']}; border: 1px solid {C['border']}; border-radius: {t.RADIUS_CARD}px; }}
QFrame#DropZone {{ border-style: dashed; }}
QFrame#DropZone[active="true"] {{ border: 2px dashed {C['text_primary']}; background: {C['platinum']}; }}
QFrame#Sidebar {{ background: {C['background']}; border: none; border-right: 1px solid {C['border']}; }}
QFrame#Header {{ background: {C['surface']}; border: none; border-bottom: 1px solid {C['border']}; }}
QFrame#ProjectCard {{ background: {C['surface']}; border: 1px solid {C['border']}; border-radius: 12px; }}
QFrame#ProjectCard:hover {{ background: {C['platinum']}; }}
QFrame#ProjectCard:focus {{ border: 2px solid {C['text_primary']}; }}

QPushButton {{ min-height: {t.CONTROL_HEIGHT - 2}px; padding: 0 18px; border-radius: {t.RADIUS_CAPSULE}px;
              font-weight: 600; border: 1px solid transparent; }}
QPushButton[variant="primary"] {{ background: {C['text_primary']}; color: {C['surface']}; border-color: {C['text_primary']}; }}
QPushButton[variant="primary"]:focus {{ border: 2px solid {C['surface']}; }}
QPushButton[variant="primary"]:disabled {{ background: {C['platinum']}; color: {t.TEXT_SECONDARY_SMALL}; border-color: {C['border']}; }}
QPushButton[variant="secondary"] {{ background: {C['surface']}; color: {C['text_primary']}; border: 1px solid {C['border']}; }}
QPushButton[variant="secondary"]:hover {{ background: {C['platinum']}; }}
QPushButton[variant="tertiary"] {{ background: {C['platinum']}; color: {C['text_primary']}; }}
QPushButton[variant="tertiary"]:hover {{ border-color: {C['border']}; }}
QPushButton[variant="secondary"]:focus, QPushButton[variant="tertiary"]:focus {{ border: 2px solid {C['text_primary']}; }}
QPushButton:disabled {{ color: {t.TEXT_SECONDARY_SMALL}; }}
QPushButton#NavButton {{ background: transparent; border: 2px solid transparent; text-align: left; padding: 0 14px;
                         font-weight: 500; min-height: 38px; }}
QPushButton#NavButton:hover {{ background: {C['platinum']}; }}
QPushButton#NavButton:checked {{ background: {C['platinum']}; font-weight: 700; }}
QPushButton#NavButton:focus {{ border: 2px solid {C['text_primary']}; }}
QPushButton#IconButton {{ background: transparent; border: 1px solid transparent; padding: 0; min-width: 32px; max-width: 32px; min-height: 32px; border-radius: 16px; }}
QPushButton#IconButton:hover {{ background: {C['platinum']}; }}
QPushButton#IconButton:focus {{ border: 2px solid {C['text_primary']}; }}

QLineEdit, QComboBox, QSpinBox {{ background: {C['surface']}; border: 1px solid {C['border']}; border-radius: {t.RADIUS_CAPSULE}px;
                                  min-height: {t.CONTROL_HEIGHT - 2}px; padding: 0 16px; selection-background-color: {C['platinum']};
                                  selection-color: {C['text_primary']}; }}
QLineEdit:focus, QComboBox:focus, QSpinBox:focus {{ border: 2px solid {C['text_primary']}; padding: 0 15px; }}
QLineEdit:disabled, QComboBox:disabled, QSpinBox:disabled {{ background: {C['background']}; color: {t.TEXT_SECONDARY_SMALL}; }}
QComboBox::drop-down {{ border: none; width: 30px; }}
QComboBox::down-arrow {{ image: url({arrow_url}); width: 14px; height: 14px; }}
QComboBox QAbstractItemView {{ background: {C['surface']}; border: 1px solid {C['border']}; outline: 0; padding: 4px;
                               selection-background-color: {C['platinum']}; selection-color: {C['text_primary']}; }}
QMenu {{ background: {C['surface']}; border: 1px solid {C['border']}; padding: 6px; }}
QMenu::item {{ padding: 7px 18px; border-radius: 8px; }}
QMenu::item:selected {{ background: {C['platinum']}; }}
QToolTip {{ background: {C['surface']}; color: {C['text_primary']}; border: 1px solid {C['border']}; padding: 5px 8px; }}

QCheckBox {{ spacing: 8px; }}
QCheckBox::indicator {{ width: 16px; height: 16px; border: 1px solid {C['text_secondary']}; border-radius: 4px; background: {C['surface']}; }}
QCheckBox::indicator:checked {{ background: {C['text_primary']}; border-color: {C['text_primary']}; }}
QCheckBox:focus {{ color: {C['text_primary']}; }}

QTableView, QTableWidget, QListWidget {{ background: {C['surface']}; border: 1px solid {C['border']}; border-radius: 12px;
    gridline-color: {C['border']}; selection-background-color: {C['platinum']}; selection-color: {C['text_primary']}; outline: 0; }}
QTableView::item, QTableWidget::item {{ padding: 4px 10px; border-bottom: 1px solid {C['border']}; }}
QTableView::item:hover, QTableWidget::item:hover, QListWidget::item:hover {{ background: {C['platinum']}; }}
QTableView::item:selected, QTableWidget::item:selected {{ background: {C['platinum']}; color: {C['text_primary']}; }}
QListWidget::item {{ padding: 8px 10px; border-radius: 8px; }}
QListWidget::item:selected {{ background: {C['platinum']}; color: {C['text_primary']}; }}
QHeaderView::section {{ background: {C['surface']}; color: {t.TEXT_SECONDARY_SMALL}; border: none; border-bottom: 1px solid {C['border']};
                        padding: 8px 10px; font-weight: 600; }}
QTableCornerButton::section {{ background: {C['surface']}; border: none; }}

QTabWidget::pane {{ border: none; top: 6px; }}
QTabBar::tab {{ background: transparent; color: {t.TEXT_SECONDARY_SMALL}; padding: 8px 18px; margin-right: 4px; border-radius: 17px; font-weight: 600; }}
QTabBar::tab:selected {{ background: {C['platinum']}; color: {C['text_primary']}; }}
QTabBar::tab:hover:!selected {{ background: {C['platinum']}; }}
QTabBar::tab:focus {{ border: 2px solid {C['text_primary']}; }}

QProgressBar {{ background: {C['platinum']}; border: none; border-radius: 4px; min-height: 8px; max-height: 8px; text-align: center; }}
QProgressBar::chunk {{ background: {C['text_secondary']}; border-radius: 4px; }}
QProgressBar[fill="charcoal"]::chunk {{ background: {C['text_primary']}; }}
QProgressBar[fill="success"]::chunk {{ background: {t.STATES['success'][1]}; }}
QProgressDialog QProgressBar {{ min-height: 8px; }}

QScrollArea {{ border: none; background: transparent; }}
QScrollBar:vertical {{ background: transparent; width: 12px; margin: 2px; }}
QScrollBar:horizontal {{ background: transparent; height: 12px; margin: 2px; }}
QScrollBar::handle {{ background: {C['border']}; border-radius: 4px; min-height: 28px; min-width: 28px; }}
QScrollBar::handle:hover {{ background: {C['text_secondary']}; }}
QScrollBar::add-line, QScrollBar::sub-line {{ width: 0; height: 0; }}
QScrollBar::add-page, QScrollBar::sub-page {{ background: transparent; }}
QSplitter::handle {{ background: {C['border']}; }}
"""


def install(app: QApplication) -> None:
    app.setStyle("Fusion")
    pal = QPalette()
    for role, key in [(QPalette.Window, "background"), (QPalette.Base, "surface"), (QPalette.AlternateBase, "background"),
                      (QPalette.Button, "surface"), (QPalette.Text, "text_primary"), (QPalette.WindowText, "text_primary"),
                      (QPalette.ButtonText, "text_primary"), (QPalette.ToolTipBase, "surface"),
                      (QPalette.ToolTipText, "text_primary"), (QPalette.Highlight, "platinum"),
                      (QPalette.HighlightedText, "text_primary"), (QPalette.PlaceholderText, "text_secondary")]:
        pal.setColor(role, QColor(C[key]))
    app.setPalette(pal)
    app.setStyleSheet(build_qss(_arrow_url()))
