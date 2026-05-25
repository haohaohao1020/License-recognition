from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QFrame,
    QPushButton, QLineEdit, QGroupBox, QProgressBar, QSizePolicy,
)
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QFont, QColor


class ResultPanel(QFrame):
    """识别结果展示面板

    展示车牌号、车牌类型、置信度、合法性、字符详情等
    """

    edit_requested = Signal(str)
    save_requested = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("resultFrame")
        self._current_result = None
        self._init_ui()

    def _init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(15, 15, 15, 15)
        layout.setSpacing(12)

        title = QLabel("识别结果")
        title.setObjectName("sectionLabel")
        layout.addWidget(title)

        number_group = QGroupBox("车牌号码")
        number_layout = QVBoxLayout(number_group)

        self._plate_number_label = QLabel("--")
        self._plate_number_label.setObjectName("plateNumberLabel")
        self._plate_number_label.setAlignment(Qt.AlignCenter)
        self._plate_number_label.setMinimumHeight(60)
        number_layout.addWidget(self._plate_number_label)

        edit_layout = QHBoxLayout()
        self._edit_input = QLineEdit()
        self._edit_input.setPlaceholderText("手动修正车牌号码...")
        self._edit_input.setMinimumHeight(35)
        edit_layout.addWidget(self._edit_input)

        self._apply_btn = QPushButton("应用修正")
        self._apply_btn.setObjectName("primaryButton")
        self._apply_btn.setMinimumHeight(35)
        self._apply_btn.clicked.connect(self._on_apply_edit)
        edit_layout.addWidget(self._apply_btn)

        number_layout.addLayout(edit_layout)
        layout.addWidget(number_group)

        info_group = QGroupBox("详细信息")
        info_layout = QVBoxLayout(info_group)

        type_layout = QHBoxLayout()
        type_label = QLabel("车牌类型:")
        type_label.setStyleSheet("font-weight: bold;")
        type_layout.addWidget(type_label)

        self._plate_type_label = QLabel("--")
        self._plate_type_label.setObjectName("plateTypeLabel")
        type_layout.addWidget(self._plate_type_label)
        type_layout.addStretch()
        info_layout.addLayout(type_layout)

        conf_layout = QHBoxLayout()
        conf_label = QLabel("置信度:")
        conf_label.setStyleSheet("font-weight: bold;")
        conf_layout.addWidget(conf_label)

        self._confidence_label = QLabel("--")
        self._confidence_label.setObjectName("confidenceLabel")
        conf_layout.addWidget(self._confidence_label)
        conf_layout.addStretch()
        info_layout.addLayout(conf_layout)

        valid_layout = QHBoxLayout()
        valid_label = QLabel("格式校验:")
        valid_label.setStyleSheet("font-weight: bold;")
        valid_layout.addWidget(valid_label)

        self._valid_label = QLabel("--")
        self._valid_label.setObjectName("validLabel")
        valid_layout.addWidget(self._valid_label)
        valid_layout.addStretch()
        info_layout.addLayout(valid_layout)

        time_layout = QHBoxLayout()
        time_label = QLabel("识别时间:")
        time_label.setStyleSheet("font-weight: bold;")
        time_layout.addWidget(time_label)

        self._time_label = QLabel("--")
        time_layout.addWidget(self._time_label)
        time_layout.addStretch()
        info_layout.addLayout(time_layout)

        layout.addWidget(info_group)

        self._progress_bar = QProgressBar()
        self._progress_bar.setRange(0, 100)
        self._progress_bar.setValue(0)
        self._progress_bar.setTextVisible(True)
        self._progress_bar.setMinimumHeight(25)
        layout.addWidget(self._progress_bar)

        button_layout = QHBoxLayout()
        self._save_btn = QPushButton("保存记录")
        self._save_btn.setObjectName("successButton")
        self._save_btn.setMinimumHeight(40)
        self._save_btn.clicked.connect(self.save_requested.emit)
        button_layout.addWidget(self._save_btn)

        self._edit_btn = QPushButton("编辑")
        self._edit_btn.setMinimumHeight(40)
        self._edit_btn.clicked.connect(self._on_edit_click)
        button_layout.addWidget(self._edit_btn)

        self._clear_btn = QPushButton("清空")
        self._clear_btn.setObjectName("dangerButton")
        self._clear_btn.setMinimumHeight(40)
        self._clear_btn.clicked.connect(self.clear_result)
        button_layout.addWidget(self._clear_btn)

        layout.addLayout(button_layout)

        layout.addStretch()

        self.setStyleSheet("""
            QFrame#resultFrame {
                background-color: #181825;
                border: 1px solid #45475a;
                border-radius: 8px;
            }
            QGroupBox {
                color: #cdd6f4;
                border: 1px solid #45475a;
                border-radius: 6px;
                margin-top: 12px;
                padding: 10px;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 15px;
                padding: 0 8px;
                color: #a6adc8;
                font-weight: bold;
            }
        """)

    def set_result(self, result):
        """设置识别结果

        Args:
            result: dict 包含:
                plate_number, confidence, plate_type, plate_type_name,
                is_valid, char_details, recognized_at
        """
        self._current_result = result
        if not result:
            self.clear_result()
            return

        plate_number = result.get("plate_number", "")
        self._plate_number_label.setText(plate_number if plate_number else "--")
        self._edit_input.setText(plate_number if plate_number else "")

        plate_type_name = result.get("plate_type_name", "未知类型")
        self._plate_type_label.setText(plate_type_name)

        confidence = result.get("confidence", 0)
        self._confidence_label.setText(f"{confidence:.2%}")
        self._progress_bar.setValue(int(confidence * 100))

        is_valid = result.get("is_valid")
        if is_valid is True:
            self._valid_label.setText("有效")
            self._valid_label.setProperty("valid", "true")
        elif is_valid is False:
            self._valid_label.setText("无效")
            self._valid_label.setProperty("valid", "false")
        else:
            self._valid_label.setText("未知")
            self._valid_label.setProperty("valid", "unknown")
        self._valid_label.style().unpolish(self._valid_label)
        self._valid_label.style().polish(self._valid_label)

        recognized_at = result.get("recognized_at", "--")
        self._time_label.setText(recognized_at)

    def get_current_result(self):
        return self._current_result

    def get_edited_number(self):
        return self._edit_input.text().strip()

    def set_progress(self, value, text=None):
        """设置进度条

        Args:
            value: 0-100
            text: 进度文字
        """
        self._progress_bar.setValue(int(value))
        if text:
            self._progress_bar.setFormat(text)

    def clear_result(self):
        self._current_result = None
        self._plate_number_label.setText("--")
        self._plate_type_label.setText("--")
        self._confidence_label.setText("--")
        self._valid_label.setText("--")
        self._valid_label.setProperty("valid", "unknown")
        self._time_label.setText("--")
        self._edit_input.clear()
        self._progress_bar.setValue(0)

    def _on_edit_click(self):
        current = self._plate_number_label.text()
        if current and current != "--":
            self._edit_input.setText(current)
            self._edit_input.setFocus()

    def _on_apply_edit(self):
        edited = self._edit_input.text().strip()
        if edited:
            self._plate_number_label.setText(edited)
            self.edit_requested.emit(edited)
