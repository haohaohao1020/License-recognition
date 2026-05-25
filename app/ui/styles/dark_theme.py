DARK_QSS = """
QMainWindow {
    background-color: #1e1e2e;
}

QWidget {
    background-color: #1e1e2e;
    color: #cdd6f4;
    font-family: "Microsoft YaHei", "SimHei", sans-serif;
    font-size: 13px;
}

QLabel {
    color: #cdd6f4;
    background-color: transparent;
}

QLabel#titleLabel {
    font-size: 20px;
    font-weight: bold;
    color: #89b4fa;
    padding: 10px;
}

QLabel#sectionLabel {
    font-size: 14px;
    font-weight: bold;
    color: #a6adc8;
    padding: 5px;
}

QLabel#statusLabel {
    color: #a6adc8;
    padding: 5px;
}

QPushButton {
    background-color: #45475a;
    color: #cdd6f4;
    border: 1px solid #585b70;
    border-radius: 6px;
    padding: 8px 16px;
    min-width: 80px;
    min-height: 20px;
}

QPushButton:hover {
    background-color: #585b70;
    border: 1px solid #89b4fa;
}

QPushButton:pressed {
    background-color: #313244;
}

QPushButton:disabled {
    background-color: #313244;
    color: #6c7086;
    border: 1px solid #45475a;
}

QPushButton#primaryButton {
    background-color: #89b4fa;
    color: #1e1e2e;
    border: 1px solid #89b4fa;
    font-weight: bold;
}

QPushButton#primaryButton:hover {
    background-color: #b4befe;
    border: 1px solid #b4befe;
}

QPushButton#dangerButton {
    background-color: #f38ba8;
    color: #1e1e2e;
    border: 1px solid #f38ba8;
    font-weight: bold;
}

QPushButton#dangerButton:hover {
    background-color: #eba0ac;
    border: 1px solid #eba0ac;
}

QPushButton#successButton {
    background-color: #a6e3a1;
    color: #1e1e2e;
    border: 1px solid #a6e3a1;
    font-weight: bold;
}

QPushButton#successButton:hover {
    background-color: #94e2d5;
    border: 1px solid #94e2d5;
}

QLineEdit {
    background-color: #313244;
    color: #cdd6f4;
    border: 1px solid #45475a;
    border-radius: 4px;
    padding: 6px 10px;
    selection-background-color: #89b4fa;
}

QLineEdit:focus {
    border: 1px solid #89b4fa;
}

QComboBox {
    background-color: #313244;
    color: #cdd6f4;
    border: 1px solid #45475a;
    border-radius: 4px;
    padding: 6px 10px;
}

QComboBox:hover {
    border: 1px solid #89b4fa;
}

QComboBox::drop-down {
    border: none;
    width: 20px;
}

QComboBox QAbstractItemView {
    background-color: #313244;
    color: #cdd6f4;
    border: 1px solid #45475a;
    selection-background-color: #89b4fa;
    selection-color: #1e1e2e;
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

QTableWidget::item {
    padding: 6px;
}

QTableWidget::item:selected {
    background-color: #89b4fa;
    color: #1e1e2e;
}

QProgressBar {
    background-color: #313244;
    border: 1px solid #45475a;
    border-radius: 4px;
    text-align: center;
    color: #cdd6f4;
}

QProgressBar::chunk {
    background-color: #89b4fa;
    border-radius: 3px;
}

QScrollBar:vertical {
    background-color: #1e1e2e;
    width: 12px;
    margin: 0;
}

QScrollBar::handle:vertical {
    background-color: #45475a;
    border-radius: 6px;
    min-height: 30px;
}

QScrollBar::handle:vertical:hover {
    background-color: #585b70;
}

QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
    height: 0;
}

QScrollBar:horizontal {
    background-color: #1e1e2e;
    height: 12px;
    margin: 0;
}

QScrollBar::handle:horizontal {
    background-color: #45475a;
    border-radius: 6px;
    min-width: 30px;
}

QScrollBar::handle:horizontal:hover {
    background-color: #585b70;
}

QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {
    width: 0;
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

QToolTip {
    background-color: #313244;
    color: #cdd6f4;
    border: 1px solid #45475a;
    padding: 6px;
    border-radius: 4px;
}

QStatusBar {
    background-color: #181825;
    color: #a6adc8;
    border-top: 1px solid #45475a;
}

QStatusBar::item {
    border: none;
}

QMenuBar {
    background-color: #181825;
    color: #cdd6f4;
    border-bottom: 1px solid #45475a;
}

QMenuBar::item {
    padding: 8px 16px;
}

QMenuBar::item:selected {
    background-color: #45475a;
}

QMenu {
    background-color: #313244;
    color: #cdd6f4;
    border: 1px solid #45475a;
}

QMenu::item {
    padding: 8px 24px;
}

QMenu::item:selected {
    background-color: #45475a;
}

QFrame#imageFrame {
    background-color: #181825;
    border: 2px dashed #45475a;
    border-radius: 8px;
}

QFrame#resultFrame {
    background-color: #181825;
    border: 1px solid #45475a;
    border-radius: 8px;
}

QFrame#controlFrame {
    background-color: #181825;
    border: 1px solid #45475a;
    border-radius: 8px;
}

QLabel#plateNumberLabel {
    font-size: 28px;
    font-weight: bold;
    color: #89b4fa;
    padding: 10px;
    background-color: #313244;
    border-radius: 8px;
    border: 2px solid #89b4fa;
}

QLabel#plateTypeLabel {
    font-size: 14px;
    color: #a6e3a1;
    font-weight: bold;
}

QLabel#confidenceLabel {
    font-size: 14px;
    color: #fab387;
    font-weight: bold;
}

QLabel#validLabel {
    font-size: 14px;
    font-weight: bold;
    padding: 4px 12px;
    border-radius: 4px;
}

QLabel#validLabel[valid="true"] {
    background-color: #a6e3a1;
    color: #1e1e2e;
}

QLabel#validLabel[valid="false"] {
    background-color: #f38ba8;
    color: #1e1e2e;
}

QLabel#validLabel[valid="unknown"] {
    background-color: #fab387;
    color: #1e1e2e;
}

QTextEdit {
    background-color: #313244;
    color: #cdd6f4;
    border: 1px solid #45475a;
    border-radius: 4px;
}

QTabWidget::pane {
    border: 1px solid #45475a;
    border-radius: 4px;
}

QTabBar::tab {
    background-color: #313244;
    color: #a6adc8;
    padding: 8px 20px;
    border: 1px solid #45475a;
    border-bottom: none;
    border-top-left-radius: 6px;
    border-top-right-radius: 6px;
}

QTabBar::tab:selected {
    background-color: #1e1e2e;
    color: #89b4fa;
    border-bottom: 2px solid #89b4fa;
}

QTabBar::tab:hover:!selected {
    background-color: #45475a;
    color: #cdd6f4;
}
"""
