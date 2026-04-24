# 正向计时器组件（P7+ 实现，当前为占位）
from PyQt6.QtWidgets import QWidget, QLabel, QHBoxLayout
from PyQt6.QtCore import QTimer, Qt


class TimerWidget(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        layout = QHBoxLayout(self)
        self._label = QLabel('00:00:00')
        self._label.setStyleSheet('font-size: 12px; color: #888888;')
        layout.addWidget(self._label)
        self._elapsed = 0
        self._timer = QTimer(self)
        self._timer.setInterval(1000)
        self._timer.timeout.connect(self._tick)

    def start(self):
        self._elapsed = 0
        self._timer.start()

    def stop(self):
        self._timer.stop()

    def _tick(self):
        self._elapsed += 1
        h, rem = divmod(self._elapsed, 3600)
        m, s = divmod(rem, 60)
        self._label.setText(f'{h:02d}:{m:02d}:{s:02d}')
