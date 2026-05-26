import os
import sys
import traceback
import numpy as np
from datetime import datetime
from pathlib import Path

from PySide6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QFileDialog, QMessageBox, QStatusBar, QToolBar, QMenuBar, QMenu,
    QSplitter, QTabWidget, QFrame, QProgressBar, QApplication,
)
from PySide6.QtCore import Qt, QSize, QThread, Signal, QTimer
from PySide6.QtGui import QAction, QIcon, QFont, QKeySequence

import cv2

from app.ui.widgets.image_viewer import ImageViewer
from app.ui.widgets.result_panel import ResultPanel
from app.ui.widgets.record_table import RecordTable
from app.ui.styles.dark_theme import DARK_QSS
from app.ui.styles.light_theme import LIGHT_QSS
from app.core.preprocessor import ImagePreprocessor
from app.core.detector import PlateDetector
from app.core.segmenter import CharacterSegmenter
from app.core.recognizer import PlateRecognizer
from app.core.validator import PlateValidator
from app.storage.database import DatabaseManager
from app.storage.exporter import DataExporter
from app.utils.config import load_config, save_config
from app.utils.logger import get_logger

logger = get_logger("MainWindow")


class RecognitionWorker(QThread):
    """识别处理工作线程

    在后台执行图像预处理、车牌检测、字符识别流程
    """

    progress_updated = Signal(int, str)
    result_ready = Signal(dict)
    error_occurred = Signal(str)
    finished = Signal()

    def __init__(self, image, image_path, preprocessor, detector, segmenter, recognizer, validator):
        super().__init__()
        self._image = image
        self._image_path = image_path
        self._preprocessor = preprocessor
        self._detector = detector
        self._segmenter = segmenter
        self._recognizer = recognizer
        self._validator = validator

    def run(self):
        try:
            self.progress_updated.emit(10, "正在预处理...")
            preprocessed = self._preprocessor.full_preprocess_pipeline(self._image)
            if preprocessed is None:
                self.error_occurred.emit("图像预处理失败")
                return

            self.progress_updated.emit(30, "正在检测车牌...")
            detections = self._detector.detect(self._image)

            if not detections:
                self.progress_updated.emit(50, "使用传统方法检测...")
                detections = self._detector._detect_traditional(self._image)

            if not detections:
                self.progress_updated.emit(100, "未检测到车牌")
                self.result_ready.emit({
                    "success": False,
                    "message": "未检测到车牌",
                    "detections": [],
                    "plate_number": "",
                    "confidence": 0.0,
                    "plate_type": "unknown",
                    "plate_type_name": "未知",
                    "is_valid": False,
                    "image_path": self._image_path,
                    "recognized_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                })
                return

            results = []
            best_result = None
            best_conf = 0

            for idx, det in enumerate(detections):
                self.progress_updated.emit(
                    50 + int(40 * (idx + 1) / len(detections)),
                    f"识别车牌 {idx + 1}/{len(detections)}..."
                )

                plate_img = self._detector.crop_plate(self._image, det["bbox"])
                if plate_img is None or plate_img.size == 0:
                    continue

                enhanced = self._preprocessor.enhance_plate(plate_img)

                rec_result = self._recognizer.recognize(enhanced, det.get("plate_type", "blue_plate"))

                plate_number = rec_result.get("plate_number", "")
                confidence = rec_result.get("confidence", 0)
                is_valid = rec_result.get("is_valid", False)

                result = {
                    "success": True,
                    "message": "识别成功" if plate_number else "未能识别出车牌号码",
                    "detections": detections,
                    "plate_number": plate_number,
                    "confidence": confidence,
                    "plate_type": det.get("plate_type", "unknown"),
                    "plate_type_name": det.get("plate_type_name", "未知类型"),
                    "is_valid": is_valid,
                    "char_details": rec_result.get("char_details", []),
                    "raw_text": rec_result.get("raw_text", ""),
                    "bbox": det["bbox"],
                    "image_path": self._image_path,
                    "recognized_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                    "plate_image": cv2.imencode(".png", enhanced)[1].tobytes(),
                }

                if confidence > best_conf:
                    best_conf = confidence
                    best_result = result

            if best_result is None:
                best_result = {
                    "success": False,
                    "message": "车牌识别失败",
                    "detections": detections,
                    "plate_number": "",
                    "confidence": 0.0,
                    "plate_type": "unknown",
                    "plate_type_name": "未知",
                    "is_valid": False,
                    "image_path": self._image_path,
                    "recognized_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                }

            self.progress_updated.emit(100, "识别完成")
            self.result_ready.emit(best_result)

        except Exception as e:
            logger.error("识别处理异常: %s\n%s", str(e), traceback.format_exc())
            self.error_occurred.emit(f"识别失败: {str(e)}")
        finally:
            self.finished.emit()


class BatchRecognitionWorker(QThread):
    """批量识别工作线程"""

    progress_updated = Signal(int, int, str)
    single_result = Signal(dict)
    batch_finished = Signal(list)
    error_occurred = Signal(str)

    def __init__(self, image_paths, preprocessor, detector, segmenter, recognizer, validator):
        super().__init__()
        self._image_paths = image_paths
        self._preprocessor = preprocessor
        self._detector = detector
        self._segmenter = segmenter
        self._recognizer = recognizer
        self._validator = validator

    def run(self):
        results = []
        total = len(self._image_paths)

        for idx, img_path in enumerate(self._image_paths):
            try:
                self.progress_updated.emit(
                    idx + 1, total,
                    f"正在识别 ({idx + 1}/{total}): {os.path.basename(img_path)}"
                )

                image = cv2.imdecode(
                    np.fromfile(img_path, dtype=np.uint8), cv2.IMREAD_COLOR
                )
                if image is None:
                    logger.warning("无法加载图片: %s", img_path)
                    continue

                detections = self._detector.detect(image)
                if not detections:
                    continue

                best_result = None
                best_conf = 0

                for det in detections:
                    plate_img = self._detector.crop_plate(image, det["bbox"])
                    if plate_img is None or plate_img.size == 0:
                        continue

                    enhanced = self._preprocessor.enhance_plate(plate_img)
                    rec_result = self._recognizer.recognize(enhanced, det.get("plate_type", "blue_plate"))

                    plate_number = rec_result.get("plate_number", "")
                    confidence = rec_result.get("confidence", 0)

                    if not plate_number:
                        logger.warning(
                            "车牌检测成功但OCR识别失败，使用检测置信度作为参考 (检测置信度: %.2f)",
                            det.get("confidence", 0)
                        )
                        confidence = det.get("confidence", 0.5)

                    if confidence > best_conf:
                        best_conf = confidence
                        best_result = {
                            "plate_number": plate_number,
                            "confidence": confidence,
                            "plate_type": det.get("plate_type", "unknown"),
                            "plate_type_name": det.get("plate_type_name", "未知类型"),
                            "is_valid": rec_result.get("is_valid", False),
                            "image_path": img_path,
                            "recognized_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                            "plate_image": cv2.imencode(".png", enhanced)[1].tobytes(),
                        }

                if best_result is not None:
                    if not best_result["plate_number"]:
                        best_result["plate_number"] = f"未识别({os.path.basename(img_path)})"
                        best_result["is_valid"] = False
                    results.append(best_result)
                    self.single_result.emit(best_result)

            except Exception as e:
                logger.error("批量识别出错 (%s): %s", img_path, str(e))

        self.batch_finished.emit(results)


class MainWindow(QMainWindow):
    """主窗口

    整合所有功能模块，提供完整的交互界面
    """

    SUPPORTED_FORMATS = "图片文件 (*.jpg *.jpeg *.png *.bmp *.tiff *.tif)"

    def __init__(self, config, logger, parent=None):
        super().__init__(parent)
        self._config = config
        self._logger = logger
        self._current_image = None
        self._current_image_path = None
        self._current_result = None
        self._recognition_worker = None
        self._batch_worker = None

        self._init_modules()
        self._init_ui()
        self._init_menu()
        self._init_toolbar()
        self._apply_theme()
        self._load_records()

        self._logger.info("主窗口初始化完成")

    def _init_modules(self):
        """初始化核心模块"""
        self._preprocessor = ImagePreprocessor(
            self._config.get("preprocessing", {})
        )
        self._detector = PlateDetector(
            model_path=self._config.get("models", {}).get("yolo_model_path"),
            conf_threshold=self._config.get("detection", {}).get("conf_threshold", 0.5),
            iou_threshold=self._config.get("detection", {}).get("iou_threshold", 0.45),
            max_detected_plates=self._config.get("detection", {}).get("max_detected_plates", 10),
        )
        self._segmenter = CharacterSegmenter()
        self._recognizer = PlateRecognizer(self._config.get("models", {}))
        self._validator = PlateValidator()
        self._db = DatabaseManager(self._config.get("database_path"))
        self._exporter = DataExporter(self._config.get("export", {}))

    def _init_ui(self):
        """初始化界面"""
        self.setWindowTitle("车牌号码识别系统")
        self.setMinimumSize(1280, 800)
        self.resize(1400, 900)

        central_widget = QWidget()
        self.setCentralWidget(central_widget)

        main_layout = QVBoxLayout(central_widget)
        main_layout.setContentsMargins(10, 10, 10, 10)
        main_layout.setSpacing(10)

        splitter = QSplitter(Qt.Horizontal)

        left_panel = QFrame()
        left_layout = QVBoxLayout(left_panel)
        left_layout.setContentsMargins(5, 5, 5, 5)

        self._original_viewer = ImageViewer("原始图像")
        self._original_viewer.setMinimumHeight(350)
        left_layout.addWidget(self._original_viewer, 1)

        self._result_viewer = ImageViewer("识别结果")
        self._result_viewer.setMinimumHeight(350)
        left_layout.addWidget(self._result_viewer, 1)

        splitter.addWidget(left_panel)

        right_panel = QFrame()
        right_layout = QVBoxLayout(right_panel)
        right_layout.setContentsMargins(5, 5, 5, 5)
        right_layout.setSpacing(10)

        self._result_panel = ResultPanel()
        self._result_panel.edit_requested.connect(self._on_edit_plate_number)
        self._result_panel.save_requested.connect(self._on_save_record)
        right_layout.addWidget(self._result_panel, 1)

        self._record_table = RecordTable()
        self._record_table.record_selected.connect(self._on_record_selected)
        self._record_table.delete_requested.connect(self._on_delete_record)
        self._record_table.batch_delete_requested.connect(self._on_batch_delete)
        self._record_table.export_requested.connect(self._on_export)
        right_layout.addWidget(self._record_table, 2)

        splitter.addWidget(right_panel)
        splitter.setSizes([700, 700])

        main_layout.addWidget(splitter)

        self._status_bar = QStatusBar()
        self.setStatusBar(self._status_bar)
        self._status_label = QLabel("就绪")
        self._status_bar.addWidget(self._status_label)

        self._progress_bar = QProgressBar()
        self._progress_bar.setMaximumWidth(200)
        self._progress_bar.setTextVisible(True)
        self._progress_bar.setRange(0, 100)
        self._progress_bar.setValue(0)
        self._status_bar.addPermanentWidget(self._progress_bar)

    def _init_menu(self):
        """初始化菜单栏"""
        menubar = self.menuBar()

        file_menu = menubar.addMenu("文件(&F)")

        open_action = QAction("打开图片(&O)", self)
        open_action.setShortcut(QKeySequence.Open)
        open_action.triggered.connect(self._on_open_image)
        file_menu.addAction(open_action)

        batch_action = QAction("批量导入文件夹(&B)", self)
        batch_action.setShortcut("Ctrl+Shift+O")
        batch_action.triggered.connect(self._on_batch_import)
        file_menu.addAction(batch_action)

        file_menu.addSeparator()

        export_csv_action = QAction("导出 CSV(&C)", self)
        export_csv_action.triggered.connect(lambda: self._on_export("csv"))
        file_menu.addAction(export_csv_action)

        export_excel_action = QAction("导出 Excel(&E)", self)
        export_excel_action.triggered.connect(lambda: self._on_export("excel"))
        file_menu.addAction(export_excel_action)

        file_menu.addSeparator()

        exit_action = QAction("退出(&Q)", self)
        exit_action.setShortcut(QKeySequence.Quit)
        exit_action.triggered.connect(self.close)
        file_menu.addAction(exit_action)

        process_menu = menubar.addMenu("处理(&P)")

        recognize_action = QAction("开始识别(&R)", self)
        recognize_action.setShortcut("Ctrl+R")
        recognize_action.triggered.connect(self._on_recognize)
        process_menu.addAction(recognize_action)

        clear_action = QAction("清除结果(&L)", self)
        clear_action.triggered.connect(self._clear_results)
        process_menu.addAction(clear_action)

        view_menu = menubar.addMenu("视图(&V)")

        theme_menu = view_menu.addMenu("主题(&T)")

        dark_action = QAction("深色主题", self)
        dark_action.triggered.connect(lambda: self._switch_theme("dark"))
        theme_menu.addAction(dark_action)

        light_action = QAction("浅色主题", self)
        light_action.triggered.connect(lambda: self._switch_theme("light"))
        theme_menu.addAction(light_action)

        help_menu = menubar.addMenu("帮助(&H)")

        about_action = QAction("关于(&A)", self)
        about_action.triggered.connect(self._show_about)
        help_menu.addAction(about_action)

    def _init_toolbar(self):
        """初始化工具栏"""
        toolbar = QToolBar("主工具栏")
        toolbar.setIconSize(QSize(20, 20))
        toolbar.setMovable(False)
        self.addToolBar(toolbar)

        toolbar.addAction("打开图片", self._on_open_image)
        toolbar.addAction("批量导入", self._on_batch_import)
        toolbar.addSeparator()

        toolbar.addAction("开始识别", self._on_recognize)
        toolbar.addSeparator()

        toolbar.addAction("保存记录", self._on_save_record)
        toolbar.addAction("导出 CSV", lambda: self._on_export("csv"))
        toolbar.addAction("导出 Excel", lambda: self._on_export("excel"))

    def _apply_theme(self):
        theme = self._config.get("theme", "dark")
        if theme == "light":
            self.setStyleSheet(LIGHT_QSS)
        else:
            self.setStyleSheet(DARK_QSS)

    def _switch_theme(self, theme):
        self._config["theme"] = theme
        save_config(self._config)
        self._apply_theme()
        self._status_label.setText(f"已切换到{('深色' if theme == 'dark' else '浅色')}主题")

    def _on_open_image(self):
        file_path, _ = QFileDialog.getOpenFileName(
            self, "选择图片文件", "", self.SUPPORTED_FORMATS
        )
        if file_path:
            self._load_image(file_path)

    def _on_batch_import(self):
        dir_path = QFileDialog.getExistingDirectory(
            self, "选择图片文件夹", ""
        )
        if dir_path:
            image_paths = self._find_images_in_dir(dir_path)
            if not image_paths:
                QMessageBox.warning(self, "提示", "所选文件夹中未找到支持的图片文件")
                return

            reply = QMessageBox.question(
                self, "批量识别",
                f"找到 {len(image_paths)} 张图片，是否开始批量识别？",
                QMessageBox.Yes | QMessageBox.No,
            )
            if reply == QMessageBox.Yes:
                self._start_batch_recognition(image_paths)

    def _find_images_in_dir(self, dir_path):
        extensions = {".jpg", ".jpeg", ".png", ".bmp", ".tiff", ".tif"}
        image_paths = []
        for root, _, files in os.walk(dir_path):
            for f in files:
                if Path(f).suffix.lower() in extensions:
                    image_paths.append(os.path.join(root, f))
        return sorted(image_paths)

    def _load_image(self, file_path):
        try:
            image = cv2.imdecode(
                np.fromfile(file_path, dtype=np.uint8), cv2.IMREAD_COLOR
            )
            if image is None:
                QMessageBox.critical(self, "错误", f"无法加载图片: {file_path}")
                return

            self._current_image = image
            self._current_image_path = file_path
            self._original_viewer.set_image(image)
            self._result_viewer.clear()
            self._result_panel.clear_result()
            self._current_result = None

            self._status_label.setText(f"已加载: {file_path}")
            self._logger.info("加载图片: %s", file_path)

        except Exception as e:
            self._logger.error("加载图片失败: %s", str(e))
            QMessageBox.critical(self, "错误", f"加载图片失败: {str(e)}")

    def _on_recognize(self):
        if self._current_image is None:
            QMessageBox.warning(self, "提示", "请先导入图片")
            return

        if self._recognition_worker and self._recognition_worker.isRunning():
            QMessageBox.warning(self, "提示", "识别正在进行中，请稍候...")
            return

        self._recognition_worker = RecognitionWorker(
            self._current_image,
            self._current_image_path,
            self._preprocessor,
            self._detector,
            self._segmenter,
            self._recognizer,
            self._validator,
        )
        self._recognition_worker.progress_updated.connect(self._on_recognition_progress)
        self._recognition_worker.result_ready.connect(self._on_recognition_result)
        self._recognition_worker.error_occurred.connect(self._on_recognition_error)
        self._recognition_worker.start()

    def _on_recognition_progress(self, value, message):
        self._progress_bar.setValue(value)
        self._status_label.setText(message)

    def _on_recognition_result(self, result):
        self._current_result = result

        if result.get("success") and result.get("plate_number"):
            annotated = self._detector.draw_detections(
                self._current_image, result.get("detections", [])
            )
            self._result_viewer.set_image(annotated)
            self._result_viewer.set_detections(result.get("detections", []))

            if not result.get("is_valid"):
                QMessageBox.warning(
                    self, "格式校验",
                    f"识别结果 \"{result['plate_number']}\" 格式不合法，\n请检查或手动修正。"
                )

            dup = self._db.check_duplicate(result["plate_number"])
            if dup:
                QMessageBox.information(
                    self, "重复车牌",
                    f"车牌 \"{result['plate_number']}\" 已识别过 {len(dup)} 次。"
                )
        else:
            self._result_viewer.set_image(self._current_image)

        self._result_panel.set_result(result)
        self._status_label.setText(result.get("message", "识别完成"))
        self._progress_bar.setValue(100)

    def _on_recognition_error(self, error_msg):
        self._progress_bar.setValue(0)
        self._status_label.setText("识别失败")
        QMessageBox.critical(self, "识别失败", error_msg)

    def _start_batch_recognition(self, image_paths):
        if self._batch_worker and self._batch_worker.isRunning():
            QMessageBox.warning(self, "提示", "批量识别正在进行中，请稍候...")
            return

        self._batch_worker = BatchRecognitionWorker(
            image_paths,
            self._preprocessor,
            self._detector,
            self._segmenter,
            self._recognizer,
            self._validator,
        )
        self._batch_worker.progress_updated.connect(self._on_batch_progress)
        self._batch_worker.single_result.connect(self._on_batch_single_result)
        self._batch_worker.batch_finished.connect(self._on_batch_finished)
        self._batch_worker.error_occurred.connect(self._on_recognition_error)
        self._batch_worker.start()

    def _on_batch_progress(self, current, total, message):
        progress = int(current / total * 100)
        self._progress_bar.setValue(progress)
        self._status_label.setText(message)

    def _on_batch_single_result(self, result):
        record_id = self._db.insert_record(result)
        if record_id:
            self._record_table.add_record(result)
        self._load_records()

    def _on_batch_finished(self, results):
        self._progress_bar.setValue(100)
        self._status_label.setText(f"批量识别完成，共识别 {len(results)} 个车牌")
        self._load_records()
        QMessageBox.information(
            self, "批量识别完成",
            f"批量识别完成！\n共处理图片，识别出 {len(results)} 个车牌号码。"
        )

    def _on_edit_plate_number(self, new_number):
        if self._current_result:
            self._current_result["plate_number"] = new_number
            self._current_result["is_valid"] = self._validator.is_valid(
                new_number, self._current_result.get("plate_type", "blue_plate")
            )
            self._result_panel.set_result(self._current_result)
            self._status_label.setText(f"已修正车牌号码为: {new_number}")

    def _on_save_record(self):
        if not self._current_result or not self._current_result.get("plate_number"):
            QMessageBox.warning(self, "提示", "没有可保存的识别结果")
            return

        record_id = self._db.insert_record(self._current_result)
        if record_id:
            self._current_result["id"] = record_id
            self._record_table.add_record(self._current_result)
            self._status_label.setText(
                f"记录已保存 (ID: {record_id}, 车牌: {self._current_result['plate_number']})"
            )
            QMessageBox.information(self, "保存成功", "识别记录已保存到数据库")
        else:
            QMessageBox.critical(self, "保存失败", "记录保存失败，请查看日志")

    def _load_records(self):
        records = self._db.get_records(limit=200)
        self._record_table.set_records(records)
        stats = self._db.get_statistics()
        self._status_label.setText(
            f"共 {stats['total']} 条记录，{stats['unique']} 个不重复车牌"
        )

    def _on_record_selected(self, record_id):
        record = self._db.get_record_by_id(record_id)
        if record:
            self._result_panel.set_result(record)
            image_path = record.get("image_path", "")
            if image_path and os.path.exists(image_path):
                self._load_image(image_path)

    def _on_delete_record(self, record_id):
        if self._db.delete_record(record_id):
            self._load_records()
            self._status_label.setText(f"记录已删除 (ID: {record_id})")

    def _on_batch_delete(self, record_ids):
        if not record_ids:
            if self._db.delete_all_records():
                self._load_records()
                self._status_label.setText("所有记录已清空")
        else:
            if self._db.delete_records(record_ids):
                self._load_records()
                self._status_label.setText(f"已删除 {len(record_ids)} 条记录")

    def _on_export(self, export_type):
        records = self._record_table.get_current_records()
        if not records:
            QMessageBox.warning(self, "提示", "没有可导出的记录")
            return

        try:
            if export_type == "csv":
                file_path, _ = QFileDialog.getSaveFileName(
                    self, "导出 CSV", "", "CSV 文件 (*.csv)"
                )
                if file_path:
                    if not file_path.endswith(".csv"):
                        file_path += ".csv"
                    self._exporter.export_to_csv(records, file_path)
            else:
                file_path, _ = QFileDialog.getSaveFileName(
                    self, "导出 Excel", "", "Excel 文件 (*.xlsx)"
                )
                if file_path:
                    if not file_path.endswith(".xlsx"):
                        file_path += ".xlsx"
                    self._exporter.export_to_excel(records, file_path)

            if file_path:
                self._status_label.setText(f"已导出到: {file_path}")
                QMessageBox.information(self, "导出成功", f"数据已导出到:\n{file_path}")

        except Exception as e:
            self._logger.error("导出失败: %s", str(e))
            QMessageBox.critical(self, "导出失败", str(e))

    def _clear_results(self):
        self._current_image = None
        self._current_image_path = None
        self._current_result = None
        self._original_viewer.clear()
        self._result_viewer.clear()
        self._result_panel.clear_result()
        self._progress_bar.setValue(0)
        self._status_label.setText("已清空")

    def _show_about(self):
        QMessageBox.about(
            self, "关于",
            "<h3>车牌号码识别系统</h3>"
            "<p>专业车载车牌识别桌面工具</p>"
            "<p><b>技术栈:</b> Python + PySide6 + OpenCV + YOLOv8 + PaddleOCR</p>"
            "<p><b>功能:</b> 车牌定位、字符分割、号码识别、记录管理</p>"
            "<hr>"
            "<p>支持本地图片识别、批量图片解析</p>"
            "<p>附带图像预处理、结果校验、数据存档、检索导出功能</p>"
        )

    def closeEvent(self, event):
        try:
            self._db.close()
            if self._recognition_worker and self._recognition_worker.isRunning():
                self._recognition_worker.quit()
                self._recognition_worker.wait()
            if self._batch_worker and self._batch_worker.isRunning():
                self._batch_worker.quit()
                self._batch_worker.wait()
            self._logger.info("程序正常退出")
        except Exception as e:
            self._logger.error("退出时出错: %s", str(e))
        event.accept()
