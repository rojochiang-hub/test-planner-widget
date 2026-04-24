# 主弹出面板：四 Tab 导航（今日 / 本周 / 本月 / 本年），固定宽度 320px
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QTabWidget,
    QLabel, QPushButton,
)
from PyQt6.QtCore import Qt, QDate, QEvent, pyqtSignal

from core.database import Database
from core.theme_manager import ThemeManager
from core.settings_manager import SettingsManager
from .daily_view import DailyView


class Panel(QWidget):
    close_requested = pyqtSignal()

    def __init__(self, db: Database, theme_mgr: ThemeManager):
        super().__init__()
        self.db = db
        self.theme_mgr = theme_mgr
        self.setWindowTitle('📅 日程管理')
        self.setFixedWidth(320)
        self.setFixedHeight(520)
        self.setWindowFlags(Qt.WindowType.Window)
        self.theme_mgr.theme_changed.connect(self._apply_theme)
        self._setup_ui()
        self._apply_theme()

    def _setup_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        self._header = _Header(
            self.theme_mgr,
            on_close=self.close_requested.emit,
            on_summary=self._open_summary,
            on_settings=self._open_settings,
        )
        root.addWidget(self._header)

        self.tabs = QTabWidget()
        self.tabs.setDocumentMode(True)

        self.daily_view = DailyView(self.db, self.theme_mgr)
        self.tabs.addTab(self.daily_view, '今日')
        self.tabs.addTab(_Placeholder('本周视图即将上线', self.theme_mgr), '本周')
        self.tabs.addTab(_Placeholder('本月视图即将上线', self.theme_mgr), '本月')
        self.tabs.addTab(_Placeholder('年度视图即将上线', self.theme_mgr), '本年')

        root.addWidget(self.tabs)
        self._tabs_root = root

    def _apply_theme(self):
        c = self.theme_mgr.colors
        self.setStyleSheet(
            f'QWidget {{ background: {c["bg"]}; font-family: "Microsoft YaHei UI"; }}'
        )
        self._header._apply_theme()
        self.tabs.setStyleSheet(f'''
            QTabWidget::pane {{ border: none; background: {c["bg"]}; }}
            QTabBar::tab {{
                padding: 7px 16px; color: {c["text2"]};
                border: none; border-bottom: 2px solid transparent;
                background: transparent; font-size: 13px;
            }}
            QTabBar::tab:selected {{
                color: {c["accent"]}; border-bottom: 2px solid {c["accent"]}; font-weight: bold;
            }}
            QTabBar::tab:hover {{ color: {c["accent"]}; }}
        ''')
        self.daily_view._apply_theme()

    def _open_summary(self):
        from .summary_dialog import SummaryDialog
        dlg = SummaryDialog(self.db, self.theme_mgr, parent=self)
        dlg.exec()

    def _open_settings(self):
        from .settings_dialog import SettingsDialog
        dlg = SettingsDialog(self.db, self.theme_mgr, parent=self)
        dlg.exec()
        self.daily_view._reload_categories()
        self.daily_view.refresh()

    def showEvent(self, event):
        super().showEvent(event)
        self.daily_view.refresh()

    def closeEvent(self, event):
        event.ignore()
        self.hide()

    def changeEvent(self, event):
        """面板失去激活焦点时，若开启自动收起则隐藏"""
        if event.type() == QEvent.Type.ActivationChange:
            if not self.isActiveWindow():
                if SettingsManager().get('auto_hide_on_blur', False):
                    self.hide()
        super().changeEvent(event)

    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_Escape:
            self.close_requested.emit()
        else:
            super().keyPressEvent(event)


class _Header(QWidget):
    def __init__(self, theme_mgr: ThemeManager, on_close=None, on_summary=None, on_settings=None):
        super().__init__()
        self.theme_mgr = theme_mgr
        self._on_close = on_close
        self._on_summary = on_summary
        self._on_settings = on_settings
        self.setFixedHeight(46)
        self._build()

    def _build(self):
        layout = QHBoxLayout(self)
        layout.setContentsMargins(14, 0, 8, 0)

        date_str = QDate.currentDate().toString('yyyy年M月d日 dddd')
        self._date_lbl = QLabel(f'📅  {date_str}')
        self._date_lbl.setStyleSheet(
            'color:white; font-size:13px; font-weight:bold; background: transparent;'
        )
        layout.addWidget(self._date_lbl)
        layout.addStretch()

        _btn_style = '''
            QPushButton {
                color: rgba(255,255,255,180); background: transparent;
                border: none; font-size: 15px; border-radius: 14px;
            }
            QPushButton:hover { color: white; background: rgba(255,255,255,40); }
        '''

        if self._on_settings:
            settings_btn = QPushButton('⚙')
            settings_btn.setFixedSize(28, 28)
            settings_btn.setToolTip('设置')
            settings_btn.setStyleSheet(_btn_style)
            settings_btn.clicked.connect(self._on_settings)
            layout.addWidget(settings_btn)

        if self._on_summary:
            summary_btn = QPushButton('📊')
            summary_btn.setFixedSize(28, 28)
            summary_btn.setToolTip('今日总结')
            summary_btn.setStyleSheet(_btn_style)
            summary_btn.clicked.connect(self._on_summary)
            layout.addWidget(summary_btn)

        if self._on_close:
            close_btn = QPushButton('×')
            close_btn.setFixedSize(28, 28)
            close_btn.setToolTip('隐藏面板（程序仍在后台运行）')
            close_btn.setStyleSheet('''
                QPushButton {
                    color: rgba(255,255,255,180); background: transparent;
                    border: none; font-size: 18px; border-radius: 14px;
                }
                QPushButton:hover { color: white; background: rgba(255,255,255,40); }
            ''')
            close_btn.clicked.connect(self._on_close)
            layout.addWidget(close_btn)

    def _apply_theme(self):
        c = self.theme_mgr.colors
        self.setStyleSheet(f'background: {c["header"]};')


class _Placeholder(QLabel):
    def __init__(self, text: str, theme_mgr: ThemeManager):
        super().__init__(text)
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setStyleSheet(f'color: {theme_mgr.colors["text2"]}; font-size: 13px;')
