LIGHT_QSS = """
QMainWindow {
    background-color: #f5f5f5;
}

QWidget {
    background-color: #f5f5f5;
    color: #333333;
    font-family: "Microsoft YaHei", "SimHei", sans-serif;
    font-size: 13px;
}

QLabel {
    color: #333333;
    background-color: transparent;
}

QLabel#titleLabel {
    font-size: 20px;
    font-weight: bold;
    color: #1565c0;
    padding: 10px;
}

QLabel#sectionLabel {
    font-size: 14px;
    font-weight: bold;
    color: #666666;
    padding: 5px;
}

QLabel#statusLabel {
    color: #666666;
    padding: 5px;
}

QPushButton {
    background-color: #ffffff;
    color: #333333;
    border: 1px solid #cccccc;
    border-radius: 6px;
    padding: 8px 16px;
    min-width: 80px;
    min-height: 20px;
}

QPushButton:hover {
    background-color: #e8e8e8;
    border: 1px solid #1565c0;
}

QPushButton:pressed {
    background-color: #d0d0d0;
}

QPushButton:disabled {
    background-color: #f0f0f0;
    color: #999999;
    border: 1px solid #dddddd;
}

QPushButton#primaryButton {
    background-color: #1565c0;
    color: #ffffff;
    border: 1px solid #1565c0;
    font-weight: bold;
}

QPushButton#primaryButton:hover {
    background-color: #1976d2;
    border: 1px solid #1976d2;
}

QPushButton#dangerButton {
    background-color: #e53935;
    color: #ffffff;
    border: 1px solid #e53935;
    font-weight: bold;
}

QPushButton#dangerButton:hover {
    background-color: #ef5350;
    border: 1px solid #ef5350;
}

QPushButton#successButton {
    background-color: #43a047;
    color: #ffffff;
    border: 1px solid #43a047;
    font-weight: bold;
}

QPushButton#successButton:hover {
    background-color: #66bb6a;
    border: 1px solid #66bb6a;
}

QLineEdit {
    background-color: #ffffff;
    color: #333333;
    border: 1px solid #cccccc;
    border-radius: 4px;
    padding: 6px 10px;
    selection-background-color: #1565c0;
    selection-color: #ffffff;
}

QLineEdit:focus {
    border: 1px solid #1565c0;
}

QComboBox {
    background-color: #ffffff;
    color: #333333;
    border: 1px solid #cccccc;
    border-radius: 4px;
    padding: 6px 10px;
}

QComboBox:hover {
    border: 1px solid #1565c0;
}

QComboBox::drop-down {
    border: none;
    width: 20px;
}

QComboBox QAbstractItemView {
    background-color: #ffffff;
    color: #333333;
    border: 1px solid #cccccc;
    selection-background-color: #1565c0;
    selection-color: #ffffff;
}

QTableWidget {
    background-color: #ffffff;
    color: #333333;
    gridline-color: #e0e0e0;
    border: 1px solid #cccccc;
    selection-background-color: #1565c0;
    selection-color: #ffffff;
}

QHeaderView::section {
    background-color: #f0f0f0;
    color: #333333;
    padding: 8px;
    border: 1px solid #e0e0e0;
    font-weight: bold;
}

QTableWidget::item {
    padding: 6px;
}

QTableWidget::item:selected {
    background-color: #1565c0;
    color: #ffffff;
}

QProgressBar {
    background-color: #e0e0e0;
    border: 1px solid #cccccc;
    border-radius: 4px;
    text-align: center;
    color: #333333;
}

QProgressBar::chunk {
    background-color: #1565c0;
    border-radius: 3px;
}

QScrollBar:vertical {
    background-color: #f0f0f0;
    width: 12px;
    margin: 0;
}

QScrollBar::handle:vertical {
    background-color: #c0c0c0;
    border-radius: 6px;
    min-height: 30px;
}

QScrollBar::handle:vertical:hover {
    background-color: #a0a0a0;
}

QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
    height: 0;
}

QScrollBar:horizontal {
    background-color: #f0f0f0;
    height: 12px;
    margin: 0;
}

QScrollBar::handle:horizontal {
    background-color: #c0c0c0;
    border-radius: 6px;
    min-width: 30px;
}

QScrollBar::handle:horizontal:hover {
    background-color: #a0a0a0;
}

QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {
    width: 0;
}

QGroupBox {
    color: #333333;
    border: 1px solid #cccccc;
    border-radius: 6px;
    margin-top: 12px;
    padding: 10px;
}

QGroupBox::title {
    subcontrol-origin: margin;
    left: 15px;
    padding: 0 8px;
    color: #666666;
    font-weight: bold;
}

QToolTip {
    background-color: #ffffff;
    color: #333333;
    border: 1px solid #cccccc;
    padding: 6px;
    border-radius: 4px;
}

QStatusBar {
    background-color: #e8e8e8;
    color: #666666;
    border-top: 1px solid #cccccc;
}

QStatusBar::item {
    border: none;
}

QMenuBar {
    background-color: #ffffff;
    color: #333333;
    border-bottom: 1px solid #e0e0e0;
}

QMenuBar::item {
    padding: 8px 16px;
}

QMenuBar::item:selected {
    background-color: #e8e8e8;
}

QMenu {
    background-color: #ffffff;
    color: #333333;
    border: 1px solid #cccccc;
}

QMenu::item {
    padding: 8px 24px;
}

QMenu::item:selected {
    background-color: #e8e8e8;
}

QFrame#imageFrame {
    background-color: #ffffff;
    border: 2px dashed #cccccc;
    border-radius: 8px;
}

QFrame#resultFrame {
    background-color: #ffffff;
    border: 1px solid #e0e0e0;
    border-radius: 8px;
}

QFrame#controlFrame {
    background-color: #ffffff;
    border: 1px solid #e0e0e0;
    border-radius: 8px;
}

QLabel#plateNumberLabel {
    font-size: 28px;
    font-weight: bold;
    color: #1565c0;
    padding: 10px;
    background-color: #e3f2fd;
    border-radius: 8px;
    border: 2px solid #1565c0;
}

QLabel#plateTypeLabel {
    font-size: 14px;
    color: #2e7d32;
    font-weight: bold;
}

QLabel#confidenceLabel {
    font-size: 14px;
    color: #ef6c00;
    font-weight: bold;
}

QLabel#validLabel {
    font-size: 14px;
    font-weight: bold;
    padding: 4px 12px;
    border-radius: 4px;
}

QLabel#validLabel[valid="true"] {
    background-color: #4caf50;
    color: #ffffff;
}

QLabel#validLabel[valid="false"] {
    background-color: #f44336;
    color: #ffffff;
}

QLabel#validLabel[valid="unknown"] {
    background-color: #ff9800;
    color: #ffffff;
}

QTextEdit {
    background-color: #ffffff;
    color: #333333;
    border: 1px solid #cccccc;
    border-radius: 4px;
}

QTabWidget::pane {
    border: 1px solid #cccccc;
    border-radius: 4px;
}

QTabBar::tab {
    background-color: #f0f0f0;
    color: #666666;
    padding: 8px 20px;
    border: 1px solid #cccccc;
    border-bottom: none;
    border-top-left-radius: 6px;
    border-top-right-radius: 6px;
}

QTabBar::tab:selected {
    background-color: #ffffff;
    color: #1565c0;
    border-bottom: 2px solid #1565c0;
}

QTabBar::tab:hover:!selected {
    background-color: #e8e8e8;
    color: #333333;
}
"""
