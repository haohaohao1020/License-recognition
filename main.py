import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from PySide6.QtWidgets import QApplication
from PySide6.QtCore import Qt
from PySide6.QtGui import QFont, QIcon

from app.ui.main_window import MainWindow
from app.utils.logger import setup_logger
from app.utils.config import load_config


def main():
    config = load_config()
    logger = setup_logger(config.get("log_level", "INFO"))

    QApplication.setAttribute(Qt.AA_EnableHighDpiScaling, True)
    QApplication.setAttribute(Qt.AA_UseHighDpiPixmaps, True)

    app = QApplication(sys.argv)
    app.setApplicationName("车牌识别系统")
    app.setOrganizationName("License Recognition")

    font = QFont("Microsoft YaHei", 10)
    app.setFont(font)

    window = MainWindow(config, logger)
    window.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
