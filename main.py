# 入口文件：初始化 Qt 应用、数据库、顺延逻辑、主题、提醒、系统托盘
import sys
import os
from pathlib import Path

ROOT = Path(__file__).parent
sys.path.insert(0, str(ROOT))
os.chdir(ROOT)

from PyQt6.QtWidgets import QApplication
from PyQt6.QtCore import Qt, QTimer

from core.database import Database
from core.scheduler import Scheduler
from core.reminder import Reminder
from core.theme_manager import ThemeManager
from ui.tray import TrayIcon


def main():
    QApplication.setHighDpiScaleFactorRoundingPolicy(
        Qt.HighDpiScaleFactorRoundingPolicy.PassThrough
    )

    app = QApplication(sys.argv)
    app.setApplicationName('PlannerWidget')
    app.setQuitOnLastWindowClosed(False)

    db = Database()

    theme_mgr = ThemeManager()
    theme_mgr.apply_to_app()

    postponed = Scheduler(db).run_daily_check()
    if postponed:
        print(f'[Scheduler] 顺延了 {postponed} 条未完成任务到今日')

    reminder = Reminder(db, parent=app)
    reminder.start()

    tray = TrayIcon(db, app, theme_mgr)
    tray.show()

    QTimer.singleShot(300, tray.open_panel)

    exit_code = app.exec()
    reminder.stop()
    db.close()
    sys.exit(exit_code)


if __name__ == '__main__':
    main()
