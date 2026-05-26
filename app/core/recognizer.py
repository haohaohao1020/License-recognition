import os
import cv2
import numpy as np
import traceback
from app.utils.logger import get_logger

logger = get_logger("Recognizer")


class PlateRecognizer:
    """车牌字符识别模块

    基于 PaddleOCR 的车牌字符识别，支持省份简称和字母数字识别
    """

    PROVINCES = [
        "京", "津", "沪", "渝", "冀", "豫", "云", "辽", "黑", "湘",
        "鄂", "赣", "皖", "粤", "桂", "琼", "川", "贵", "云", "藏",
        "陕", "甘", "青", "宁", "新", "蒙", "晋",
    ]

    PLATE_PATTERNS = {
        "blue_plate": r'^[京津沪渝冀豫云辽黑湘皖鲁新苏浙赣鄂桂甘晋蒙陕吉闽贵粤青藏川宁琼使领][A-Z][A-Z0-9]{4}[A-Z0-9挂学警港澳]$',
        "green_plate": r'^[京津沪渝冀豫云辽黑湘皖鲁新苏浙赣鄂桂甘晋蒙陕吉闽贵粤青藏川宁琼使领][A-Z][A-Z0-9]{4}[A-Z0-9]$',
        "yellow_plate": r'^[京津沪渝冀豫云辽黑湘皖鲁新苏浙赣鄂桂甘晋蒙陕吉闽贵粤青藏川宁琼使领][A-Z][A-Z0-9]{4}[A-Z0-9挂学警港澳]$',
        "new_energy": r'^[京津沪渝冀豫云辽黑湘皖鲁新苏浙赣鄂桂甘晋蒙陕吉闽贵粤青藏川宁琼使领][A-Z][A-Z0-9]{4}[A-Z0-9]$',
    }

    def __init__(self, config=None):
        self.config = config or {}
        self.ocr = None
        self._init_ocr()

    def _init_ocr(self):
        try:
            from paddleocr import PaddleOCR
            lang = self.config.get("ocr_language", "ch")
            try:
                self.ocr = PaddleOCR(
                    use_angle_cls=True,
                    lang=lang,
                )
                logger.info("PaddleOCR 初始化成功")
            except Exception as init_error:
                logger.warning("PaddleOCR 初始化失败: %s", str(init_error))
                self.ocr = None
        except ImportError as e:
            logger.warning(
                "PaddleOCR 未安装，字符识别功能不可用。"
                "请安装: pip install paddleocr paddlepaddle (错误: %s)", str(e)
            )
            self.ocr = None
        except Exception as e:
            logger.error("PaddleOCR 初始化异常: %s", str(e))
            self.ocr = None

    def recognize(self, plate_img, plate_type="blue_plate"):
        """识别车牌字符

        Args:
            plate_img: BGR 格式的车牌图像
            plate_type: 车牌类型

        Returns:
            dict: {
                "plate_number": 识别到的车牌号,
                "confidence": 整体置信度,
                "char_details": [{"char": 字符, "confidence": 置信度}, ...],
                "is_valid": 是否合法,
                "raw_text": 原始识别文本,
            }
        """
        result = {
            "plate_number": "",
            "confidence": 0.0,
            "char_details": [],
            "is_valid": False,
            "raw_text": "",
        }

        if plate_img is None or plate_img.size == 0:
            return result

        if self.ocr is None:
            result["plate_number"] = self._recognize_template(plate_img)
            result["confidence"] = 0.5
            return result

        try:
            try:
                ocr_result = self.ocr.ocr(plate_img, cls=True)
            except TypeError:
                try:
                    ocr_result = self.ocr.predict(plate_img)
                except Exception as e:
                    logger.warning("PaddleOCR predict 方法失败: %s", str(e))
                    return result

            if not ocr_result:
                return result

            if isinstance(ocr_result, list) and len(ocr_result) > 0:
                if isinstance(ocr_result[0], list) and len(ocr_result[0]) > 0:
                    ocr_result = ocr_result[0]
                elif ocr_result[0] is None:
                    return result

            texts = []
            confidences = []
            for line in ocr_result:
                if line is None:
                    continue
                if isinstance(line, (list, tuple)) and len(line) >= 2:
                    if isinstance(line[1], (list, tuple)) and len(line[1]) >= 2:
                        text = line[1][0]
                        conf = line[1][1]
                    else:
                        text = line[0] if len(line) > 0 else ""
                        conf = line[1] if len(line) > 1 else 0.0
                elif hasattr(line, 'text'):
                    text = line.text
                    conf = line.confidence if hasattr(line, 'confidence') else 0.0
                else:
                    text = str(line)
                    conf = 0.5

                cleaned = self._clean_text(text)
                if cleaned:
                    texts.append(cleaned)
                    confidences.append(float(conf))

            if not texts:
                return result

            full_text = "".join(texts)
            avg_conf = np.mean(confidences) if confidences else 0.0

            result["raw_text"] = full_text
            result["plate_number"] = full_text
            result["confidence"] = float(avg_conf)
            result["char_details"] = [
                {"char": c, "confidence": conf}
                for c, conf in zip(full_text, confidences)
            ]

            result["is_valid"] = self.validate_plate_format(full_text, plate_type)

            logger.info("识别结果: %s (置信度: %.2f, 合法: %s)", full_text, avg_conf, result["is_valid"])
            return result

        except Exception as e:
            logger.error("OCR 识别失败: %s\n%s", str(e), traceback.format_exc())
            return result

    def _clean_text(self, text):
        cleaned = ""
        for char in text:
            if char.isalnum() or char in self.PROVINCES:
                cleaned += char.upper()
        return cleaned

    def _recognize_template(self, plate_img):
        logger.info("使用模板匹配降级识别...")
        return ""

    def validate_plate_format(self, plate_text, plate_type="blue_plate"):
        import re
        if not plate_text:
            return False
        pattern = self.PLATE_PATTERNS.get(
            plate_type, self.PLATE_PATTERNS["blue_plate"]
        )
        return bool(re.match(pattern, plate_text))

    def recognize_characters(self, char_images):
        """对分割后的字符图像列表进行识别

        Args:
            char_images: 字符图像列表

        Returns:
            list of dict: 每个字符的识别结果
        """
        results = []
        if self.ocr is None:
            return [{"char": "", "confidence": 0.0}] * len(char_images)

        valid_imgs = [
            img for img in char_images
            if img is not None and img.size > 0
        ]
        if not valid_imgs:
            return []

        try:
            for char_img in valid_imgs:
                ocr_result = self.ocr.ocr(char_img, cls=True)
                if ocr_result and ocr_result[0]:
                    text = ocr_result[0][0][1][0]
                    conf = ocr_result[0][0][1][1]
                    results.append({
                        "char": self._clean_text(text),
                        "confidence": float(conf),
                    })
                else:
                    results.append({"char": "", "confidence": 0.0})
        except Exception as e:
            logger.error("字符识别失败: %s", str(e))
            results.append({"char": "", "confidence": 0.0})

        return results

    def manual_correct(self, recognized_text, correction):
        """手动校正识别结果

        Args:
            recognized_text: 原始识别文本
            correction: 人工更正后的正确文本

        Returns:
            str: 校正后的文本
        """
        return correction or recognized_text
