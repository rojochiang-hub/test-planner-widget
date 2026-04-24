# 年度计划视图（P7+ 实现，当前为占位）
from PyQt6.QtWidgets import QLabel
from PyQt6.QtCore import Qt


class YearlyView(QLabel):
    def __init__(self, db=None):
        super().__init__('年度视图即将上线')
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setStyleSheet('color: #CCCCCC; font-size: 13px;')
