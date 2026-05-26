import os
import cv2
import numpy as np
from app.utils.logger import get_logger

logger = get_logger("Detector")


class PlateDetector:
    """基于 YOLOv8 的车牌检测器

    Args:
        model_path: YOLOv8 模型权重文件路径
        conf_threshold: 置信度阈值
        iou_threshold: IoU 阈值
    """

    PLATE_TYPES = {
        0: "blue_plate",
        1: "green_plate",
        2: "yellow_plate",
        3: "new_energy",
    }

    PLATE_TYPE_NAMES = {
        "blue_plate": "蓝牌",
        "green_plate": "绿牌",
        "yellow_plate": "黄牌",
        "new_energy": "新能源车牌",
        "unknown": "未知类型",
    }

    def __init__(self, model_path=None, conf_threshold=0.5, iou_threshold=0.45, max_detected_plates=10):
        self.model_path = model_path
        self.model = None
        self.conf_threshold = conf_threshold
        self.iou_threshold = iou_threshold
        self.max_detected_plates = max_detected_plates
        self._load_model()

    def _load_model(self):
        try:
            from ultralytics import YOLO
            if self.model_path and os.path.exists(self.model_path):
                self.model = YOLO(self.model_path)
                logger.info(f"YOLOv8 模型加载成功: %s", self.model_path)
            else:
                logger.warning(
                    "未找到车牌检测模型文件: %s，将使用无模型降级模式", self.model_path
                )
                self.model = None
        except ImportError:
            logger.warning("ultralytics 未安装，车牌检测将使用 OpenCV 传统方法")
            self.model = None
        except Exception as e:
            logger.error("模型加载失败: %s", str(e))
            self.model = None

    def detect(self, image):
        """检测图像中的车牌

        Args:
            image: BGR 格式的图像 (H, W, 3) numpy 数组

        Returns:
            list of dict: 每个字典包含 keys: bbox, confidence, plate_type, plate_type_name
        """
        if image is None or image.size == 0:
            return []

        if self.model is not None:
            detections = self._detect_yolo(image)
            if detections:
                return detections
            logger.info("YOLOv8 未检测到车牌，尝试传统方法...")

        return self._detect_traditional(image)

    def _detect_yolo(self, image):
        try:
            results = self.model(
                image,
                conf=self.conf_threshold,
                iou=self.iou_threshold,
                verbose=False,
            )
            detections = []
            for result in results:
                if result.boxes is not None:
                    boxes = result.boxes
                    for i in range(min(len(boxes), self.max_detected_plates)):
                        box = boxes.xyxy[i].cpu().numpy().astype(int)
                        x1, y1, x2, y2 = box.tolist()
                        confidence = float(boxes.conf[i].cpu().numpy())
                        cls_id = int(boxes.cls[i].cpu().numpy())
                        plate_type = self.PLATE_TYPES.get(cls_id, "unknown")
                        detections.append({
                            "bbox": [x1, y1, x2, y2],
                            "confidence": confidence,
                            "plate_type": plate_type,
                            "plate_type_name": self.PLATE_TYPE_NAMES.get(plate_type, "未知类型"),
                        })
            logger.info(f"YOLO检测到 %d 个车牌", len(detections))
            return detections
        except Exception as e:
            logger.error("YOLO检测失败: %s", str(e))
            return []

    def _detect_traditional(self, image):
        logger.info("使用传统方法检测...")

        hsv = cv2.cvtColor(image, cv2.COLOR_BGR2HSV)
        lower_blue = np.array([100, 80, 80])
        upper_blue = np.array([130, 255, 255])
        mask = cv2.inRange(hsv, lower_blue, upper_blue)

        kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (15, 5))
        mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel)
        mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel)

        contours, _ = cv2.findContours(
            mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE
        )

        detections = []
        for contour in contours:
            x, y, w, h = cv2.boundingRect(contour)
            aspect_ratio = w / h if h > 0 else 0
            area = w * h
            if 2.0 < aspect_ratio < 6.0 and area > 500:
                detections.append({
                    "bbox": [x, y, x + w, y + h],
                    "confidence": 0.6,
                    "plate_type": "blue_plate",
                    "plate_type_name": "蓝牌",
                })

        if not detections:
            gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
            edges = cv2.Canny(gray, 50, 150)
            contours, _ = cv2.findContours(
                edges, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE
            )
            for contour in contours:
                x, y, w, h = cv2.boundingRect(contour)
                aspect_ratio = w / h if h > 0 else 0
                area = w * h
                if 2.0 < aspect_ratio < 6.0 and area > 500:
                    detections.append({
                        "bbox": [x, y, x + w, y + h],
                        "confidence": 0.5,
                        "plate_type": "unknown",
                        "plate_type_name": "未知类型",
                    })

        detections = sorted(detections, key=lambda d: d["confidence"], reverse=True)
        return detections[:self.max_detected_plates]

    def crop_plate(self, image, bbox, padding=5):
        x1, y1, x2, y2 = bbox
        h, w = image.shape[:2]
        x1 = max(0, x1 - padding)
        y1 = max(0, y1 - padding)
        x2 = min(w, x2 + padding)
        y2 = min(h, y2 + padding)
        return image[y1:y2, x1:x2]

    def draw_detections(self, image, detections):
        annotated = image.copy()
        colors = {
            "blue_plate": (255, 0, 0),
            "green_plate": (0, 255, 0),
            "yellow_plate": (0, 255, 255),
            "new_energy": (0, 200, 0),
            "unknown": (128, 128, 128),
        }
        for det in detections:
            x1, y1, y2 = det["bbox"]
            color = colors.get(det["plate_type"], (0, 255, 0))
            cv2.rectangle(annotated, (x1, y1), (x2, y2), color, 3)
            label = f"{det['plate_type_name']} {det['confidence']:.2f}"
            (tw, th), _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.6, 2)
            cv2.rectangle(
                annotated, (x1, y1 - th - 10), (x1 + tw + 6, y1), color, -1
            )
            cv2.putText(
                annotated,
                label,
                (x1 + 3, y1 - 5),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.6,
                (255, 255, 255),
                2,
            )
        return annotated
