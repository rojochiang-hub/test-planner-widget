# 设置面板：通用（主题/自启/导出）| 提醒（时间/开关）| 分类（增删改排序）
import shutil
import sys
from pathlib import Path

from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QFormLayout,
    QTabWidget, QWidget, QLabel, QCheckBox, QPushButton,
    QComboBox, QTimeEdit, QListWidget, QListWidgetItem,
    QFrame, QColorDialog, QInputDialog, QMessageBox,
    QFileDialog, QGroupBox,
)
from PyQt6.QtCore import Qt, QTime
from PyQt6.QtGui import QColor

from core.database import Database
from core.settings_manager import SettingsManager
from core.theme_manager import ThemeManager

DB_PATH = Path(__file__).parent.parent / 'data' / 'planner.db'


def _autostart_enabled() -> bool:
    try:
        import winreg
        key = winreg.OpenKey(
            winreg.HKEY_CURRENT_USER,
            r'Software\Microsoft\Windows\CurrentVersion\Run',
            0, winreg.KEY_READ,
        )
        winreg.QueryValueEx(key, 'PlannerWidget')
        return True
    except Exception:
        return False


def _set_autostart(enable: bool) -> None:
    try:
        import winreg
        key = winreg.OpenKey(
            winreg.HKEY_CURRENT_USER,
            r'Software\Microsoft\Windows\CurrentVersion\Run',
            0, winreg.KEY_SET_VALUE,
        )
        if enable:
            exe = sys.executable
            script = str(Path(__file__).parent.parent / 'main.py')
            winreg.SetValueEx(key, 'PlannerWidget', 0, winreg.REG_SZ,
                              f'"{exe}" "{script}"')
        else:
            try:
                winreg.DeleteValue(key, 'PlannerWidget')
            except FileNotFoundError:
                pass
    except Exception as e:
        print(f'[Settings] 自启设置失败: {e}')


class SettingsDialog(QDialog):
    def __init__(self, db: Database, theme_mgr: ThemeManager, parent=None):
        super().__init__(parent)
        self.db = db
        self.settings = SettingsManager()
        self.theme_mgr = theme_mgr
        self.setWindowTitle('设置')
        self.setFixedWidth(360)
        self.setWindowFlags(
            Qt.WindowType.Dialog |
            Qt.WindowType.WindowTitleHint |
            Qt.WindowType.WindowCloseButtonHint,
        )
        self._setup_ui()

    def _setup_ui(self):
        c = self.theme_mgr.colors
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # ── 顶部标题 ──────────────────────────────────────────
        header = QFrame()
        header.setFixedHeight(46)
        header.setStyleSheet(f'background: {c["header"]};')
        h_l = QHBoxLayout(header)
        h_l.setContentsMargins(14, 0, 14, 0)
        lbl = QLabel('⚙️  设置')
        lbl.setStyleSheet('color: white; font-size: 13px; font-weight: bold; background: transparent;')
        h_l.addWidget(lbl)
        root.addWidget(header)

        # ── Tab 区 ────────────────────────────────────────────
        self.tabs = QTabWidget()
        self.tabs.setStyleSheet(f'''
            QTabWidget::pane {{ border: none; background: {c["bg"]}; }}
            QTabBar::tab {{
                padding: 7px 18px; color: {c["text2"]};
                border: none; border-bottom: 2px solid transparent;
                background: transparent; font-size: 13px;
            }}
            QTabBar::tab:selected {{ color: {c["accent"]}; border-bottom: 2px solid {c["accent"]}; font-weight: bold; }}
            QTabBar::tab:hover {{ color: {c["accent"]}; }}
        ''')
        self.tabs.addTab(self._build_general_tab(c), '通用')
        self.tabs.addTab(self._build_reminder_tab(c), '提醒')
        if self.db:
            self.tabs.addTab(self._build_category_tab(c), '分类')
        root.addWidget(self.tabs)

        # ── 底部按钮 ──────────────────────────────────────────
        btn_frame = QFrame()
        btn_frame.setStyleSheet(
            f'QFrame {{ border-top: 1px solid {c["sep"]}; background: {c["bg"]}; }}'
        )
        btn_l = QHBoxLayout(btn_frame)
        btn_l.setContentsMargins(14, 8, 14, 10)
        save_btn = QPushButton('保存并关闭')
        save_btn.setFixedHeight(32)
        save_btn.setStyleSheet(f'''
            QPushButton {{
                background: {c["accent"]}; color: white;
                border: none; border-radius: 5px; padding: 0 20px; font-size: 13px;
            }}
            QPushButton:hover {{ background: {c["accent_hover"]}; }}
        ''')
        save_btn.clicked.connect(self._save_and_close)
        btn_l.addStretch()
        btn_l.addWidget(save_btn)
        root.addWidget(btn_frame)
        self.setFixedHeight(460)

    # ── 通用 Tab ─────────────────────────────────────────────

    def _build_general_tab(self, c: dict) -> QWidget:
        tab = QWidget()
        tab.setStyleSheet(f'background: {c["bg"]};')
        layout = QVBoxLayout(tab)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(14)

        # 主题选择
        theme_group = QGroupBox('外观主题')
        tg_l = QFormLayout(theme_group)
        tg_l.setLabelAlignment(Qt.AlignmentFlag.AlignRight)
        self.theme_combo = QComboBox()
        self.theme_combo.addItem('跟随系统', 'auto')
        self.theme_combo.addItem('浅色', 'light')
        self.theme_combo.addItem('深色', 'dark')
        current_theme = self.settings.get('theme', 'auto')
        for i in range(self.theme_combo.count()):
            if self.theme_combo.itemData(i) == current_theme:
                self.theme_combo.setCurrentIndex(i)
                break
        tg_l.addRow('主题：', self.theme_combo)
        layout.addWidget(theme_group)

        # 行为设置
        behavior_group = QGroupBox('行为')
        bg_l = QVBoxLayout(behavior_group)
        bg_l.setSpacing(8)

        self.autostart_cb = QCheckBox('开机自动启动')
        self.autostart_cb.setChecked(_autostart_enabled())
        bg_l.addWidget(self.autostart_cb)

        self.autohide_cb = QCheckBox('点击面板外部自动收起')
        self.autohide_cb.setChecked(bool(self.settings.get('auto_hide_on_blur', False)))
        bg_l.addWidget(self.autohide_cb)
        layout.addWidget(behavior_group)

        # 数据备份
        backup_group = QGroupBox('数据')
        bk_l = QVBoxLayout(backup_group)
        export_btn = QPushButton('导出数据库…')
        export_btn.setFixedHeight(30)
        export_btn.clicked.connect(self._export_db)
        bk_l.addWidget(export_btn)
        layout.addWidget(backup_group)

        layout.addStretch()
        return tab

    # ── 提醒 Tab ─────────────────────────────────────────────

    def _build_reminder_tab(self, c: dict) -> QWidget:
        tab = QWidget()
        tab.setStyleSheet(f'background: {c["bg"]};')
        layout = QVBoxLayout(tab)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(14)

        # 每日提醒
        daily_group = QGroupBox('每日提醒')
        dg_l = QVBoxLayout(daily_group)
        dg_l.setSpacing(8)

        self.daily_cb = QCheckBox('启用每日提醒')
        self.daily_cb.setChecked(bool(self.settings.get('reminder_daily_enabled', True)))
        dg_l.addWidget(self.daily_cb)

        time_row = QHBoxLayout()
        time_row.addWidget(QLabel('提醒时间：'))
        self.daily_time = QTimeEdit()
        self.daily_time.setDisplayFormat('HH:mm')
        t_str = self.settings.get('reminder_daily_time', '21:00')
        h, m = map(int, t_str.split(':'))
        self.daily_time.setTime(QTime(h, m))
        self.daily_time.setFixedWidth(80)
        time_row.addWidget(self.daily_time)
        time_row.addStretch()
        dg_l.addLayout(time_row)

        hint = QLabel('明天无任务时提醒「现在去安排？」')
        hint.setStyleSheet(f'color: {c["text2"]}; font-size: 11px; background: transparent;')
        dg_l.addWidget(hint)
        layout.addWidget(daily_group)

        # 每周提醒
        weekly_group = QGroupBox('每周提醒（周日）')
        wg_l = QVBoxLayout(weekly_group)
        wg_l.setSpacing(8)

        self.weekly_cb = QCheckBox('启用每周提醒')
        self.weekly_cb.setChecked(bool(self.settings.get('reminder_weekly_enabled', True)))
        wg_l.addWidget(self.weekly_cb)

        wtime_row = QHBoxLayout()
        wtime_row.addWidget(QLabel('提醒时间：'))
        self.weekly_time = QTimeEdit()
        self.weekly_time.setDisplayFormat('HH:mm')
        wt_str = self.settings.get('reminder_weekly_time', '20:00')
        wh, wm = map(int, wt_str.split(':'))
        self.weekly_time.setTime(QTime(wh, wm))
        self.weekly_time.setFixedWidth(80)
        wtime_row.addWidget(self.weekly_time)
        wtime_row.addStretch()
        wg_l.addLayout(wtime_row)

        whint = QLabel('下周无目标时提醒「快去规划一下」')
        whint.setStyleSheet(f'color: {c["text2"]}; font-size: 11px; background: transparent;')
        wg_l.addWidget(whint)
        layout.addWidget(weekly_group)

        layout.addStretch()
        return tab

    # ── 分类 Tab ─────────────────────────────────────────────

    def _build_category_tab(self, c: dict) -> QWidget:
        tab = QWidget()
        tab.setStyleSheet(f'background: {c["bg"]};')
        layout = QVBoxLayout(tab)
        layout.setContentsMargins(12, 10, 12, 10)
        layout.setSpacing(8)

        hint = QLabel('拖拽调整排序。内置分类可改颜色，不可删除。')
        hint.setStyleSheet(f'color: {c["text2"]}; font-size: 11px; background: transparent;')
        hint.setWordWrap(True)
        layout.addWidget(hint)

        self.cat_list = QListWidget()
        self.cat_list.setDragDropMode(QListWidget.DragDropMode.InternalMove)
        self.cat_list.setDefaultDropAction(Qt.DropAction.MoveAction)
        self.cat_list.setStyleSheet(f'''
            QListWidget {{
                border: 1px solid {c["input_border"]};
                border-radius: 6px;
                background: {c["content_bg"]};
                font-size: 13px;
            }}
            QListWidget::item {{ padding: 6px 8px; border-radius: 4px; }}
            QListWidget::item:selected {{ background: {c["sep"]}; }}
        ''')
        self._reload_cat_list(c)
        layout.addWidget(self.cat_list)

        btn_row = QHBoxLayout()
        btn_row.setSpacing(6)

        add_btn = QPushButton('＋ 新增')
        add_btn.setFixedHeight(28)
        add_btn.clicked.connect(self._add_category)

        edit_btn = QPushButton('✏ 编辑')
        edit_btn.setFixedHeight(28)
        edit_btn.clicked.connect(self._edit_category)

        del_btn = QPushButton('🗑 删除')
        del_btn.setFixedHeight(28)
        del_btn.clicked.connect(self._delete_category)

        for b in (add_btn, edit_btn, del_btn):
            btn_row.addWidget(b)
        btn_row.addStretch()
        layout.addLayout(btn_row)
        return tab

    def _reload_cat_list(self, c: dict | None = None):
        if c is None:
            c = self.theme_mgr.colors
        self.cat_list.clear()
        for cat in self.db.get_categories():
            item = QListWidgetItem(f'{cat["icon"]}  {cat["name"]}')
            item.setData(Qt.ItemDataRole.UserRole, cat)
            item.setForeground(QColor(cat['color']))
            self.cat_list.addItem(item)

    def _add_category(self):
        name, ok = QInputDialog.getText(self, '新增分类', '分类名称：')
        if not ok or not name.strip():
            return
        color = QColorDialog.getColor(QColor('#5C6BC0'), self, '选择颜色')
        if color.isValid():
            self.db.add_category(name.strip(), color.name())
            self._reload_cat_list()

    def _edit_category(self):
        item = self.cat_list.currentItem()
        if not item:
            return
        cat = item.data(Qt.ItemDataRole.UserRole)
        new_name, ok = QInputDialog.getText(
            self, '编辑分类', '分类名称：', text=cat['name']
        )
        if ok and new_name.strip():
            color = QColorDialog.getColor(QColor(cat['color']), self, '选择颜色')
            new_color = color.name() if color.isValid() else cat['color']
            self.db.update_category(cat['id'], name=new_name.strip(), color=new_color)
            self._reload_cat_list()

    def _delete_category(self):
        item = self.cat_list.currentItem()
        if not item:
            return
        cat = item.data(Qt.ItemDataRole.UserRole)
        if cat.get('is_system'):
            QMessageBox.warning(self, '无法删除', '内置分类不可删除。')
            return
        r = QMessageBox.question(
            self, '确认删除',
            f'确定要删除分类「{cat["name"]}」吗？',
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if r == QMessageBox.StandardButton.Yes:
            self.db.delete_category(cat['id'])
            self._reload_cat_list()

    # ── 保存 / 导出 ──────────────────────────────────────────

    def _save_and_close(self):
        new_theme = self.theme_combo.currentData()
        old_theme = self.settings.get('theme', 'auto')
        self.settings.set('theme', new_theme)

        self.settings.set('auto_hide_on_blur', self.autohide_cb.isChecked())
        _set_autostart(self.autostart_cb.isChecked())

        self.settings.set('reminder_daily_enabled', self.daily_cb.isChecked())
        self.settings.set('reminder_daily_time', self.daily_time.time().toString('HH:mm'))
        self.settings.set('reminder_weekly_enabled', self.weekly_cb.isChecked())
        self.settings.set('reminder_weekly_time', self.weekly_time.time().toString('HH:mm'))

        if self.db and self.cat_list:
            id_order = [
                self.cat_list.item(i).data(Qt.ItemDataRole.UserRole)['id']
                for i in range(self.cat_list.count())
            ]
            self.db.reorder_categories(id_order)

        if new_theme != old_theme:
            self.theme_mgr.notify_change()

        self.accept()

    def _export_db(self):
        dest, _ = QFileDialog.getSaveFileName(
            self, '导出数据库', 'planner_backup.db', 'SQLite 数据库 (*.db)'
        )
        if dest:
            try:
                shutil.copy2(str(DB_PATH), dest)
                QMessageBox.information(self, '导出成功', f'已保存到：\n{dest}')
            except Exception as e:
                QMessageBox.warning(self, '导出失败', str(e))
