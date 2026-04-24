# 添加 / 编辑任务弹窗：title / 分类 / 预估时间 / 备注四个字段
from datetime import date

from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QFormLayout,
    QLabel, QLineEdit, QComboBox, QSpinBox, QTextEdit, QPushButton,
)
from PyQt6.QtCore import Qt

from core.database import Database


class AddTaskDialog(QDialog):
    def __init__(self, db: Database, task: dict = None, parent=None):
        super().__init__(parent)
        self.db = db
        self.task = task  # None → 新建，否则 → 编辑
        self.categories = db.get_categories()
        self._setup_ui()
        if task:
            self._fill_fields(task)

    def _setup_ui(self):
        self.setWindowTitle('编辑任务' if self.task else '添加任务')
        self.setFixedWidth(300)
        self.setWindowFlags(Qt.WindowType.Dialog | Qt.WindowType.WindowTitleHint |
                            Qt.WindowType.WindowCloseButtonHint)

        root = QVBoxLayout(self)
        root.setSpacing(12)
        root.setContentsMargins(16, 16, 16, 16)

        form = QFormLayout()
        form.setLabelAlignment(Qt.AlignmentFlag.AlignRight)
        form.setSpacing(8)

        # 任务名
        self.title_edit = QLineEdit()
        self.title_edit.setPlaceholderText('任务名称（必填）')
        self.title_edit.setStyleSheet(self._input_style())
        form.addRow('任务：', self.title_edit)

        # 分类
        self.cat_combo = QComboBox()
        self.cat_combo.setStyleSheet(self._combo_style())
        for cat in self.categories:
            self.cat_combo.addItem(f"{cat['icon']} {cat['name']}", cat['id'])
        form.addRow('分类：', self.cat_combo)

        # 预估时间
        self.est_spin = QSpinBox()
        self.est_spin.setRange(0, 480)
        self.est_spin.setSuffix(' 分钟')
        self.est_spin.setSpecialValueText('不限')
        form.addRow('预估：', self.est_spin)

        # 备注
        self.note_edit = QTextEdit()
        self.note_edit.setFixedHeight(60)
        self.note_edit.setPlaceholderText('备注（可选）')
        self.note_edit.setStyleSheet(self._input_style())
        form.addRow('备注：', self.note_edit)

        root.addLayout(form)

        # 按钮行
        btn_row = QHBoxLayout()
        btn_row.setSpacing(8)

        cancel_btn = QPushButton('取消')
        cancel_btn.setFixedHeight(32)
        cancel_btn.clicked.connect(self.reject)

        save_btn = QPushButton('保存')
        save_btn.setFixedHeight(32)
        save_btn.setDefault(True)
        save_btn.setStyleSheet('''
            QPushButton {
                background: #5C6BC0; color: white;
                border: none; border-radius: 5px;
                padding: 0 20px;
            }
            QPushButton:hover { background: #4A5AB0; }
            QPushButton:pressed { background: #3A4AA0; }
        ''')
        save_btn.clicked.connect(self._save)

        btn_row.addStretch()
        btn_row.addWidget(cancel_btn)
        btn_row.addWidget(save_btn)
        root.addLayout(btn_row)

    # ── 填充编辑数据 ──────────────────────────────────────────

    def _fill_fields(self, task: dict):
        self.title_edit.setText(task.get('title', ''))
        self.note_edit.setPlainText(task.get('note', ''))
        self.est_spin.setValue(task.get('estimated_min', 0))
        cat_id = task.get('category_id')
        for i in range(self.cat_combo.count()):
            if self.cat_combo.itemData(i) == cat_id:
                self.cat_combo.setCurrentIndex(i)
                break

    # ── 保存 ─────────────────────────────────────────────────

    def _save(self):
        title = self.title_edit.text().strip()
        if not title:
            self.title_edit.setFocus()
            self.title_edit.setStyleSheet(self._input_style() +
                                          'border-color: #EF5350;')
            return

        cat_id = self.cat_combo.currentData()
        note = self.note_edit.toPlainText().strip()
        est = self.est_spin.value()

        if self.task:
            self.db.update_task(
                self.task['id'],
                title=title, category_id=cat_id,
                note=note, estimated_min=est,
            )
        else:
            today = date.today().isoformat()
            self.db.add_task(title, cat_id, today, note=note, estimated_min=est)

        self.accept()

    # ── 样式辅助 ─────────────────────────────────────────────

    @staticmethod
    def _input_style() -> str:
        return '''
            border: 1px solid #E0E0E0; border-radius: 5px;
            padding: 5px 8px; background: white;
        '''

    @staticmethod
    def _combo_style() -> str:
        return '''
            QComboBox {
                border: 1px solid #E0E0E0; border-radius: 5px;
                padding: 4px 8px; background: white;
            }
            QComboBox::drop-down { border: none; width: 16px; }
        '''
