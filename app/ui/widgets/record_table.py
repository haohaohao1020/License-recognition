from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QLineEdit, QComboBox, QDateEdit, QTableWidget, QTableWidgetItem,
    QHeaderView, QAbstractItemView, QMessageBox, QFrame, QGroupBox,
)
from PySide6.QtCore import Qt, Signal, QDate
from PySide6.QtGui import QColor, QBrush, QFont


class RecordTable(QFrame):
    """识别记录管理表格

    支持检索、分页、删除、导出等操作
    """

    record_selected = Signal(int)
    delete_requested = Signal(int)
    batch_delete_requested = Signal(list)
    export_requested = Signal(str)

    PLATE_TYPE_NAMES = {
        "blue_plate": "蓝牌",
        "green_plate": "绿牌",
        "yellow_plate": "黄牌",
        "new_energy": "新能源车牌",
        "unknown": "未知类型",
    }

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("resultFrame")
        self._records = []
        self._init_ui()

    def _init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(15, 15, 15, 15)
        layout.setSpacing(10)

        title = QLabel("识别记录管理")
        title.setObjectName("sectionLabel")
        layout.addWidget(title)

        search_group = QGroupBox("检索筛选")
        search_layout = QHBoxLayout(search_group)

        search_layout.addWidget(QLabel("关键词:"))
        self._search_input = QLineEdit()
        self._search_input.setPlaceholderText("输入车牌号码搜索...")
        self._search_input.setMinimumWidth(200)
        self._search_input.textChanged.connect(self._on_search_changed)
        search_layout.addWidget(self._search_input)

        search_layout.addWidget(QLabel("起始日期:"))
        self._start_date = QDateEdit()
        self._start_date.setCalendarPopup(True)
        self._start_date.setDisplayFormat("yyyy-MM-dd")
        self._start_date.setDate(QDate.currentDate().addDays(-30))
        self._start_date.dateChanged.connect(self._on_search_changed)
        search_layout.addWidget(self._start_date)

        search_layout.addWidget(QLabel("截止日期:"))
        self._end_date = QDateEdit()
        self._end_date.setCalendarPopup(True)
        self._end_date.setDisplayFormat("yyyy-MM-dd")
        self._end_date.setDate(QDate.currentDate())
        self._end_date.dateChanged.connect(self._on_search_changed)
        search_layout.addWidget(self._end_date)

        search_layout.addWidget(QLabel("类型:"))
        self._type_combo = QComboBox()
        self._type_combo.addItem("全部", "")
        for key, name in self.PLATE_TYPE_NAMES.items():
            self._type_combo.addItem(name, key)
        self._type_combo.currentIndexChanged.connect(self._on_search_changed)
        search_layout.addWidget(self._type_combo)

        self._search_btn = QPushButton("搜索")
        self._search_btn.setObjectName("primaryButton")
        self._search_btn.clicked.connect(self._on_search_clicked)
        search_layout.addWidget(self._search_btn)

        layout.addWidget(search_group)

        self._table = QTableWidget()
        self._table.setColumnCount(8)
        self._table.setHorizontalHeaderLabels([
            "ID", "车牌号", "车牌类型", "置信度",
            "识别时间", "是否有效", "图片路径", "操作",
        ])
        self._table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeToContents)
        self._table.horizontalHeader().setStretchLastSection(True)
        self._table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self._table.setSelectionMode(QAbstractItemView.SingleSelection)
        self._table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self._table.setAlternatingRowColors(True)
        self._table.verticalHeader().setVisible(False)
        self._table.itemDoubleClicked.connect(self._on_item_double_clicked)
        self._table.itemClicked.connect(self._on_item_clicked)
        layout.addWidget(self._table)

        button_layout = QHBoxLayout()

        self._stats_label = QLabel("共 0 条记录")
        self._stats_label.setObjectName("statusLabel")
        button_layout.addWidget(self._stats_label)

        button_layout.addStretch()

        self._delete_btn = QPushButton("删除选中")
        self._delete_btn.setObjectName("dangerButton")
        self._delete_btn.setMinimumHeight(35)
        self._delete_btn.clicked.connect(self._on_delete_clicked)
        button_layout.addWidget(self._delete_btn)

        self._clear_btn = QPushButton("清空全部")
        self._clear_btn.setObjectName("dangerButton")
        self._clear_btn.setMinimumHeight(35)
        self._clear_btn.clicked.connect(self._on_clear_all_clicked)
        button_layout.addWidget(self._clear_btn)

        self._export_csv_btn = QPushButton("导出 CSV")
        self._export_csv_btn.setMinimumHeight(35)
        self._export_csv_btn.clicked.connect(
            lambda: self.export_requested.emit("csv")
        )
        button_layout.addWidget(self._export_csv_btn)

        self._export_excel_btn = QPushButton("导出 Excel")
        self._export_excel_btn.setObjectName("primaryButton")
        self._export_excel_btn.setMinimumHeight(35)
        self._export_excel_btn.clicked.connect(
            lambda: self.export_requested.emit("excel")
        )
        button_layout.addWidget(self._export_excel_btn)

        layout.addLayout(button_layout)

        self.setStyleSheet("""
            QFrame#resultFrame {
                background-color: #181825;
                border: 1px solid #45475a;
                border-radius: 8px;
            }
            QTableWidget {
                background-color: #181825;
                color: #cdd6f4;
                gridline-color: #45475a;
                border: 1px solid #45475a;
                selection-background-color: #89b4fa;
                selection-color: #1e1e2e;
            }
            QHeaderView::section {
                background-color: #313244;
                color: #cdd6f4;
                padding: 8px;
                border: 1px solid #45475a;
                font-weight: bold;
            }
        """)

    def set_records(self, records):
        """设置记录列表

        Args:
            records: list of dict
        """
        self._records = records or []
        self._update_table()
        self._stats_label.setText(f"共 {len(self._records)} 条记录")

    def add_record(self, record):
        """添加单条记录"""
        if record:
            self._records.insert(0, record)
            self._update_table()
            self._stats_label.setText(f"共 {len(self._records)} 条记录")

    def _update_table(self):
        self._table.setRowCount(len(self._records))

        for row, record in enumerate(self._records):
            self._table.setItem(row, 0, self._create_item(str(record.get("id", ""))))
            self._table.setItem(row, 1, self._create_item(record.get("plate_number", "")))

            plate_type = self.PLATE_TYPE_NAMES.get(
                record.get("plate_type", "unknown"), "未知类型"
            )
            self._table.setItem(row, 2, self._create_item(plate_type))

            confidence = record.get("confidence", 0)
            conf_item = self._create_item(f"{confidence:.2%}")
            if confidence < 0.7:
                conf_item.setForeground(QBrush(QColor("#f38ba8")))
            elif confidence < 0.85:
                conf_item.setForeground(QBrush(QColor("#fab387")))
            else:
                conf_item.setForeground(QBrush(QColor("#a6e3a1")))
            self._table.setItem(row, 3, conf_item)

            self._table.setItem(row, 4, self._create_item(record.get("recognized_at", "")))

            is_valid = "是" if record.get("is_valid") else "否"
            valid_item = self._create_item(is_valid)
            if record.get("is_valid"):
                valid_item.setForeground(QBrush(QColor("#a6e3a1")))
            else:
                valid_item.setForeground(QBrush(QColor("#f38ba8")))
            self._table.setItem(row, 5, valid_item)

            self._table.setItem(row, 6, self._create_item(record.get("image_path", "")))

            op_item = self._create_item("双击查看")
            op_item.setForeground(QBrush(QColor("#89b4fa")))
            self._table.setItem(row, 7, op_item)

        self._table.resizeColumnsToContents()
        self._table.horizontalHeader().setStretchLastSection(True)

    def _create_item(self, text):
        item = QTableWidgetItem(text)
        item.setTextAlignment(Qt.AlignCenter)
        return item

    def _on_search_changed(self):
        pass

    def _on_search_clicked(self):
        from app.storage.database import DatabaseManager
        from app.utils.config import load_config

        config = load_config()
        db = DatabaseManager(config.get("database_path"))

        keyword = self._search_input.text().strip()
        start_date = self._start_date.date().toString("yyyy-MM-dd")
        end_date = self._end_date.date().toString("yyyy-MM-dd")
        plate_type = self._type_combo.currentData()

        records = db.get_records(
            keyword=keyword or None,
            start_date=start_date,
            end_date=end_date,
        )

        if plate_type:
            records = [r for r in records if r.get("plate_type") == plate_type]

        self.set_records(records)
        db.close()

    def _on_item_clicked(self, item):
        row = item.row()
        if 0 <= row < len(self._records):
            record = self._records[row]
            self.record_selected.emit(record.get("id", 0))

    def _on_item_double_clicked(self, item):
        row = item.row()
        if 0 <= row < len(self._records):
            record = self._records[row]
            image_path = record.get("image_path", "")
            if image_path:
                import os
                if os.path.exists(image_path):
                    import subprocess
                    subprocess.Popen(["explorer", "/select,", image_path])

    def _on_delete_clicked(self):
        selected = self._table.selectedItems()
        if not selected:
            QMessageBox.warning(self, "提示", "请先选择要删除的记录")
            return

        rows = set(item.row() for item in selected)
        reply = QMessageBox.question(
            self, "确认删除",
            f"确定要删除选中的 {len(rows)} 条记录吗?",
            QMessageBox.Yes | QMessageBox.No,
        )

        if reply == QMessageBox.Yes:
            record_ids = [self._records[r].get("id") for r in rows]
            self.batch_delete_requested.emit(record_ids)

    def _on_clear_all_clicked(self):
        reply = QMessageBox.warning(
            self, "确认清空",
            "确定要清空所有识别记录吗？此操作不可恢复！",
            QMessageBox.Yes | QMessageBox.No,
        )
        if reply == QMessageBox.Yes:
            self.batch_delete_requested.emit([])

    def get_current_records(self):
        return self._records
