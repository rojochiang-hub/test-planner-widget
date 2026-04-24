# 单条任务组件：色条 + 勾选框 + 标题，支持右键菜单（编辑/目标/计时/删除）
from PyQt6.QtWidgets import (
    QWidget, QHBoxLayout, QLabel, QCheckBox, QFrame,
    QMenu, QSizePolicy,
)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont

from core.database import Database
from core.theme_manager import ThemeManager


class TaskItem(QWidget):
    def __init__(self, task: dict, category: dict, db: Database,
                 on_change=None, timer_manager=None, theme_mgr: ThemeManager = None):
        super().__init__()
        self.task = task
        self.category = category
        self.db = db
        self.on_change = on_change
        self.timer_manager = timer_manager
        self.theme_mgr = theme_mgr
        self._setup_ui()

    def _setup_ui(self):
        c = self.theme_mgr.colors
        self.setFixedHeight(36)
        self.setObjectName('TaskItem')
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.customContextMenuRequested.connect(self._show_context_menu)
        self.setStyleSheet(f'''
            #TaskItem {{ background: transparent; border-radius: 4px; }}
            #TaskItem:hover {{ background: {c['task_hover']}; }}
        ''')

        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 2, 8, 2)
        layout.setSpacing(6)

        # 左侧 4px 分类色条
        bar = QFrame()
        bar.setFixedSize(4, 24)
        bar.setStyleSheet(
            f'background: {self.category["color"]}; border-radius: 2px;'
        )
        layout.addWidget(bar)

        # 圆形勾选框
        self.checkbox = QCheckBox()
        self.checkbox.setChecked(bool(self.task['is_done']))
        self.checkbox.setStyleSheet(f'''
            QCheckBox {{ spacing: 0; background: transparent; }}
            QCheckBox::indicator {{
                width: 16px; height: 16px;
                border: 2px solid {c['cb_border']};
                border-radius: 8px;
                background: {c['input_bg']};
            }}
            QCheckBox::indicator:checked {{
                background: {c['accent']};
                border-color: {c['accent']};
            }}
            QCheckBox::indicator:hover {{ border-color: {c['accent']}; }}
        ''')
        self.checkbox.stateChanged.connect(self._on_toggle)
        layout.addWidget(self.checkbox)

        # 任务标题
        self.title_label = QLabel(self.task['title'])
        self.title_label.setSizePolicy(
            QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred
        )
        self._apply_done_style()
        layout.addWidget(self.title_label)

        # 预估时长
        mins = self.task.get('estimated_min', 0)
        if mins:
            t = QLabel(f'{mins}m')
            t.setStyleSheet(f'color: {c["text2"]}; font-size: 11px; background: transparent;')
            layout.addWidget(t)

        # 🎯 目标关联标记
        if self.task.get('goal_id'):
            goal_badge = QLabel('🎯')
            goal_badge.setStyleSheet('font-size: 12px; background: transparent;')
            goal = self.db.get_goal(self.task['goal_id'])
            if goal:
                goal_badge.setToolTip(f'目标：{goal["title"]}')
            layout.addWidget(goal_badge)

        # 顺延标记
        if self.task.get('is_postponed'):
            badge = QLabel('↩')
            badge.setStyleSheet(f'color: #FF7043; font-size: 13px; background: transparent;')
            badge.setToolTip(f'已顺延 {self.task["postpone_count"]} 次')
            layout.addWidget(badge)

        # 计时显示
        if self.timer_manager and self.timer_manager.is_running(self.task['id']):
            self.timer_label = QLabel()
            self.timer_label.setStyleSheet(
                f'color: {c["accent"]}; font-size: 11px; font-weight: bold; background: transparent;'
            )
            self._update_timer_display(self.timer_manager.elapsed(self.task['id']))
            layout.addWidget(self.timer_label)
            self.timer_manager.tick.connect(self._on_timer_tick)
        else:
            self.timer_label = None

    # ── 样式 ─────────────────────────────────────────────────

    def _apply_done_style(self):
        c = self.theme_mgr.colors
        if self.task['is_done']:
            self.title_label.setStyleSheet(
                f'color: {c["text2"]}; text-decoration: line-through; font-size: 13px; background: transparent;'
            )
        else:
            self.title_label.setStyleSheet(
                f'color: {c["text"]}; font-size: 13px; background: transparent;'
            )

    # ── 计时 ─────────────────────────────────────────────────

    def _update_timer_display(self, elapsed: int) -> None:
        h, rem = divmod(elapsed, 3600)
        m, s = divmod(rem, 60)
        if self.timer_label:
            self.timer_label.setText(f'{h:02d}:{m:02d}:{s:02d}')

    def _on_timer_tick(self, task_id: int, elapsed: int) -> None:
        if task_id == self.task['id'] and self.timer_label:
            self._update_timer_display(elapsed)

    # ── 事件 ─────────────────────────────────────────────────

    def _on_toggle(self, state: int):
        done = bool(state)
        self.db.mark_task_done(self.task['id'], done)
        self.task['is_done'] = int(done)
        self._apply_done_style()
        if self.on_change:
            self.on_change()

    def _show_context_menu(self, pos):
        from .add_task_dialog import AddTaskDialog
        from .link_goal_dialog import LinkGoalDialog
        c = self.theme_mgr.colors

        menu = QMenu(self)
        edit_act   = menu.addAction('✏️  编辑')
        goal_act   = menu.addAction('🎯  关联目标')
        toggle_text = '☑  标记未完成' if self.task['is_done'] else '✅  标记完成'
        toggle_act = menu.addAction(toggle_text)

        timer_act = None
        if self.timer_manager:
            menu.addSeparator()
            if self.timer_manager.is_running(self.task['id']):
                timer_act = menu.addAction('⏹  停止计时')
            else:
                timer_act = menu.addAction('▶  开始计时')

        menu.addSeparator()
        del_act = menu.addAction('🗑  删除')

        action = menu.exec(self.mapToGlobal(pos))

        if action == edit_act:
            fresh = self.db.get_task(self.task['id'])
            if fresh:
                dlg = AddTaskDialog(self.db, task=fresh, parent=self)
                if dlg.exec() and self.on_change:
                    self.on_change()

        elif action == goal_act:
            dlg = LinkGoalDialog(
                self.db,
                current_goal_id=self.task.get('goal_id'),
                theme_mgr=self.theme_mgr,
                parent=self,
            )
            if dlg.exec():
                self.db.update_task(self.task['id'], goal_id=dlg.selected_goal_id)
                if self.on_change:
                    self.on_change()

        elif action == toggle_act:
            new_done = not bool(self.task['is_done'])
            self.db.mark_task_done(self.task['id'], new_done)
            if self.on_change:
                self.on_change()

        elif timer_act and action == timer_act:
            if self.timer_manager.is_running(self.task['id']):
                self.timer_manager.stop()
            else:
                self.timer_manager.start(self.task['id'])
            if self.on_change:
                self.on_change()

        elif action == del_act:
            if self.timer_manager and self.timer_manager.is_running(self.task['id']):
                self.timer_manager.stop()
            self.db.delete_task(self.task['id'])
            if self.on_change:
                self.on_change()
