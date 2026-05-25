import logging
import sys
import os
from pathlib import Path
from datetime import datetime


_LOG_FORMAT = "%(asctime)s [%(levelname)s] %(name)s: %(message)s"
_DATE_FORMAT = "%Y-%m-%d %H:%M:%S"

_loggers = {}


def setup_logger(level="INFO", log_dir=None):
    if log_dir is None:
        base_dir = Path(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        log_dir = base_dir / "logs"

    log_dir = Path(log_dir)
    log_dir.mkdir(parents=True, exist_ok=True)

    log_file = log_dir / f"app_{datetime.now().strftime('%Y%m%d')}.log"

    numeric_level = getattr(logging, level.upper(), logging.INFO)

    root_logger = logging.getLogger()
    root_logger.setLevel(numeric_level)

    if not root_logger.handlers:
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setLevel(numeric_level)
        console_handler.setFormatter(logging.Formatter(_LOG_FORMAT, _DATE_FORMAT))
        root_logger.addHandler(console_handler)

        file_handler = logging.FileHandler(str(log_file), encoding="utf-8")
        file_handler.setLevel(numeric_level)
        file_handler.setFormatter(logging.Formatter(_LOG_FORMAT, _DATE_FORMAT))
        root_logger.addHandler(file_handler)

    return logging.getLogger("LicenseRecognition")


def get_logger(name=None):
    logger_name = f"LicenseRecognition.{name}" if name else "LicenseRecognition"
    if logger_name not in _loggers:
        _loggers[logger_name] = logging.getLogger(logger_name)
    return _loggers[logger_name]
