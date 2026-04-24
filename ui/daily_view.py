# 每日计划视图：按分类分组展示任务列表 + 快速添加任务输入框
from datetime import date

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QScrollArea,
    QLabel, QLineEdit, QComboBox, QFrame,
)
from PyQt6.QtCore import Qt

from core.database import Database
from core.theme_manager import ThemeManager
from core.timer_manager import TimerManager
from .task_item import TaskItem


class DailyView(QWidget):
    def __init__(self, db: Database, theme_mgr: ThemeManager):
        super().__init__()
        self.db = db
        self.theme_mgr = theme_mgr
        self.today = date.today().isoformat()
        self.categories: list[dict] = []
        self.timer_manager = TimerManager(db)
        self._setup_ui()
        self.refresh()

    # ── 构建 UI ───────────────────────────────────────────────

    def _setup_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)

        self.list_container = QWidget()
        self.list_layout = QVBoxLayout(self.list_container)
        self.list_layout.setContentsMargins(8, 6, 8, 6)
        self.list_layout.setSpacing(2)
        self.list_layout.addStretch()

        self.scroll.setWidget(self.list_container)
        root.addWidget(self.scroll)

        # 快速添加区域
        self.add_frame = QFrame()
        add_layout = QVBoxLayout(self.add_frame)
        add_layout.setContentsMargins(8, 6, 8, 8)
        add_layout.setSpacing(4)

        row = QHBoxLayout()
        row.setSpacing(6)

        self.cat_combo = QComboBox()
        self.cat_combo.setFixedWidth(84)
        self.cat_combo.setFixedHeight(30)

        self.task_input = QLineEdit()
        self.task_input.setFixedHeight(30)
        self.task_input.setPlaceholderText('添加任务，按 Enter 确认…')
        self.task_input.returnPressed.connect(self._quick_add)

        row.addWidget(self.cat_combo)
        row.addWidget(self.task_input)
        add_layout.addLayout(row)
        root.addWidget(self.add_frame)

        self._reload_categories()
        self._apply_theme()

    def _apply_theme(self):
        c = self.theme_mgr.colors
        self.setStyleSheet(f'background: {c["bg"]};')
        self.scroll.setStyleSheet(
            f'QScrollArea {{ border: none; background: {c["bg"]}; }}'
        )
        self.list_container.setStyleSheet(f'background: {c["bg"]};')
        self.add_frame.setStyleSheet(
            f'QFrame {{ border-top: 1px solid {c["sep"]}; background: {c["bg"]}; }}'
        )
        self.cat_combo.setStyleSheet(f'''
            QComboBox {{
                border: 1px solid {c["input_border"]}; border-radius: 5px;
                padding: 2px 6px; font-size: 12px; background: {c["input_bg"]};
                color: {c["text"]};
            }}
            QComboBox::drop-down {{ border: none; width: 14px; }}
            QComboBox QAbstractItemView {{
                background: {c["content_bg"]}; color: {c["text"]};
                selection-background-color: {c["accent"]};
            }}
        ''')
        self.task_input.setStyleSheet(f'''
            QLineEdit {{
                border: 1px solid {c["input_border"]}; border-radius: 5px;
                padding: 4px 8px; font-size: 13px;
                background: {c["input_bg"]}; color: {c["text"]};
            }}
            QLineEdit:focus {{ border-color: {c["accent"]}; }}
        ''')

    # ── 分类加载 ──────────────────────────────────────────────

    def _reload_categories(self):
        self.categories = self.db.get_categories()
        self.cat_combo.clear()
        for cat in self.categories:
            self.cat_combo.addItem(f"{cat['icon']} {cat['name']}", cat['id'])

    # ── 刷新列表 ──────────────────────────────────────────────

    def refresh(self):
        c = self.theme_mgr.colors
        while self.list_layout.count() > 1:
            item = self.list_layout.takeAt(0)
            w = item.widget()
            if w:
                w.deleteLater()

        tasks = self.db.get_tasks_by_date(self.today)
        cat_map = {c_['id']: c_ for c_ in self.categories}

        grouped: dict[int, list] = {}
        for t in tasks:
            grouped.setdefault(t['category_id'], []).append(t)

        sorted_cats = sorted(
            (ct for ct in self.categories if ct['id'] in grouped),
            key=lambda ct: ct['sort_order'],
        )

        insert_pos = 0
        for cat in sorted_cats:
            header = _CategoryHeader(cat, c)
            self.list_layout.insertWidget(insert_pos, header)
            insert_pos += 1
            for t in grouped[cat['id']]:
                item_w = TaskItem(
                    t, cat, self.db,
                    on_change=self.refresh,
                    timer_manager=self.timer_manager,
                    theme_mgr=self.theme_mgr,
                )
                self.list_layout.insertWidget(insert_pos, item_w)
                insert_pos += 1

        if not tasks:
            empty = QLabel('今日暂无任务，快来添加吧 🎉')
            empty.setAlignment(Qt.AlignmentFlag.AlignCenter)
            empty.setStyleSheet(
                f'color: {c["text2"]}; padding: 24px; font-size: 12px; background: transparent;'
            )
            self.list_layout.insertWidget(0, empty)

    # ── 快速添加 ─────────────────────────────────────────────

    def _quick_add(self):
        title = self.task_input.text().strip()
        if not title:
            return
        cat_id = self.cat_combo.currentData()
        self.db.add_task(title, cat_id, self.today)
        self.task_input.clear()
        self.refresh()


# ── 分类分组标题 ──────────────────────────────────────────────

class _CategoryHeader(QWidget):
    def __init__(self, category: dict, c: dict):
        super().__init__()
        self.setFixedHeight(26)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(2, 4, 4, 0)
        layout.setSpacing(6)

        dot = QFrame()
        dot.setFixedSize(4, 14)
        dot.setStyleSheet(
            f'background: {category["color"]}; border-radius: 2px;'
        )
        layout.addWidget(dot)

        lbl = QLabel(f'{category["icon"]}  {category["name"]}')
        lbl.setStyleSheet(
            f'font-size: 11px; font-weight: bold; color: {c["text2"]}; background: transparent;'
        )
        layout.addWidget(lbl)
        layout.addStretch()
