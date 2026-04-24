# 关联目标选择弹窗
from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel,
    QListWidget, QListWidgetItem, QPushButton,
)
from PyQt6.QtCore import Qt

from core.database import Database
from core.theme_manager import ThemeManager


class LinkGoalDialog(QDialog):
    def __init__(self, db: Database, current_goal_id=None,
                 theme_mgr: ThemeManager = None, parent=None):
        super().__init__(parent)
        self.db = db
        self.theme_mgr = theme_mgr
        self.selected_goal_id = current_goal_id
        self.setWindowTitle('关联目标')
        self.setFixedWidth(300)
        self.setWindowFlags(
            Qt.WindowType.Dialog |
            Qt.WindowType.WindowTitleHint |
            Qt.WindowType.WindowCloseButtonHint,
        )
        self._setup_ui()

    def _setup_ui(self):
        c = self.theme_mgr.colors
        root = QVBoxLayout(self)
        root.setSpacing(10)
        root.setContentsMargins(14, 14, 14, 14)

        lbl = QLabel('选择关联目标（可不关联）')
        lbl.setStyleSheet(f'font-size: 13px; color: {c["text2"]};')
        root.addWidget(lbl)

        self.list_widget = QListWidget()
        self.list_widget.setStyleSheet(f'''
            QListWidget {{
                border: 1px solid {c["input_border"]};
                border-radius: 6px;
                background: {c["content_bg"]};
                font-size: 13px;
                color: {c["text"]};
            }}
            QListWidget::item {{ padding: 7px 10px; border-radius: 4px; }}
            QListWidget::item:selected {{ background: {c["sep"]}; color: {c["accent"]}; }}
            QListWidget::item:hover {{ background: {c["task_hover"]}; }}
        ''')

        none_item = QListWidgetItem('— 不关联目标 —')
        none_item.setData(Qt.ItemDataRole.UserRole, None)
        none_item.setForeground(Qt.GlobalColor.gray)
        self.list_widget.addItem(none_item)

        level_map = {'week': '周', 'month': '月', 'year': '年'}
        for g in self.db.get_goals():
            lv = level_map.get(g.get('level', ''), g.get('level', ''))
            item = QListWidgetItem(f'🎯  [{lv}] {g["title"]}')
            item.setData(Qt.ItemDataRole.UserRole, g['id'])
            self.list_widget.addItem(item)
            if g['id'] == self.selected_goal_id:
                self.list_widget.setCurrentItem(item)

        if self.selected_goal_id is None:
            self.list_widget.setCurrentRow(0)

        self.list_widget.itemDoubleClicked.connect(self._accept)
        root.addWidget(self.list_widget)

        btn_row = QHBoxLayout()
        cancel_btn = QPushButton('取消')
        cancel_btn.setFixedHeight(30)
        cancel_btn.clicked.connect(self.reject)

        ok_btn = QPushButton('确定')
        ok_btn.setFixedHeight(30)
        ok_btn.setDefault(True)
        ok_btn.setStyleSheet(f'''
            QPushButton {{
                background: {c["accent"]}; color: white;
                border: none; border-radius: 5px; padding: 0 18px;
            }}
            QPushButton:hover {{ background: {c["accent_hover"]}; }}
        ''')
        ok_btn.clicked.connect(self._accept)

        btn_row.addStretch()
        btn_row.addWidget(cancel_btn)
        btn_row.addWidget(ok_btn)
        root.addLayout(btn_row)

    def _accept(self):
        cur = self.list_widget.currentItem()
        if cur:
            self.selected_goal_id = cur.data(Qt.ItemDataRole.UserRole)
        self.accept()
