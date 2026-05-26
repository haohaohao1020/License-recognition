import json
import os
from pathlib import Path


BASE_DIR = Path(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
DEFAULT_CONFIG_PATH = BASE_DIR / "config.json"

DEFAULT_CONFIG = {
    "log_level": "INFO",
    "theme": "dark",
    "database_path": str(BASE_DIR / "data" / "license_recognition.db"),
    "models": {
        "yolo_model_path": str(BASE_DIR / "models" / "license_plate_detector.pt"),
        "ocr_language": "ch",
        "ocr_use_angle_cls": True,
    },
    "detection": {
        "conf_threshold": 0.5,
        "iou_threshold": 0.45,
        "max_detected_plates": 10,
    },
    "preprocessing": {
        "gaussian_kernel": 5,
        "edge_low_threshold": 50,
        "edge_high_threshold": 150,
        "morph_kernel_size": 3,
    },
    "recognition": {
        "min_confidence": 0.6,
        "save_cropped_plates": True,
        "cropped_plates_dir": str(BASE_DIR / "data" / "cropped_plates"),
    },
    "export": {
        "default_export_dir": str(BASE_DIR / "exports"),
    },
}


def load_config(config_path=None):
    path = Path(config_path) if config_path else DEFAULT_CONFIG_PATH
    if path.exists():
        try:
            with open(path, "r", encoding="utf-8") as f:
                config = json.load(f)
            return _deep_merge(DEFAULT_CONFIG.copy(), config)
        except (json.JSONDecodeError, IOError):
            return DEFAULT_CONFIG.copy()
    save_config(DEFAULT_CONFIG.copy(), path)
    return DEFAULT_CONFIG.copy()


def save_config(config, config_path=None):
    path = Path(config_path) if config_path else DEFAULT_CONFIG_PATH
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(config, f, indent=4, ensure_ascii=False)


def update_config(key_path, value, config=None):
    if config is None:
        config = load_config()
    keys = key_path.split(".")
    d = config
    for k in keys[:-1]:
        if k not in d:
            d[k] = {}
        d = d[k]
    d[keys[-1]] = value
    save_config(config)
    return config


def _deep_merge(base, override):
    for key, value in override.items():
        if key in base and isinstance(base[key], dict) and isinstance(value, dict):
            _deep_merge(base[key], value)
        else:
            base[key] = value
    return base
