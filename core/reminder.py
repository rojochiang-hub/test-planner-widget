# 定时提醒：QTimer 每分钟轮询，到点发送 Windows Toast 通知
import datetime
from PyQt6.QtCore import QTimer, QObject


def _send_toast(title: str, message: str) -> None:
    try:
        from plyer import notification
        notification.notify(
            title=title,
            message=message,
            app_name='PlannerWidget',
            timeout=8,
        )
    except Exception as e:
        print(f'[Reminder] 通知失败: {e}')


class Reminder(QObject):
    def __init__(self, db, parent=None):
        super().__init__(parent)
        self.db = db
        self._timer = QTimer(self)
        self._timer.setInterval(60_000)
        self._timer.timeout.connect(self._check)
        # 记录已触发日期，防止同一天重复通知
        self._daily_sent: datetime.date | None = None
        self._weekly_sent: datetime.date | None = None

    def start(self):
        self._timer.start()

    def stop(self):
        self._timer.stop()

    def _check(self):
        from core.settings_manager import SettingsManager
        s = SettingsManager()

        now = datetime.datetime.now()
        today = now.date()
        hm = now.strftime('%H:%M')

        # ── 每日 21:00：若明天无任务则提醒 ─────────────────
        if (s.get('reminder_daily_enabled', True)
                and hm == s.get('reminder_daily_time', '21:00')
                and self._daily_sent != today):
            self._daily_sent = today
            tomorrow = (today + datetime.timedelta(days=1)).isoformat()
            if not self.db.get_tasks_by_date(tomorrow):
                _send_toast('📅 日程提醒', '明天还没有规划，现在去安排？')

        # ── 每周日 20:00：若下周无周目标则提醒 ───────────
        if (s.get('reminder_weekly_enabled', True)
                and hm == s.get('reminder_weekly_time', '20:00')
                and today.weekday() == 6  # 0=周一，6=周日
                and self._weekly_sent != today):
            self._weekly_sent = today
            # 计算下周的 ISO 周期字符串
            next_week_date = today + datetime.timedelta(days=7)
            year, week, _ = next_week_date.isocalendar()
            period = f'{year}-W{week:02d}'
            if self.db.get_weekly_goals_count(period) == 0:
                _send_toast('🎯 周计划提醒', '下周还没有目标，快去规划一下')
