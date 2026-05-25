import os
import csv
from datetime import datetime
from pathlib import Path

from app.utils.logger import get_logger

logger = get_logger("Exporter")


class DataExporter:
    """数据导出模块

    支持将识别记录导出为 Excel (.xlsx) 和 CSV 格式
    """

    PLATE_TYPE_NAMES = {
        "blue_plate": "蓝牌",
        "green_plate": "绿牌",
        "yellow_plate": "黄牌",
        "new_energy": "新能源车牌",
        "unknown": "未知类型",
    }

    def __init__(self, config=None):
        self.config = config or {}
        self.default_export_dir = self.config.get(
            "default_export_dir",
            str(Path(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))) / "exports"),
        )
        Path(self.default_export_dir).mkdir(parents=True, exist_ok=True)

    def export_to_csv(self, records, file_path=None):
        """导出为 CSV 文件

        Args:
            records: 识别记录列表
            file_path: 导出文件路径，为 None 时自动生成

        Returns:
            str: 导出文件路径
        """
        if file_path is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            file_path = Path(self.default_export_dir) / f"license_records_{timestamp}.csv"

        file_path = Path(file_path)
        file_path.parent.mkdir(parents=True, exist_ok=True)

        fieldnames = [
            "ID", "车牌号", "车牌类型", "置信度", "识别时间",
            "是否有效", "图片路径", "备注",
        ]

        try:
            with open(str(file_path), "w", newline="", encoding="utf-8-sig") as f:
                writer = csv.DictWriter(f, fieldnames=fieldnames)
                writer.writeheader()
                for record in records:
                    row = {
                        "ID": record.get("id", ""),
                        "车牌号": record.get("plate_number", ""),
                        "车牌类型": self.PLATE_TYPE_NAMES.get(
                            record.get("plate_type", "unknown"), "未知类型"
                        ),
                        "置信度": f"{record.get('confidence', 0.0):.2f}",
                        "识别时间": record.get("recognized_at", ""),
                        "是否有效": "是" if record.get("is_valid") else "否",
                        "图片路径": record.get("image_path", ""),
                        "备注": record.get("remarks", ""),
                    }
                    writer.writerow(row)

            logger.info("CSV 导出成功: %s", file_path)
            return str(file_path)
        except Exception as e:
            logger.error("CSV 导出失败: %s", str(e))
            raise

    def export_to_excel(self, records, file_path=None):
        """导出为 Excel 文件

        Args:
            records: 识别记录列表
            file_path: 导出文件路径

        Returns:
            str: 导出文件路径
        """
        try:
            import openpyxl
            from openpyxl.styles import Font, Alignment, PatternFill, Border, Side
        except ImportError:
            logger.warning("openpyxl 未安装，降级为 CSV 导出")
            return self.export_to_csv(records, file_path)

        if file_path is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            file_path = Path(self.default_export_dir) / f"license_records_{timestamp}.xlsx"

        file_path = Path(file_path)
        file_path.parent.mkdir(parents=True, exist_ok=True)

        try:
            wb = openpyxl.Workbook()
            ws = wb.active
            ws.title = "车牌识别记录"

            headers = [
                "ID", "车牌号", "车牌类型", "置信度", "识别时间",
                "是否有效", "图片路径", "备注",
            ]

            header_font = Font(bold=True, size=11, color="FFFFFF")
            header_fill = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
            header_align = Alignment(horizontal="center", vertical="center")
            cell_align = Alignment(horizontal="center", vertical="center")
            thin_border = Border(
                left=Side(style="thin"),
                right=Side(style="thin"),
                top=Side(style="thin"),
                bottom=Side(style="thin"),
            )

            for col, header in enumerate(headers, 1):
                cell = ws.cell(row=1, column=col, value=header)
                cell.font = header_font
                cell.fill = header_fill
                cell.alignment = header_align
                cell.border = thin_border

            for row_idx, record in enumerate(records, 2):
                data = [
                    record.get("id", ""),
                    record.get("plate_number", ""),
                    self.PLATE_TYPE_NAMES.get(
                        record.get("plate_type", "unknown"), "未知类型"
                    ),
                    f"{record.get('confidence', 0.0):.2f}",
                    record.get("recognized_at", ""),
                    "是" if record.get("is_valid") else "否",
                    record.get("image_path", ""),
                    record.get("remarks", ""),
                ]
                for col, value in enumerate(data, 1):
                    cell = ws.cell(row=row_idx, column=col, value=value)
                    cell.alignment = cell_align
                    cell.border = thin_border

            for col in range(1, len(headers) + 1):
                ws.column_dimensions[chr(64 + col)].width = 18

            ws.row_dimensions[1].height = 25

            wb.save(str(file_path))
            logger.info("Excel 导出成功: %s", file_path)
            return str(file_path)
        except Exception as e:
            logger.error("Excel 导出失败: %s", str(e))
            raise

    def export_statistics(self, statistics, file_path=None):
        """导出统计数据

        Args:
            statistics: 统计数据字典
            file_path: 导出文件路径

        Returns:
            str: 导出文件路径
        """
        try:
            import openpyxl
            from openpyxl.styles import Font, Alignment, PatternFill, Border, Side
        except ImportError:
            return self.export_statistics_csv(statistics, file_path)

        if file_path is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            file_path = Path(self.default_export_dir) / f"statistics_{timestamp}.xlsx"

        file_path = Path(file_path)
        file_path.parent.mkdir(parents=True, exist_ok=True)

        try:
            wb = openpyxl.Workbook()
            ws = wb.active
            ws.title = "统计数据"

            header_font = Font(bold=True, size=12, color="FFFFFF")
            header_fill = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
            header_align = Alignment(horizontal="center", vertical="center")
            cell_align = Alignment(horizontal="center", vertical="center")

            ws.cell(row=1, column=1, value="车牌识别统计报告").font = Font(bold=True, size=14)
            ws.merge_cells("A1:B1")

            ws.cell(row=3, column=1, value="总记录数").font = header_font
            ws.cell(row=3, column=1).fill = header_fill
            ws.cell(row=3, column=2, value=statistics.get("total", 0)).alignment = cell_align

            ws.cell(row=4, column=1, value="不重复车牌数").font = header_font
            ws.cell(row=4, column=1).fill = header_fill
            ws.cell(row=4, column=2, value=statistics.get("unique", 0)).alignment = cell_align

            ws.cell(row=6, column=1, value="按车牌类型统计").font = Font(bold=True, size=12)
            ws.merge_cells("A6:B6")

            row_idx = 7
            for plate_type, count in statistics.get("by_type", {}).items():
                ws.cell(row=row_idx, column=1, value=self.PLATE_TYPE_NAMES.get(plate_type, plate_type))
                ws.cell(row=row_idx, column=2, value=count).alignment = cell_align
                row_idx += 1

            ws.column_dimensions["A"].width = 20
            ws.column_dimensions["B"].width = 15

            wb.save(str(file_path))
            logger.info("统计数据导出成功: %s", file_path)
            return str(file_path)
        except Exception as e:
            logger.error("统计数据导出失败: %s", str(e))
            raise

    def export_statistics_csv(self, statistics, file_path=None):
        if file_path is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            file_path = Path(self.default_export_dir) / f"statistics_{timestamp}.csv"

        file_path = Path(file_path)
        file_path.parent.mkdir(parents=True, exist_ok=True)

        try:
            with open(str(file_path), "w", newline="", encoding="utf-8-sig") as f:
                writer = csv.writer(f)
                writer.writerow(["指标", "数值"])
                writer.writerow(["总记录数", statistics.get("total", 0)])
                writer.writerow(["不重复车牌数", statistics.get("unique", 0)])
                writer.writerow([])
                writer.writerow(["按车牌类型统计"])
                for plate_type, count in statistics.get("by_type", {}).items():
                    writer.writerow([
                        self.PLATE_TYPE_NAMES.get(plate_type, plate_type),
                        count,
                    ])
            return str(file_path)
        except Exception as e:
            logger.error("统计数据 CSV 导出失败: %s", str(e))
            raise
