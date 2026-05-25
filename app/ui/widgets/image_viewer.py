import cv2
import numpy as np
from PySide6.QtWidgets import QWidget, QLabel, QVBoxLayout, QHBoxLayout, QFrame, QSizePolicy
from PySide6.QtCore import Qt, QSize, Signal
from PySide6.QtGui import QImage, QPixmap, QPainter, QColor, QPen, QFont, QResizeEvent


class ImageViewer(QFrame):
    """图像查看器组件

    支持显示 OpenCV 图像、绘制检测框、自适应缩放
    """

    image_clicked = Signal(int, int)

    def __init__(self, title="", parent=None):
        super().__init__(parent)
        self.setObjectName("imageFrame")
        self.setMinimumSize(400, 300)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)

        self._image = None
        self._pixmap = None
        self._detections = []
        self._title = title

        layout = QVBoxLayout(self)
        layout.setContentsMargins(4, 4, 4, 4)

        if title:
            self._title_label = QLabel(title)
            self._title_label.setObjectName("sectionLabel")
            self._title_label.setAlignment(Qt.AlignCenter)
            layout.addWidget(self._title_label)

        self._image_label = QLabel("请导入图片")
        self._image_label.setAlignment(Qt.AlignCenter)
        self._image_label.setMinimumSize(380, 260)
        self._image_label.setStyleSheet(
            "QLabel { color: #888; font-size: 14px; }"
        )
        layout.addWidget(self._image_label)

        self.setStyleSheet("""
            QFrame#imageFrame {
                background-color: #181825;
                border: 2px dashed #45475a;
                border-radius: 8px;
            }
        """)

    def set_image(self, image):
        """设置 OpenCV 图像 (BGR 格式)"""
        if image is None or image.size == 0:
            self._image = None
            self._pixmap = None
            self._image_label.setText("无图像")
            self._image_label.setPixmap(QPixmap())
            return

        self._image = image.copy()
        self._update_display()

    def set_image_from_path(self, path):
        """从文件路径加载图像"""
        image = cv2.imdecode(
            np.fromfile(path, dtype=np.uint8), cv2.IMREAD_COLOR
        )
        if image is not None:
            self.set_image(image)
        else:
            self._image = None
            self._pixmap = None
            self._image_label.setText(f"无法加载: {path}")

    def set_detections(self, detections):
        """设置检测结果列表

        Args:
            detections: list of dict, 每个 dict 包含:
                bbox: [x1, y1, x2, y2]
                confidence: float
                plate_type: str
                plate_type_name: str
                plate_number: str (可选)
        """
        self._detections = detections or []
        self._update_display()

    def clear(self):
        """清空显示"""
        self._image = None
        self._pixmap = None
        self._detections = []
        self._image_label.setText("请导入图片")
        self._image_label.setPixmap(QPixmap())

    def _update_display(self):
        if self._image is None:
            return

        display_img = self._image.copy()

        for det in self._detections:
            bbox = det.get("bbox", [])
            if len(bbox) == 4:
                x1, y1, x2, y2 = bbox
                color = self._get_type_color(det.get("plate_type", "unknown"))
                cv2.rectangle(display_img, (x1, y1), (x2, y2), color, 3)

                label = det.get("plate_type_name", "")
                if det.get("plate_number"):
                    label = f"{det['plate_number']} ({det['plate_type_name']})"
                conf = det.get("confidence", 0)
                label = f"{label} {conf:.2f}"

                (tw, th), _ = cv2.getTextSize(
                    label, cv2.FONT_HERSHEY_SIMPLEX, 0.6, 2
                )
                cv2.rectangle(
                    display_img,
                    (x1, y1 - th - 10),
                    (x1 + tw + 6, y1),
                    color,
                    -1,
                )
                cv2.putText(
                    display_img,
                    label,
                    (x1 + 3, y1 - 5),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.6,
                    (255, 255, 255),
                    2,
                )

        rgb_image = cv2.cvtColor(display_img, cv2.COLOR_BGR2RGB)
        h, w, ch = rgb_image.shape
        bytes_per_line = ch * w
        qt_image = QImage(
            rgb_image.data, w, h, bytes_per_line, QImage.Format_RGB888
        )
        self._pixmap = QPixmap.fromImage(qt_image)

        scaled = self._pixmap.scaled(
            self._image_label.size(),
            Qt.KeepAspectRatio,
            Qt.SmoothTransformation,
        )
        self._image_label.setPixmap(scaled)
        self._image_label.setText("")

    def _get_type_color(self, plate_type):
        colors = {
            "blue_plate": (255, 0, 0),
            "green_plate": (0, 255, 0),
            "yellow_plate": (0, 255, 255),
            "new_energy": (0, 200, 0),
            "unknown": (128, 128, 128),
        }
        return colors.get(plate_type, (0, 255, 0))

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if self._pixmap:
            scaled = self._pixmap.scaled(
                self._image_label.size(),
                Qt.KeepAspectRatio,
                Qt.SmoothTransformation,
            )
            self._image_label.setPixmap(scaled)

    def mousePressEvent(self, event):
        if self._pixmap and event.button() == Qt.LeftButton:
            pos = event.position()
            label_size = self._image_label.size()
            pix_size = self._pixmap.size()

            scale_x = pix_size.width() / label_size.width()
            scale_y = pix_size.height() / label_size.height()
            scale = max(scale_x, scale_y)

            offset_x = (label_size.width() - pix_size.width() / scale) / 2
            offset_y = (label_size.height() - pix_size.height() / scale) / 2

            img_x = int((pos.x() - offset_x) * scale)
            img_y = int((pos.y() - offset_y) * scale)

            if 0 <= img_x < pix_size.width() and 0 <= img_y < pix_size.height():
                self.image_clicked.emit(img_x, img_y)

        super().mousePressEvent(event)
