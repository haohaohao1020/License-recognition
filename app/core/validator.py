import re
from app.utils.logger import get_logger

logger = get_logger("Validator")


class PlateValidator:
    """车牌号码格式校验器

    校验车牌号码格式是否符合国家标准
    """

    PROVINCE_CODES = {
        "京", "津", "沪", "渝", "冀", "豫", "云", "辽", "黑", "湘",
        "鄂", "赣", "皖", "粤", "桂", "琼", "川", "贵", "云", "藏",
        "陕", "甘", "青", "宁", "新", "蒙", "晋", "吉", "闽",
    }

    LETTERS = set("ABCDEFGHIJKLMNOPQRSTUVWXYZ")
    LETTERS.discard("I")
    LETTERS.discard("O")
    DIGITS = set("0123456789")
    ALL_CHARS = LETTERS | DIGITS

    SPECIAL_CHARS = {"挂", "学", "警", "港", "澳"}

    PLATE_PATTERNS = {
        "blue_plate": re.compile(
            r'^[京津沪渝冀豫云辽黑湘皖鲁新苏浙赣鄂桂甘晋蒙陕吉闽贵粤青藏川宁琼使领][A-HJ-NP-Z][A-HJ-NP-Z0-9]{4}[A-HJ-NP-Z0-9挂学警港澳]$'
        ),
        "green_plate": re.compile(
            r'^[京津沪渝冀豫云辽黑湘皖鲁新苏浙赣鄂桂甘晋蒙陕吉闽贵粤青藏川宁琼使领][A-HJ-NP-Z][A-HJ-NP-Z0-9]{4}[A-HJ-NP-Z0-9]$'
        ),
        "yellow_plate": re.compile(
            r'^[京津沪渝冀豫云辽黑湘皖鲁新苏浙赣鄂桂甘晋蒙陕吉闽贵粤青藏川宁琼使领][A-HJ-NP-Z][A-HJ-NP-Z0-9]{4}[A-HJ-NP-Z0-9挂学警港澳]$'
        ),
        "new_energy": re.compile(
            r'^[京津沪渝冀豫云辽黑湘皖鲁新苏浙赣鄂桂甘晋蒙陕吉闽贵粤青藏川宁琼使领][A-HJ-NP-Z][A-HJ-NP-Z0-9]{5}$'
        ),
        "unknown": re.compile(
            r'^[京津沪渝冀豫云辽黑湘皖鲁新苏浙赣鄂桂甘晋蒙陕吉闽贵粤青藏川宁琼使领][A-HJ-NP-Z][A-HJ-NP-Z0-9]{4}[A-HJ-NP-Z0-9挂学警港澳]$'
        ),
    }

    def __init__(self):
        pass

    def validate(self, plate_text, plate_type="blue_plate"):
        """校验车牌号码格式

        Args:
            plate_text: 车牌号码文本
            plate_type: 车牌类型

        Returns:
            dict: {
                "is_valid": bool,
                "errors": list of str,
                "plate_length": int,
            }
        """
        result = {
            "is_valid": False,
            "errors": [],
            "plate_length": len(plate_text) if plate_text else 0,
        }

        if not plate_text:
            result["errors"].append("车牌号码为空")
            return result

        if not isinstance(plate_text, str):
            result["errors"].append("车牌号码格式不正确")
            return result

        cleaned = plate_text.strip().upper()
        result["plate_length"] = len(cleaned)

        if len(cleaned) < 7:
            result["errors"].append(f"车牌号码过短: {len(cleaned)} 位，应为 7-8 位")
            return result

        if len(cleaned) > 8:
            result["errors"].append(f"车牌号码过长: {len(cleaned)} 位，应为 7-8 位")
            return result

        first_char = cleaned[0]
        if first_char not in self.PROVINCE_CODES:
            result["errors"].append(f"省份简称无效: {first_char}")
            return result

        second_char = cleaned[1]
        if second_char not in self.LETTERS and second_char not in self.DIGITS:
            result["errors"].append(f"发牌机关代码无效: {second_char}")
            return result

        for i, char in enumerate(cleaned[2:], start=2):
            if char not in self.ALL_CHARS and char not in self.SPECIAL_CHARS:
                result["errors"].append(f"第 {i + 1} 位字符无效: {char}")
                return result

        pattern = self.PLATE_PATTERNS.get(plate_type, self.PLATE_PATTERNS["unknown"])
        if not pattern.match(cleaned):
            result["errors"].append(f"车牌格式不匹配 {plate_type} 类型")
            return result

        result["is_valid"] = True
        return result

    def is_valid(self, plate_text, plate_type="blue_plate"):
        return self.validate(plate_text, plate_type)["is_valid"]

    def suggest_correction(self, plate_text):
        """根据常见错误建议修正

        Args:
            plate_text: 原始识别文本

        Returns:
            str: 建议修正后的文本
        """
        if not plate_text:
            return plate_text

        common_errors = {
            "0": "O",
            "1": "I",
            "2": "Z",
            "5": "S",
            "8": "B",
        }

        if len(plate_text) > 1:
            second_char = plate_text[1]
            if second_char in common_errors:
                plate_text = plate_text[0] + common_errors[second_char] + plate_text[2:]

        return plate_text

    def get_plate_type_description(self, plate_type):
        """获取车牌类型描述

        Args:
            plate_type: 车牌类型标识

        Returns:
            str: 中文描述
        """
        descriptions = {
            "blue_plate": "蓝牌(普通汽车)",
            "green_plate": "绿牌(新能源汽车)",
            "yellow_plate": "黄牌(大型汽车)",
            "new_energy": "新能源车牌",
            "unknown": "未知类型",
        }
        return descriptions.get(plate_type, "未知类型")

    def check_duplicate(self, plate_text, existing_plates):
        """检查车牌是否重复

        Args:
            plate_text: 待检查的车牌号码
            existing_plates: 已存在的车牌号码列表

        Returns:
            bool: 是否重复
        """
        return plate_text in existing_plates

    def format_plate(self, plate_text):
        """格式化车牌号码显示

        Args:
            plate_text: 车牌号码

        Returns:
            str: 格式化后的车牌号码
        """
        if not plate_text or len(plate_text) < 7:
            return plate_text
        return f"{plate_text[0]} {plate_text[1:]}".strip()
