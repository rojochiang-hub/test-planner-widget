# 今日总结弹窗：完成率 / 分类进度 / 目标进度 / 计时 / 任务列表
from datetime import date

from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel,
    QScrollArea, QWidget, QFrame, QPushButton, QSizePolicy,
)
from PyQt6.QtCore import Qt

from core.database import Database
from core.theme_manager import ThemeManager


def _fmt_seconds(s: int) -> str:
    if s <= 0:
        return '暂无记录'
    if s < 60:
        return f'{s} 秒'
    if s < 3600:
        m, sec = divmod(s, 60)
        return f'{m} 分 {sec} 秒' if sec else f'{m} 分钟'
    h, rem = divmod(s, 3600)
    m = rem // 60
    return f'{h} 小时 {m} 分' if m else f'{h} 小时'


class SummaryDialog(QDialog):
    def __init__(self, db: Database, theme_mgr: ThemeManager, parent=None):
        super().__init__(parent)
        self.db = db
        self.theme_mgr = theme_mgr
        self.today = date.today().isoformat()
        self.setWindowTitle('今日总结')
        self.setFixedWidth(320)
        self.setWindowFlags(
            Qt.WindowType.Dialog |
            Qt.WindowType.WindowTitleHint |
            Qt.WindowType.WindowCloseButtonHint,
        )
        self._setup_ui()

    def _setup_ui(self):
        c = self.theme_mgr.colors
        tasks = self.db.get_tasks_by_date(self.today)
        cat_stats = self.db.get_category_stats(self.today)
        total_seconds = self.db.get_today_total_seconds(self.today)
        cat_map = {ct['id']: ct for ct in self.db.get_categories()}

        done_tasks  = [t for t in tasks if t['is_done']]
        undone_tasks = [t for t in tasks if not t['is_done']]
        total = len(tasks)
        done_count = len(done_tasks)

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # ── 顶部色条 ─────────────────────────────────────────
        header = QFrame()
        header.setFixedHeight(52)
        header.setStyleSheet(f'background: {c["header"]};')
        h_layout = QHBoxLayout(header)
        h_layout.setContentsMargins(16, 0, 16, 0)
        weekdays = ['周一','周二','周三','周四','周五','周六','周日']
        d = date.today()
        title_lbl = QLabel(
            f'📊  今日总结  ·  {d.year}年{d.month}月{d.day}日 {weekdays[d.weekday()]}'
        )
        title_lbl.setStyleSheet('color: white; font-size: 13px; font-weight: bold; background: transparent;')
        h_layout.addWidget(title_lbl)
        root.addWidget(header)

        # ── 可滚动内容区 ──────────────────────────────────────
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)

        content = QWidget()
        content.setStyleSheet(f'background: {c["bg"]};')
        layout = QVBoxLayout(content)
        layout.setContentsMargins(16, 12, 16, 16)
        layout.setSpacing(12)

        # ── 总览 ──────────────────────────────────────────────
        overview = _Card(c)
        ov_l = QVBoxLayout(overview)
        ov_l.setContentsMargins(12, 10, 12, 10)
        ov_l.setSpacing(6)
        pct = int(done_count / total * 100) if total else 0
        r1 = QLabel(f'✅  {done_count} / {total} 任务完成  ({pct}%)')
        r1.setStyleSheet(f'font-size: 14px; font-weight: bold; color: {c["text"]}; background: transparent;')
        ov_l.addWidget(r1)
        r2 = QLabel(f'⏱  {_fmt_seconds(total_seconds)} 专注时间')
        r2.setStyleSheet(f'font-size: 13px; color: {c["text2"]}; background: transparent;')
        ov_l.addWidget(r2)
        layout.addWidget(overview)

        # ── 分类进度 ──────────────────────────────────────────
        if cat_stats:
            layout.addWidget(_SectionLabel('分类进度', c))
            cat_card = _Card(c)
            cat_l = QVBoxLayout(cat_card)
            cat_l.setContentsMargins(12, 8, 12, 8)
            cat_l.setSpacing(8)
            for stat in cat_stats:
                cat_l.addWidget(_CategoryRow(stat, c))
            layout.addWidget(cat_card)

        # ── 目标完成进度 ──────────────────────────────────────
        goals_progress = self._build_goal_progress(tasks)
        if goals_progress:
            layout.addWidget(_SectionLabel('目标进度', c))
            gp_card = _Card(c)
            gp_l = QVBoxLayout(gp_card)
            gp_l.setContentsMargins(12, 8, 12, 8)
            gp_l.setSpacing(8)
            for gp in goals_progress:
                gp_l.addWidget(_GoalProgressRow(gp, c))
            layout.addWidget(gp_card)

        # ── 已完成任务 ────────────────────────────────────────
        if done_tasks:
            layout.addWidget(_SectionLabel(f'已完成  ({done_count})', c))
            done_card = _Card(c)
            done_l = QVBoxLayout(done_card)
            done_l.setContentsMargins(12, 8, 12, 8)
            done_l.setSpacing(4)
            for t in done_tasks:
                cat = cat_map.get(t['category_id'], {})
                done_l.addWidget(_TaskRow(t, cat, done=True, c=c))
            layout.addWidget(done_card)

        # ── 未完成任务 ────────────────────────────────────────
        if undone_tasks:
            layout.addWidget(_SectionLabel(f'未完成  ({len(undone_tasks)})', c))
            undone_card = _Card(c)
            undone_l = QVBoxLayout(undone_card)
            undone_l.setContentsMargins(12, 8, 12, 8)
            undone_l.setSpacing(4)
            for t in undone_tasks:
                cat = cat_map.get(t['category_id'], {})
                undone_l.addWidget(_TaskRow(t, cat, done=False, c=c))
            layout.addWidget(undone_card)

        if not tasks:
            empty = QLabel('今日暂无任务记录')
            empty.setAlignment(Qt.AlignmentFlag.AlignCenter)
            empty.setStyleSheet(f'color: {c["text2"]}; font-size: 13px; padding: 24px;')
            layout.addWidget(empty)

        layout.addStretch()
        scroll.setWidget(content)
        root.addWidget(scroll)

        # ── 底部按钮 ──────────────────────────────────────────
        btn_frame = QFrame()
        btn_frame.setStyleSheet(
            f'QFrame {{ border-top: 1px solid {c["sep"]}; background: {c["bg"]}; }}'
        )
        btn_l = QHBoxLayout(btn_frame)
        btn_l.setContentsMargins(16, 8, 16, 10)
        close_btn = QPushButton('关闭')
        close_btn.setFixedHeight(32)
        close_btn.setStyleSheet(f'''
            QPushButton {{
                background: {c["accent"]}; color: white;
                border: none; border-radius: 5px; padding: 0 24px;
                font-size: 13px;
            }}
            QPushButton:hover {{ background: {c["accent_hover"]}; }}
        ''')
        close_btn.clicked.connect(self.accept)
        btn_l.addStretch()
        btn_l.addWidget(close_btn)
        root.addWidget(btn_frame)
        self.setFixedHeight(480)

    def _build_goal_progress(self, tasks: list) -> list:
        """从今日任务中提取关联目标，查询完成进度，去重后返回"""
        goal_ids = {t['goal_id'] for t in tasks if t.get('goal_id')}
        result = []
        for gid in goal_ids:
            goal = self.db.get_goal(gid)
            if goal:
                prog = self.db.get_goal_progress(gid)
                result.append({**goal, **prog})
        return result


# ── 辅助组件 ─────────────────────────────────────────────────

class _Card(QFrame):
    def __init__(self, c: dict):
        super().__init__()
        self.setStyleSheet(f'''
            QFrame {{
                background: {c["card_bg"]};
                border: 1px solid {c["card_border"]};
                border-radius: 8px;
            }}
        ''')


class _SectionLabel(QLabel):
    def __init__(self, text: str, c: dict):
        super().__init__(text)
        self.setStyleSheet(
            f'font-size: 12px; font-weight: bold; color: {c["text2"]}; '
            f'padding: 0 2px; background: transparent;'
        )


class _CategoryRow(QWidget):
    def __init__(self, stat: dict, c: dict):
        super().__init__()
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8)

        dot = QFrame()
        dot.setFixedSize(8, 8)
        dot.setStyleSheet(f'background: {stat["color"]}; border-radius: 4px;')
        layout.addWidget(dot)

        name_lbl = QLabel(f'{stat["icon"]} {stat["name"]}')
        name_lbl.setFixedWidth(72)
        name_lbl.setStyleSheet(f'font-size: 12px; color: {c["text2"]}; background: transparent;')
        layout.addWidget(name_lbl)

        bar_bg = QFrame()
        bar_bg.setFixedHeight(6)
        bar_bg.setStyleSheet(f'background: {c["sep"]}; border-radius: 3px;')
        bar_bg.setMinimumWidth(80)
        layout.addWidget(bar_bg, 1)

        total = max(stat['total'], 1)
        done = stat['done'] or 0
        bar_fill = QFrame(bar_bg)
        bar_fill.setFixedHeight(6)
        bar_fill.setStyleSheet(f'background: {stat["color"]}; border-radius: 3px;')
        bar_bg._fill = bar_fill
        bar_bg._pct = done / total
        bar_bg.resizeEvent = lambda e, b=bar_bg: _resize_fill(b, e)

        count_lbl = QLabel(f'{done}/{stat["total"]}')
        count_lbl.setFixedWidth(36)
        count_lbl.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        count_lbl.setStyleSheet(f'font-size: 12px; color: {c["text2"]}; background: transparent;')
        layout.addWidget(count_lbl)


class _GoalProgressRow(QWidget):
    def __init__(self, goal: dict, c: dict):
        super().__init__()
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8)

        lv_map = {'week': '周', 'month': '月', 'year': '年'}
        lv = lv_map.get(goal.get('level', ''), '')
        badge = QLabel(f'[{lv}]' if lv else '🎯')
        badge.setFixedWidth(28)
        badge.setStyleSheet(f'font-size: 11px; color: {c["accent"]}; background: transparent;')
        layout.addWidget(badge)

        title_lbl = QLabel(goal['title'])
        title_lbl.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        title_lbl.setStyleSheet(f'font-size: 12px; color: {c["text"]}; background: transparent;')
        layout.addWidget(title_lbl)

        total = goal.get('task_total', 0)
        done = goal.get('task_done', 0)
        pct = int(done / total * 100) if total else 0
        prog_lbl = QLabel(f'{done}/{total} ({pct}%)')
        prog_lbl.setStyleSheet(f'font-size: 11px; color: {c["text2"]}; background: transparent;')
        layout.addWidget(prog_lbl)


def _resize_fill(bar_bg: QFrame, event):
    w = int(bar_bg.width() * bar_bg._pct)
    bar_bg._fill.setFixedWidth(max(w, 0))
    bar_bg._fill.setFixedHeight(6)


class _TaskRow(QWidget):
    def __init__(self, task: dict, category: dict, done: bool, c: dict):
        super().__init__()
        self.setFixedHeight(28)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 2, 0, 2)
        layout.setSpacing(8)

        icon = QLabel('✓' if done else '·')
        icon.setFixedWidth(14)
        color = c['accent'] if done else c['text2']
        icon.setStyleSheet(f'color: {color}; font-size: 13px; font-weight: bold; background: transparent;')
        layout.addWidget(icon)

        title = QLabel(task['title'])
        title.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        style = f'font-size: 13px; background: transparent; '
        style += f'color: {c["text2"]}; text-decoration: line-through;' if done else f'color: {c["text"]};'
        title.setStyleSheet(style)
        layout.addWidget(title)

        if task.get('goal_id'):
            g_lbl = QLabel('🎯')
            g_lbl.setStyleSheet('font-size: 11px; background: transparent;')
            layout.addWidget(g_lbl)

        if category:
            cat_lbl = QLabel(f'{category.get("icon","")} {category.get("name","")}')
            cat_lbl.setStyleSheet(
                f'font-size: 10px; color: {category.get("color","#999")}; '
                f'background: transparent; padding: 1px 4px;'
            )
            layout.addWidget(cat_lbl)
