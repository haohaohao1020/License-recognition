import cv2
import numpy as np
from app.utils.logger import get_logger

logger = get_logger("Preprocessor")


class ImagePreprocessor:
    """图像预处理模块：灰度化、降噪、边缘检测、倾斜矫正、二值化等

    Args:
        config: 预处理配置字典
    """

    PLATE_COLOR_RANGES = {
        "blue": {"lower": np.array([100, 80, 80]), "upper": np.array([130, 255, 255])},
        "green": {"lower": np.array([35, 80, 80]), "upper": np.array([85, 255, 255])},
        "yellow": {"lower": np.array([20, 80, 80]), "upper": np.array([35, 255, 255])},
        "green_gradient": {"lower": np.array([35, 80, 80]), "upper": np.array([85, 255, 255])},
    }

    def __init__(self, config=None):
        self.config = config or {}
        self.gaussian_kernel = self.config.get("gaussian_kernel", 5)
        self.edge_low = self.config.get("edge_low_threshold", 50)
        self.edge_high = self.config.get("edge_high_threshold", 150)
        self.morph_kernel = self.config.get("morph_kernel_size", 3)

    def preprocess(self, image):
        if image is None or image.size == 0:
            return image
        if len(image.shape) == 3:
            gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        else:
            gray = image
        gray = self.denoise(gray)
        return gray

    def denoise(self, image):
        kernel_size = self.gaussian_kernel
        if kernel_size % 2 == 0:
            kernel_size += 1
        return cv2.GaussianBlur(image, (kernel_size, kernel_size), 0)

    def adjust_brightness_contrast(self, image, brightness=0, contrast=1.0):
        """亮度对比度调节

        brightness: -100 ~ 100
        contrast: 0.5 ~ 2.0
        """
        if image is None or image.size == 0:
            return image
        adjusted = np.clip(contrast * image.astype(np.float32) + brightness, 0, 255).astype(np.uint8)
        return adjusted

    def detect_edges(self, gray):
        edges = cv2.Canny(gray, self.edge_low, self.edge_high)
        return edges

    def binarize(self, gray, method="otsu"):
        if method == "otsu":
            _, binary = cv2.threshold(
                gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
        elif method == "adaptive":
            binary = cv2.adaptiveThreshold(
                gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, 11, 2
            )
        else:
            _, binary = cv2.threshold(gray, 127, 255, cv2.THRESH_BINARY)
        return binary

    def deskew(self, image):
        coords = np.column_stack(np.where(image > 0))
        if len(coords) < 10:
            return image
        angle = cv2.minAreaRect(coords)[-1]
        if angle < -45:
            angle = -(90 + angle)
        else:
            angle = -angle
        (h, w) = image.shape[:2]
        center = (w // 2, h // 2)
        M = cv2.getRotationMatrix2D(center, angle, 1.0)
        rotated = cv2.warpAffine(
            image, M, (w, h),
            flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE
        )
        return rotated

    def correct_tilt(self, image):
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY) if len(image.shape) == 3 else image
        edges = self.detect_edges(gray)
        lines = cv2.HoughLinesP(
            edges, 1, np.pi / 180, threshold=100,
            minLineLength=100, maxLineGap=10
        )
        if lines is None or len(lines) == 0:
            return image
        angles = []
        for line in lines:
            x1, y1, x2, y2 = line[0]
            angle = np.arctan2(y2 - y1, x2 - x1) * 180 / np.pi
            if abs(angle) < 45:
                angles.append(angle)
        if not angles:
            return image
        median_angle = np.median(angles)
        (h, w) = image.shape[:2]
        center = (w // 2, h // 2)
        M = cv2.getRotationMatrix2D(center, median_angle, 1.0)
        corrected = cv2.warpAffine(
            image, M, (w, h),
            flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE
        )
        return corrected

    def remove_noise_morphology(self, binary):
        kernel = cv2.getStructuringElement(
            cv2.MORPH_RECT, (self.morph_kernel, self.morph_kernel)
        )
        cleaned = cv2.morphologyEx(binary, cv2.MORPH_OPEN, kernel)
        cleaned = cv2.morphologyEx(cleaned, cv2.MORPH_CLOSE, kernel)
        return cleaned

    def remove_watermark(self, image):
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY) if len(image.shape) == 3 else image
        _, mask = cv2.threshold(gray, 200, 255, cv2.THRESH_BINARY)
        result = cv2.inpaint(image, mask, 3, cv2.INPAINT_TELEA)
        return result

    def enhance_plate(self, plate_img):
        if plate_img is None or plate_img.size == 0:
            return plate_img
        lab = cv2.cvtColor(plate_img, cv2.COLOR_BGR2LAB)
        l, a, b = cv2.split(lab)
        clahe = cv2.createCLAHE(clipLimit=3.0, tileGridSize=(8, 8))
        l = clahe.apply(l)
        enhanced = cv2.merge([l, a, b])
        enhanced = cv2.cvtColor(enhanced, cv2.COLOR_LAB2BGR)
        return enhanced

    def detect_plate_color(self, plate_img):
        """检测车牌颜色类型

        Returns:
            str: "blue", "green", "yellow", "green_gradient", "unknown"
        """
        if plate_img is None or plate_img.size == 0:
            return "unknown"
        hsv = cv2.cvtColor(plate_img, cv2.COLOR_BGR2HSV)
        color_scores = {}
        for color_name, color_range in self.PLATE_COLOR_RANGES.items():
            mask = cv2.inRange(hsv, color_range["lower"], color_range["upper"])
            score = np.sum(mask > 0) / (mask.shape[0] * mask.shape[1])
            color_scores[color_name] = score
        best_color = max(color_scores, key=color_scores.get)
        if color_scores[best_color] < 0.1:
            return "unknown"
        return best_color

    def full_preprocess_pipeline(self, image):
        if image is None or image.size == 0:
            return None
        corrected = self.correct_tilt(image)
        gray = cv2.cvtColor(corrected, cv2.COLOR_BGR2GRAY)
        denoised = self.denoise(gray)
        binary = self.binarize(denoised, method="otsu")
        cleaned = self.remove_noise_morphology(binary)
        return {
            "original": image,
            "corrected": corrected,
            "gray": gray,
            "denoised": denoised,
            "binary": cleaned,
        }
