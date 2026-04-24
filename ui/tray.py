# 系统托盘：常驻后台，左键 / 气泡点击打开面板，右键菜单含「设置」「退出」
from pathlib import Path

from PyQt6.QtWidgets import QSystemTrayIcon, QMenu, QApplication
from PyQt6.QtGui import QIcon, QPixmap, QPainter, QColor, QBrush, QPen
from PyQt6.QtCore import Qt

from core.database import Database
from core.theme_manager import ThemeManager
from .panel import Panel

ASSETS_DIR = Path(__file__).parent.parent / 'assets'


def _make_icon(dot: bool = False) -> QIcon:
    px = QPixmap(32, 32)
    px.fill(Qt.GlobalColor.transparent)
    p = QPainter(px)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.setBrush(QBrush(QColor('#5C6BC0')))
    p.setPen(Qt.PenStyle.NoPen)
    p.drawRoundedRect(1, 1, 30, 30, 6, 6)
    pen = QPen(QColor('white'), 2)
    pen.setCapStyle(Qt.PenCapStyle.RoundCap)
    p.setPen(pen)
    p.drawLine(8, 12, 24, 12)
    p.drawLine(8, 18, 20, 18)
    p.drawLine(8, 23, 16, 23)
    if dot:
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QBrush(QColor('#FF5252')))
        p.drawEllipse(20, 2, 10, 10)
    p.end()
    return QIcon(px)


def _load_icon(dot: bool = False) -> QIcon:
    path = ASSETS_DIR / ('icon_active.png' if dot else 'icon.png')
    if path.exists():
        icon = QIcon(str(path))
        if not icon.isNull():
            return icon
    return _make_icon(dot=dot)


class TrayIcon(QSystemTrayIcon):
    def __init__(self, db: Database, app: QApplication, theme_mgr: ThemeManager):
        super().__init__(_load_icon())
        self.db = db
        self.app = app
        self.theme_mgr = theme_mgr
        self.panel: Panel | None = None

        self.setToolTip('日程管理')
        self._build_menu()
        self.activated[QSystemTrayIcon.ActivationReason].connect(self._on_activated)
        self.messageClicked.connect(self.open_panel)

    # ── 右键菜单 ──────────────────────────────────────────────

    def _build_menu(self):
        menu = QMenu()
        menu.setStyleSheet('''
            QMenu {
                background: white; border: 1px solid #E0E0E0;
                border-radius: 6px; padding: 4px; font-size: 13px;
            }
            QMenu::item { padding: 7px 18px; border-radius: 4px; }
            QMenu::item:selected { background: #F0F0F0; }
            QMenu::separator { height: 1px; background: #F0F0F0; margin: 3px 8px; }
        ''')
        open_act = menu.addAction('📅  打开面板')
        open_act.triggered.connect(self.open_panel)
        summary_act = menu.addAction('📊  今日总结')
        summary_act.triggered.connect(self._open_summary)
        settings_act = menu.addAction('⚙️  设置')
        settings_act.triggered.connect(self._open_settings)
        menu.addSeparator()
        quit_act = menu.addAction('退出')
        quit_act.triggered.connect(self.app.quit)
        self.setContextMenu(menu)

    # ── 面板操作 ──────────────────────────────────────────────

    def _ensure_panel(self):
        if self.panel is None:
            self.panel = Panel(self.db, self.theme_mgr)
            self.panel.close_requested.connect(self.panel.hide)

    def open_panel(self):
        self._ensure_panel()
        self._reposition()
        self.panel.show()
        self.panel.raise_()

    def _toggle_panel(self):
        self._ensure_panel()
        if self.panel.isVisible():
            self.panel.hide()
        else:
            self.open_panel()

    def _reposition(self):
        screen = self.app.primaryScreen().availableGeometry()
        self._ensure_panel()
        x = screen.right() - self.panel.width() - 12
        y = screen.bottom() - self.panel.height() - 12
        self.panel.move(x, y)

    def _open_summary(self):
        from .summary_dialog import SummaryDialog
        dlg = SummaryDialog(self.db, self.theme_mgr)
        dlg.exec()

    def _open_settings(self):
        from .settings_dialog import SettingsDialog
        dlg = SettingsDialog(self.db, self.theme_mgr)
        dlg.exec()
        if self.panel:
            self.panel.daily_view._reload_categories()
            self.panel.daily_view.refresh()

    # ── 激活事件 ──────────────────────────────────────────────

    def _on_activated(self, reason: QSystemTrayIcon.ActivationReason):
        if reason in (
            QSystemTrayIcon.ActivationReason.Trigger,
            QSystemTrayIcon.ActivationReason.DoubleClick,
        ):
            self._toggle_panel()
