# 计时器管理器：同一时刻只允许一个任务计时，每秒向外发出 tick 信号
from PyQt6.QtCore import QObject, QTimer, pyqtSignal

from core.database import Database


class TimerManager(QObject):
    # 信号：(task_id, 已计时秒数) — TaskItem 监听此信号刷新显示
    tick = pyqtSignal(int, int)

    def __init__(self, db: Database):
        super().__init__()
        self.db = db
        self._active_task_id: int | None = None
        self._active_log_id: int | None = None
        self._elapsed: int = 0  # 当前会话已计时秒数

        self._qtimer = QTimer(self)
        self._qtimer.setInterval(1000)
        self._qtimer.timeout.connect(self._on_tick)

    # ── 对外接口 ──────────────────────────────────────────────

    def start(self, task_id: int) -> None:
        """开始为指定任务计时；若已有计时任务则先停止"""
        if self._active_task_id is not None:
            self.stop()
        self._active_task_id = task_id
        self._active_log_id = self.db.start_time_log(task_id)
        self._elapsed = 0
        self._qtimer.start()

    def stop(self) -> None:
        """停止当前计时并将 duration_s 写入数据库"""
        if self._active_log_id is None:
            return
        self._qtimer.stop()
        self.db.stop_time_log(self._active_log_id)
        self._active_task_id = None
        self._active_log_id = None
        self._elapsed = 0

    def is_running(self, task_id: int) -> bool:
        return self._active_task_id == task_id

    def elapsed(self, task_id: int) -> int:
        """返回指定任务本次会话已计时秒数（未计时则返回 0）"""
        return self._elapsed if self._active_task_id == task_id else 0

    def active_task_id(self) -> int | None:
        return self._active_task_id

    # ── 内部 ─────────────────────────────────────────────────

    def _on_tick(self) -> None:
        self._elapsed += 1
        if self._active_task_id is not None:
            self.tick.emit(self._active_task_id, self._elapsed)
