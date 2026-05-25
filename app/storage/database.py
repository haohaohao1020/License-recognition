import os
import sqlite3
import base64
import json
from datetime import datetime
from pathlib import Path

from app.utils.logger import get_logger

logger = get_logger("Database")


class DatabaseManager:
    """SQLite 数据库管理

    负责识别记录的增删改查操作
    """

    CREATE_TABLE_SQL = """
    CREATE TABLE IF NOT EXISTS recognition_records (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        plate_number TEXT NOT NULL,
        plate_type TEXT DEFAULT 'unknown',
        confidence REAL DEFAULT 0.0,
        image_path TEXT,
        plate_image BLOB,
        recognized_at TEXT NOT NULL,
        is_valid INTEGER DEFAULT 0,
        raw_text TEXT,
        char_details TEXT,
        remarks TEXT,
        created_at TEXT DEFAULT (datetime('now', 'localtime')),
        updated_at TEXT DEFAULT (datetime('now', 'localtime'))
    );
    """

    CREATE_INDEX_SQL = """
    CREATE INDEX IF NOT EXISTS idx_plate_number ON recognition_records(plate_number);
    CREATE INDEX IF NOT EXISTS idx_recognized_at ON recognition_records(recognized_at);
    """

    def __init__(self, db_path=None):
        if db_path is None:
            base_dir = Path(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
            db_path = base_dir / "data" / "license_recognition.db"

        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.conn = None
        self._connect()
        self._init_tables()

    def _connect(self):
        try:
            self.conn = sqlite3.connect(str(self.db_path))
            self.conn.row_factory = sqlite3.Row
            logger.info("数据库连接成功: %s", self.db_path)
        except sqlite3.Error as e:
            logger.error("数据库连接失败: %s", str(e))
            raise

    def _init_tables(self):
        try:
            cursor = self.conn.cursor()
            cursor.executescript(self.CREATE_TABLE_SQL)
            cursor.executescript(self.CREATE_INDEX_SQL)
            self.conn.commit()
            logger.info("数据库表初始化完成")
        except sqlite3.Error as e:
            logger.error("数据库表初始化失败: %s", str(e))
            raise

    def insert_record(self, record):
        """插入一条识别记录

        Args:
            record: dict 包含 keys:
                plate_number, plate_type, confidence, image_path,
                plate_image (bytes or None), recognized_at, is_valid,
                raw_text, char_details, remarks
        """
        try:
            sql = """
            INSERT INTO recognition_records (
                plate_number, plate_type, confidence, image_path,
                plate_image, recognized_at, is_valid, raw_text,
                char_details, remarks
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """
            char_details_json = json.dumps(
                record.get("char_details", []), ensure_ascii=False
            )
            cursor = self.conn.cursor()
            cursor.execute(
                sql,
                (
                    record.get("plate_number", ""),
                    record.get("plate_type", "unknown"),
                    record.get("confidence", 0.0),
                    record.get("image_path", ""),
                    record.get("plate_image", None),
                    record.get("recognized_at", datetime.now().strftime("%Y-%m-%d %H:%M:%S")),
                    1 if record.get("is_valid", False) else 0,
                    record.get("raw_text", ""),
                    char_details_json,
                    record.get("remarks", ""),
                ),
            )
            self.conn.commit()
            record_id = cursor.lastrowid
            logger.info("记录插入成功, ID: %d, 车牌: %s", record_id, record.get("plate_number", ""))
            return record_id
        except sqlite3.Error as e:
            logger.error("记录插入失败: %s", str(e))
            return None

    def get_records(self, keyword=None, start_date=None, end_date=None, limit=100, offset=0):
        """查询识别记录

        Args:
            keyword: 按车牌号码模糊搜索
            start_date: 起始日期 (YYYY-MM-DD)
            end_date: 截止日期 (YYYY-MM-DD)
            limit: 返回记录数限制
            offset: 偏移量

        Returns:
            list of dict: 识别记录列表
        """
        try:
            sql = "SELECT * FROM recognition_records WHERE 1=1"
            params = []

            if keyword:
                sql += " AND plate_number LIKE ?"
                params.append(f"%{keyword}%")

            if start_date:
                sql += " AND recognized_at >= ?"
                params.append(f"{start_date} 00:00:00")

            if end_date:
                sql += " AND recognized_at <= ?"
                params.append(f"{end_date} 23:59:59")

            sql += " ORDER BY recognized_at DESC LIMIT ? OFFSET ?"
            params.extend([limit, offset])

            cursor = self.conn.cursor()
            cursor.execute(sql, params)
            rows = cursor.fetchall()

            records = []
            for row in rows:
                record = dict(row)
                if record.get("char_details"):
                    record["char_details"] = json.loads(record["char_details"])
                if record.get("plate_image"):
                    record["plate_image"] = base64.b64encode(record["plate_image"]).decode("utf-8")
                records.append(record)

            return records
        except sqlite3.Error as e:
            logger.error("查询记录失败: %s", str(e))
            return []

    def get_record_by_id(self, record_id):
        """根据 ID 获取单条记录"""
        try:
            sql = "SELECT * FROM recognition_records WHERE id = ?"
            cursor = self.conn.cursor()
            cursor.execute(sql, (record_id,))
            row = cursor.fetchone()
            if row:
                record = dict(row)
                if record.get("char_details"):
                    record["char_details"] = json.loads(record["char_details"])
                return record
            return None
        except sqlite3.Error as e:
            logger.error("查询记录失败: %s", str(e))
            return None

    def update_record(self, record_id, updates):
        """更新记录

        Args:
            record_id: 记录 ID
            updates: dict，包含需要更新的字段
        """
        try:
            allowed_fields = {
                "plate_number", "plate_type", "confidence",
                "image_path", "is_valid", "remarks",
            }
            set_clause = []
            params = []
            for key, value in updates.items():
                if key in allowed_fields:
                    set_clause.append(f"{key} = ?")
                    params.append(value)

            if not set_clause:
                return False

            set_clause.append("updated_at = datetime('now', 'localtime')")
            sql = f"UPDATE recognition_records SET {', '.join(set_clause)} WHERE id = ?"
            params.append(record_id)

            cursor = self.conn.cursor()
            cursor.execute(sql, params)
            self.conn.commit()
            logger.info("记录更新成功, ID: %d", record_id)
            return True
        except sqlite3.Error as e:
            logger.error("记录更新失败: %s", str(e))
            return False

    def delete_record(self, record_id):
        """删除单条记录"""
        try:
            sql = "DELETE FROM recognition_records WHERE id = ?"
            cursor = self.conn.cursor()
            cursor.execute(sql, (record_id,))
            self.conn.commit()
            logger.info("记录删除成功, ID: %d", record_id)
            return True
        except sqlite3.Error as e:
            logger.error("记录删除失败: %s", str(e))
            return False

    def delete_records(self, record_ids):
        """批量删除记录"""
        try:
            placeholders = ",".join(["?"] * len(record_ids))
            sql = f"DELETE FROM recognition_records WHERE id IN ({placeholders})"
            cursor = self.conn.cursor()
            cursor.execute(sql, record_ids)
            self.conn.commit()
            logger.info("批量删除记录成功, 数量: %d", len(record_ids))
            return True
        except sqlite3.Error as e:
            logger.error("批量删除记录失败: %s", str(e))
            return False

    def delete_all_records(self):
        """清空所有记录"""
        try:
            sql = "DELETE FROM recognition_records"
            cursor = self.conn.cursor()
            cursor.execute(sql)
            self.conn.commit()
            logger.info("清空所有记录成功")
            return True
        except sqlite3.Error as e:
            logger.error("清空记录失败: %s", str(e))
            return False

    def get_record_count(self, keyword=None, start_date=None, end_date=None):
        """获取记录总数"""
        try:
            sql = "SELECT COUNT(*) as cnt FROM recognition_records WHERE 1=1"
            params = []

            if keyword:
                sql += " AND plate_number LIKE ?"
                params.append(f"%{keyword}%")

            if start_date:
                sql += " AND recognized_at >= ?"
                params.append(f"{start_date} 00:00:00")

            if end_date:
                sql += " AND recognized_at <= ?"
                params.append(f"{end_date} 23:59:59")

            cursor = self.conn.cursor()
            cursor.execute(sql, params)
            row = cursor.fetchone()
            return row["cnt"] if row else 0
        except sqlite3.Error as e:
            logger.error("获取记录数失败: %s", str(e))
            return 0

    def get_unique_plate_count(self):
        """获取不重复车牌数量"""
        try:
            sql = "SELECT COUNT(DISTINCT plate_number) as cnt FROM recognition_records"
            cursor = self.conn.cursor()
            cursor.execute(sql)
            row = cursor.fetchone()
            return row["cnt"] if row else 0
        except sqlite3.Error as e:
            logger.error("获取不重复车牌数失败: %s", str(e))
            return 0

    def get_statistics(self):
        """获取统计数据"""
        try:
            total = self.get_record_count()
            unique = self.get_unique_plate_count()

            sql_by_type = """
            SELECT plate_type, COUNT(*) as cnt
            FROM recognition_records
            GROUP BY plate_type
            """
            cursor = self.conn.cursor()
            cursor.execute(sql_by_type)
            type_stats = {row["plate_type"]: row["cnt"] for row in cursor.fetchall()}

            return {
                "total": total,
                "unique": unique,
                "by_type": type_stats,
            }
        except sqlite3.Error as e:
            logger.error("获取统计数据失败: %s", str(e))
            return {"total": 0, "unique": 0, "by_type": {}}

    def check_duplicate(self, plate_number):
        """检查车牌是否已存在

        Returns:
            list: 重复记录列表
        """
        try:
            sql = "SELECT * FROM recognition_records WHERE plate_number = ? ORDER BY recognized_at DESC"
            cursor = self.conn.cursor()
            cursor.execute(sql, (plate_number,))
            rows = cursor.fetchall()
            return [dict(row) for row in rows]
        except sqlite3.Error as e:
            logger.error("检查重复车牌失败: %s", str(e))
            return []

    def close(self):
        if self.conn:
            self.conn.close()
            logger.info("数据库连接已关闭")

    def __del__(self):
        self.close()
