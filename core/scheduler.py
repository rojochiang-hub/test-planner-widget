# 顺延逻辑：应用启动时检查并将昨日（及更早）未完成任务顺延至今日
from datetime import date
from .database import Database


class Scheduler:
    def __init__(self, db: Database):
        self.db = db

    def run_daily_check(self) -> int:
        """将所有早于今日的未完成任务顺延到今天，返回顺延数量"""
        today = date.today().isoformat()
        tasks = self.db.get_unfinished_tasks_before(today)
        for task in tasks:
            self.db.postpone_task(task['id'], today)
        return len(tasks)
