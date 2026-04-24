# 主题管理器：浅色 / 深色色表，跟随系统或手动切换
from PyQt6.QtCore import QObject, pyqtSignal

# ── 色表定义 ────────────────────────────────────────────────
LIGHT: dict = {
    'bg':             '#FAFAFA',
    'content_bg':     '#FFFFFF',
    'text':           '#333333',
    'text2':          '#999999',
    'sep':            '#EBEBEB',
    'accent':         '#5C6BC0',
    'accent_hover':   '#4A5AB0',
    'accent_pressed': '#3A4AA0',
    'header':         'qlineargradient(x1:0,y1:0,x2:1,y2:0,stop:0 #5C6BC0,stop:1 #7986CB)',
    'input_bg':       '#FFFFFF',
    'input_border':   '#E0E0E0',
    'task_hover':     '#F5F5F5',
    'card_bg':        '#FFFFFF',
    'card_border':    '#EBEBEB',
    'cb_border':      '#CCCCCC',
    'tab_bar_bg':     '#FAFAFA',
}

DARK: dict = {
    'bg':             '#1E1E1E',
    'content_bg':     '#252526',
    'text':           '#E0E0E0',
    'text2':          '#9E9E9E',
    'sep':            '#3A3A3A',
    'accent':         '#4A9EDD',
    'accent_hover':   '#3A8ECD',
    'accent_pressed': '#2A7EBD',
    'header':         'qlineargradient(x1:0,y1:0,x2:1,y2:0,stop:0 #2A3A8A,stop:1 #3A4A9A)',
    'input_bg':       '#2D2D2D',
    'input_border':   '#3A3A3A',
    'task_hover':     '#2A2A2A',
    'card_bg':        '#252526',
    'card_border':    '#3A3A3A',
    'cb_border':      '#555555',
    'tab_bar_bg':     '#1E1E1E',
}


def _is_system_dark() -> bool:
    """读 Windows 注册表判断系统深色模式"""
    try:
        import winreg
        key = winreg.OpenKey(
            winreg.HKEY_CURRENT_USER,
            r'Software\Microsoft\Windows\CurrentVersion\Themes\Personalize',
        )
        val, _ = winreg.QueryValueEx(key, 'AppsUseLightTheme')
        return val == 0
    except Exception:
        return False


class ThemeManager(QObject):
    theme_changed = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._applying = False

    @property
    def colors(self) -> dict:
        from core.settings_manager import SettingsManager
        theme = SettingsManager().get('theme', 'auto')
        if theme == 'dark':
            return DARK
        if theme == 'light':
            return LIGHT
        return DARK if _is_system_dark() else LIGHT

    @property
    def is_dark(self) -> bool:
        return self.colors is DARK

    # ── 全局 QSS（作为 QApplication 基础层）────────────────
    def app_stylesheet(self) -> str:
        c = self.colors
        return f'''
            QWidget {{
                font-family: "Microsoft YaHei UI";
                background-color: {c['bg']};
                color: {c['text']};
            }}
            QDialog {{ background-color: {c['bg']}; }}
            QLabel {{ background-color: transparent; color: {c['text']}; }}
            QFrame {{ background-color: transparent; }}
            QPushButton {{
                background-color: {c['input_bg']};
                color: {c['text']};
                border: 1px solid {c['input_border']};
                border-radius: 5px;
                padding: 4px 12px;
            }}
            QPushButton:hover  {{ background-color: {c['task_hover']}; }}
            QPushButton:pressed {{ background-color: {c['sep']}; }}
            QLineEdit {{
                background-color: {c['input_bg']};
                color: {c['text']};
                border: 1px solid {c['input_border']};
                border-radius: 5px;
                padding: 4px 8px;
            }}
            QLineEdit:focus {{ border-color: {c['accent']}; }}
            QTextEdit {{
                background-color: {c['input_bg']};
                color: {c['text']};
                border: 1px solid {c['input_border']};
                border-radius: 5px;
                padding: 4px 8px;
            }}
            QComboBox {{
                background-color: {c['input_bg']};
                color: {c['text']};
                border: 1px solid {c['input_border']};
                border-radius: 5px;
                padding: 4px 8px;
            }}
            QComboBox QAbstractItemView {{
                background-color: {c['content_bg']};
                color: {c['text']};
                selection-background-color: {c['accent']};
            }}
            QSpinBox {{
                background-color: {c['input_bg']};
                color: {c['text']};
                border: 1px solid {c['input_border']};
                border-radius: 4px;
                padding: 2px 4px;
            }}
            QCheckBox {{ color: {c['text']}; background-color: transparent; }}
            QListWidget {{
                background-color: {c['content_bg']};
                color: {c['text']};
                border: 1px solid {c['input_border']};
                border-radius: 6px;
            }}
            QListWidget::item:selected {{ background-color: {c['sep']}; color: {c['accent']}; }}
            QListWidget::item:hover {{ background-color: {c['task_hover']}; }}
            QMenu {{
                background-color: {c['content_bg']};
                color: {c['text']};
                border: 1px solid {c['sep']};
                border-radius: 6px;
                padding: 4px;
            }}
            QMenu::item {{ padding: 6px 18px; border-radius: 4px; font-size: 13px; }}
            QMenu::item:selected {{ background-color: {c['task_hover']}; }}
            QMenu::separator {{ height: 1px; background: {c['sep']}; margin: 3px 8px; }}
            QScrollBar:vertical {{
                background: {c['bg']}; width: 6px; margin: 0;
            }}
            QScrollBar::handle:vertical {{
                background: {c['sep']}; border-radius: 3px; min-height: 20px;
            }}
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0; }}
            QScrollArea {{ border: none; background: transparent; }}
            QGroupBox {{
                color: {c['text2']};
                border: 1px solid {c['sep']};
                border-radius: 6px;
                margin-top: 10px;
                padding-top: 8px;
                font-size: 12px;
            }}
            QGroupBox::title {{
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 4px;
            }}
        '''

    def apply_to_app(self) -> None:
        if self._applying:
            return
        from PyQt6.QtWidgets import QApplication
        app = QApplication.instance()
        if app:
            self._applying = True
            try:
                app.setStyleSheet(self.app_stylesheet())
            finally:
                self._applying = False

    def notify_change(self) -> None:
        """设置里切换主题后调用，重新应用全局样式并发出信号"""
        self.apply_to_app()
        self.theme_changed.emit()
