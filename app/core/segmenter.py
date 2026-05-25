import cv2
import numpy as np
from app.utils.logger import get_logger

logger = get_logger("Segmenter")


class CharacterSegmenter:
    """车牌字符分割模块

    负责将车牌区域分割为独立字符，为后续 OCR 识别做准备
    """

    MIN_CHAR_WIDTH_RATIO = 0.08
    MAX_CHAR_WIDTH_RATIO = 0.18
    MIN_CHAR_HEIGHT_RATIO = 0.5
    MIN_CHAR_AREA_RATIO = 0.02

    def __init__(self):
        pass

    def segment(self, plate_img):
        """分割车牌字符

        Args:
            plate_img: BGR 格式的车牌图像 (H, W, 3)

        Returns:
            list of numpy arrays: 每个字符的图像列表
        """
        if plate_img is None or plate_img.size == 0:
            return []

        gray = cv2.cvtColor(plate_img, cv2.COLOR_BGR2GRAY)
        binary = self._binarize(gray)
        binary = self._remove_plate_frame(binary)
        char_regions = self._find_char_regions(binary)
        char_regions = self._filter_char_regions(char_regions, plate_img.shape)

        char_images = []
        for (x, y, w, h) in char_regions:
            char_img = plate_img[y:y + h, x:x + w]
            char_img = self._normalize_char(char_img)
            char_images.append(char_img)

        logger.info("分割出 %d 个字符", len(char_images))
        return char_images

    def _binarize(self, gray):
        _, binary = cv2.threshold(
            gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU
        )
        return binary

    def _remove_plate_frame(self, binary):
        h, w = binary.shape[:2]
        border_size = int(min(h, w) * 0.05)
        binary[0:border_size, :] = 0
        binary[-border_size:, :] = 0
        binary[:, 0:border_size] = 0
        binary[:, -border_size:] = 0
        return binary

    def _find_char_regions(self, binary):
        contours, _ = cv2.findContours(
            binary, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE
        )

        regions = []
        for contour in contours:
            x, y, w, h = cv2.boundingRect(contour)
            regions.append((x, y, w, h))
        regions = sorted(regions, key=lambda r: r[0])
        return regions

    def _filter_char_regions(self, regions, img_shape):
        h, w = img_shape[:2]
        total_area = h * w

        filtered = []
        for (x, y, cw, ch) in regions:
            if cw < 10 or ch < 10:
                continue
            aspect = cw / ch if ch > 0 else 0
            if aspect < 0.2 or aspect > 1.5:
                continue
            area_ratio = (cw * ch) / total_area
            if area_ratio < self.MIN_CHAR_AREA_RATIO:
                continue
            if cw < w * self.MIN_CHAR_WIDTH_RATIO or cw > w * self.MAX_CHAR_WIDTH_RATIO:
                continue
            if ch < h * self.MIN_CHAR_HEIGHT_RATIO:
                continue
            filtered.append((x, y, cw, ch))
        return filtered

    def _normalize_char(self, char_img, target_size=(64, 64)):
        if char_img is None or char_img.size == 0:
            return np.zeros(target_size, dtype=np.uint8)

        h, w = char_img.shape[:2]
        scale = min(target_size[0] / max(h, w))
        new_w = int(w * scale)
        new_h = int(h * scale)
        resized = cv2.resize(
            char_img, (new_w, new_h), interpolation=cv2.INTER_CUBIC
        )

        canvas = np.zeros((target_size[0], target_size[1], 3), dtype=np.uint8)
        offset_x = (target_size[0] - new_w) // 2
        offset_y = (target_size[1] - new_h) // 2
        canvas[offset_y:offset_y + new_h, offset_x:offset_x + new_w] = resized
        return canvas

    def draw_char_boxes(self, plate_img, char_images):
        """在车牌图像上绘制字符分割框

        Args:
            plate_img: 原始车牌图像
            char_images: 字符图像列表

        Returns:
            标注后的图像
        """
        annotated = plate_img.copy()
        h, w = plate_img.shape[:2]

        gray = cv2.cvtColor(plate_img, cv2.COLOR_BGR2GRAY)
        binary = self._binarize(gray)
        binary = self._remove_plate_frame(binary)
        regions = self._find_char_regions(binary)
        regions = self._filter_char_regions(regions, plate_img.shape)

        for (x, y, cw, ch) in regions:
            cv2.rectangle(annotated, (x, y), (x + cw, y + ch), (0, 255, 0), 2)

        return annotated

    def get_visualization(self, plate_img, char_images):
        """生成字符分割的可视化结果

        Args:
            plate_img: 原始车牌图像
            char_images: 字符图像列表

        Returns:
            可视化图像
        """
        if plate_img is None or plate_img.size == 0:
            return np.zeros((200, 400, 3), dtype=np.uint8)
        annotated = self.draw_char_boxes(plate_img, char_images)

        if char_images:
            char_h = 64
            char_w = 64
            total_w = len(char_images) * (char_w + 20)
            char_display = np.ones((char_h + 20, total_w, 3), dtype=np.uint8) * 255
            for idx, char_img in enumerate(char_images):
                if char_img.shape[:2] != (char_h, char_w):
                    char_img = cv2.resize(char_img, (char_w, char_h))
                x_offset = idx * char_w + 10
                char_display[10:10 + char_h, x_offset:x_offset + char_w] = char_img

            combined = np.vstack([annotated, char_display])
            return combined
        return annotated
