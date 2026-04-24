# 数据库层：所有 SQLite 建表 / CRUD 操作统一在此文件实现，UI 层不直接操作 sqlite3
import sqlite3
from pathlib import Path
from typing import List, Optional
from datetime import datetime

BASE_DIR = Path(__file__).parent.parent
DB_PATH = BASE_DIR / 'data' / 'planner.db'

_DDL = '''
CREATE TABLE IF NOT EXISTS categories (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    name        TEXT NOT NULL,
    color       TEXT NOT NULL,
    icon        TEXT DEFAULT '',
    sort_order  INTEGER DEFAULT 0,
    is_system   INTEGER DEFAULT 0,
    created_at  TEXT DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS goals (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    title       TEXT NOT NULL,
    description TEXT DEFAULT '',
    level       TEXT NOT NULL,
    period      TEXT NOT NULL,
    category_id INTEGER REFERENCES categories(id),
    is_done     INTEGER DEFAULT 0,
    created_at  TEXT DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS tasks (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    title           TEXT NOT NULL,
    note            TEXT DEFAULT '',
    category_id     INTEGER REFERENCES categories(id),
    goal_id         INTEGER REFERENCES goals(id) DEFAULT NULL,
    date            TEXT NOT NULL,
    original_date   TEXT NOT NULL,
    estimated_min   INTEGER DEFAULT 0,
    is_done         INTEGER DEFAULT 0,
    done_at         TEXT DEFAULT NULL,
    is_postponed    INTEGER DEFAULT 0,
    postpone_count  INTEGER DEFAULT 0,
    sort_order      INTEGER DEFAULT 0,
    created_at      TEXT DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS time_logs (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    task_id     INTEGER NOT NULL REFERENCES tasks(id),
    started_at  TEXT NOT NULL,
    ended_at    TEXT DEFAULT NULL,
    duration_s  INTEGER DEFAULT 0
);
'''

_DEFAULT_CATEGORIES = [
    ('科研',  '#5C6BC0', '🔬', 1, 1),
    ('工作',  '#EF5350', '💼', 2, 1),
    ('学习',  '#26A69A', '📚', 3, 1),
    ('牛马',  '#FF7043', '🐴', 4, 1),
    ('生活',  '#66BB6A', '🏠', 5, 1),
    ('新想法','#AB47BC', '💡', 6, 1),
]


class Database:
    def __init__(self):
        DB_PATH.parent.mkdir(exist_ok=True)
        self.conn = sqlite3.connect(str(DB_PATH), check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        self.conn.execute('PRAGMA journal_mode=WAL')
        self._init_tables()
        self._init_default_categories()

    # ── 初始化 ──────────────────────────────────────────────

    def _init_tables(self):
        self.conn.executescript(_DDL)
        self.conn.commit()

    def _init_default_categories(self):
        count = self.conn.execute('SELECT COUNT(*) FROM categories').fetchone()[0]
        if count == 0:
            self.conn.executemany(
                'INSERT INTO categories (name, color, icon, sort_order, is_system) VALUES (?,?,?,?,?)',
                _DEFAULT_CATEGORIES,
            )
            self.conn.commit()

    # ── Category ─────────────────────────────────────────────

    def get_categories(self) -> List[dict]:
        rows = self.conn.execute(
            'SELECT * FROM categories ORDER BY sort_order'
        ).fetchall()
        return [dict(r) for r in rows]

    def get_category(self, category_id: int) -> Optional[dict]:
        row = self.conn.execute(
            'SELECT * FROM categories WHERE id = ?', (category_id,)
        ).fetchone()
        return dict(row) if row else None

    def add_category(self, name: str, color: str, icon: str = '') -> int:
        cur = self.conn.execute(
            'INSERT INTO categories (name, color, icon) VALUES (?,?,?)',
            (name, color, icon),
        )
        self.conn.commit()
        return cur.lastrowid

    def update_category(self, category_id: int, **kwargs) -> None:
        if not kwargs:
            return
        fields = ', '.join(f'{k} = ?' for k in kwargs)
        self.conn.execute(
            f'UPDATE categories SET {fields} WHERE id = ?',
            [*kwargs.values(), category_id],
        )
        self.conn.commit()

    def delete_category(self, category_id: int) -> None:
        self.conn.execute('DELETE FROM categories WHERE id = ?', (category_id,))
        self.conn.commit()

    # ── Goal ─────────────────────────────────────────────────

    def get_goals(self, category_id: int = None) -> List[dict]:
        if category_id:
            rows = self.conn.execute(
                'SELECT * FROM goals WHERE category_id = ? ORDER BY created_at',
                (category_id,),
            ).fetchall()
        else:
            rows = self.conn.execute(
                'SELECT * FROM goals ORDER BY created_at'
            ).fetchall()
        return [dict(r) for r in rows]

    def add_goal(self, title: str, level: str, period: str,
                 category_id: int = None, description: str = '') -> int:
        cur = self.conn.execute(
            'INSERT INTO goals (title, description, level, period, category_id) VALUES (?,?,?,?,?)',
            (title, description, level, period, category_id),
        )
        self.conn.commit()
        return cur.lastrowid

    # ── Task ─────────────────────────────────────────────────

    def get_tasks_by_date(self, date_str: str) -> List[dict]:
        rows = self.conn.execute(
            'SELECT * FROM tasks WHERE date = ? ORDER BY category_id, sort_order, created_at',
            (date_str,),
        ).fetchall()
        return [dict(r) for r in rows]

    def get_task(self, task_id: int) -> Optional[dict]:
        row = self.conn.execute(
            'SELECT * FROM tasks WHERE id = ?', (task_id,)
        ).fetchone()
        return dict(row) if row else None

    def add_task(self, title: str, category_id: int, date_str: str,
                 note: str = '', estimated_min: int = 0,
                 goal_id: int = None) -> int:
        cur = self.conn.execute(
            '''INSERT INTO tasks
               (title, note, category_id, goal_id, date, original_date, estimated_min)
               VALUES (?,?,?,?,?,?,?)''',
            (title, note, category_id, goal_id, date_str, date_str, estimated_min),
        )
        self.conn.commit()
        return cur.lastrowid

    def update_task(self, task_id: int, **kwargs) -> None:
        if not kwargs:
            return
        fields = ', '.join(f'{k} = ?' for k in kwargs)
        self.conn.execute(
            f'UPDATE tasks SET {fields} WHERE id = ?',
            [*kwargs.values(), task_id],
        )
        self.conn.commit()

    def delete_task(self, task_id: int) -> None:
        self.conn.execute('DELETE FROM tasks WHERE id = ?', (task_id,))
        self.conn.commit()

    def mark_task_done(self, task_id: int, done: bool) -> None:
        done_at = datetime.now().isoformat() if done else None
        self.conn.execute(
            'UPDATE tasks SET is_done = ?, done_at = ? WHERE id = ?',
            (int(done), done_at, task_id),
        )
        self.conn.commit()

    def get_unfinished_tasks_before(self, date_str: str) -> List[dict]:
        """返回 date_str 之前所有未完成的任务（用于顺延检查）"""
        rows = self.conn.execute(
            'SELECT * FROM tasks WHERE date < ? AND is_done = 0',
            (date_str,),
        ).fetchall()
        return [dict(r) for r in rows]

    def postpone_task(self, task_id: int, new_date: str) -> None:
        self.conn.execute(
            '''UPDATE tasks
               SET date = ?, is_postponed = 1, postpone_count = postpone_count + 1
               WHERE id = ?''',
            (new_date, task_id),
        )
        self.conn.commit()

    # ── TimeLog ──────────────────────────────────────────────

    def start_time_log(self, task_id: int) -> int:
        cur = self.conn.execute(
            'INSERT INTO time_logs (task_id, started_at) VALUES (?, ?)',
            (task_id, datetime.now().isoformat()),
        )
        self.conn.commit()
        return cur.lastrowid

    def stop_time_log(self, log_id: int) -> None:
        row = self.conn.execute(
            'SELECT started_at FROM time_logs WHERE id = ?', (log_id,)
        ).fetchone()
        if not row:
            return
        started = datetime.fromisoformat(row['started_at'])
        ended = datetime.now()
        duration = int((ended - started).total_seconds())
        self.conn.execute(
            'UPDATE time_logs SET ended_at = ?, duration_s = ? WHERE id = ?',
            (ended.isoformat(), duration, log_id),
        )
        self.conn.commit()

    def get_today_total_seconds(self, date_str: str) -> int:
        """今日所有任务已完成计时的总秒数（ended_at 不为空的记录）"""
        row = self.conn.execute(
            '''SELECT COALESCE(SUM(tl.duration_s), 0) AS total
               FROM time_logs tl
               JOIN tasks t ON t.id = tl.task_id
               WHERE t.date = ? AND tl.ended_at IS NOT NULL''',
            (date_str,),
        ).fetchone()
        return int(row['total']) if row else 0

    def get_category_stats(self, date_str: str) -> List[dict]:
        """今日各分类的任务总数与完成数，用于今日总结"""
        rows = self.conn.execute(
            '''SELECT c.id, c.name, c.color, c.icon,
                      COUNT(t.id) AS total,
                      SUM(t.is_done) AS done
               FROM categories c
               JOIN tasks t ON t.category_id = c.id
               WHERE t.date = ?
               GROUP BY c.id
               ORDER BY c.sort_order''',
            (date_str,),
        ).fetchall()
        return [dict(r) for r in rows]

    # ── Goal 扩展 ────────────────────────────────────────────

    def get_goal(self, goal_id: int) -> Optional[dict]:
        row = self.conn.execute(
            'SELECT * FROM goals WHERE id = ?', (goal_id,)
        ).fetchone()
        return dict(row) if row else None

    def update_goal(self, goal_id: int, **kwargs) -> None:
        if not kwargs:
            return
        fields = ', '.join(f'{k} = ?' for k in kwargs)
        self.conn.execute(
            f'UPDATE goals SET {fields} WHERE id = ?',
            [*kwargs.values(), goal_id],
        )
        self.conn.commit()

    def get_weekly_goals_count(self, period: str) -> int:
        """返回指定 ISO 周（如 '2024-W03'）的周目标数量"""
        row = self.conn.execute(
            "SELECT COUNT(*) FROM goals WHERE level = 'week' AND period = ?",
            (period,),
        ).fetchone()
        return row[0] if row else 0

    def get_goal_progress(self, goal_id: int) -> dict:
        """返回某目标关联任务的完成进度 {'total': int, 'done': int}"""
        row = self.conn.execute(
            '''SELECT COUNT(*) AS total, COALESCE(SUM(is_done), 0) AS done
               FROM tasks WHERE goal_id = ?''',
            (goal_id,),
        ).fetchone()
        return {'total': row['total'], 'done': int(row['done'])} if row else {'total': 0, 'done': 0}

    def get_goals_with_progress(self) -> List[dict]:
        """返回所有目标，附带关联任务进度（用于今日总结）"""
        goals = self.get_goals()
        for g in goals:
            prog = self.get_goal_progress(g['id'])
            g['task_total'] = prog['total']
            g['task_done'] = prog['done']
        return goals

    def reorder_categories(self, id_order: List[int]) -> None:
        """按给定 id 列表更新 sort_order"""
        for i, cat_id in enumerate(id_order):
            self.conn.execute(
                'UPDATE categories SET sort_order = ? WHERE id = ?', (i, cat_id)
            )
        self.conn.commit()

    # ── 关闭 ─────────────────────────────────────────────────

    def close(self):
        self.conn.close()
