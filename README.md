# 车牌号码识别系统

专业车载车牌识别桌面工具，支持本地图片识别、批量图片解析，附带图像预处理、结果校验、数据存档、检索导出功能。

## 技术栈

- **GUI 框架**: PySide6 (Qt for Python)
- **图像处理**: OpenCV + NumPy
- **车牌检测**: YOLOv8 (ultralytics)
- **字符识别**: PaddleOCR
- **数据存储**: SQLite3
- **数据导出**: openpyxl (Excel) / csv

## 项目结构

```
License recognition/
├── main.py                     # 程序入口
├── requirements.txt            # 依赖清单
├── config.json                 # 配置文件 (首次运行自动生成)
├── app/
│   ├── __init__.py
│   ├── ui/                     # UI 界面层
│   │   ├── __init__.py
│   │   ├── main_window.py      # 主窗口
│   │   ├── widgets/            # 自定义组件
│   │   │   ├── __init__.py
│   │   │   ├── image_viewer.py   # 图像查看器
│   │   │   ├── result_panel.py   # 结果展示面板
│   │   │   └── record_table.py   # 记录管理表格
│   │   └── styles/             # 主题样式
│   │       ├── __init__.py
│   │       ├── dark_theme.py     # 深色主题
│   │       └── light_theme.py    # 浅色主题
│   ├── core/                   # 核心算法模块
│   │   ├── __init__.py
│   │   ├── preprocessor.py       # 图像预处理
│   │   ├── detector.py           # YOLOv8 车牌检测
│   │   ├── segmenter.py          # 字符分割
│   │   ├── recognizer.py         # OCR 字符识别
│   │   └── validator.py          # 车牌格式校验
│   ├── storage/                # 数据存储模块
│   │   ├── __init__.py
│   │   ├── database.py           # SQLite 数据库管理
│   │   └── exporter.py           # Excel/CSV 导出
│   └── utils/                  # 工具模块
│       ├── __init__.py
│       ├── config.py             # 配置管理
│       └── logger.py             # 日志管理
├── models/                     # 模型权重目录
│   └── README.txt
├── resources/                  # 资源文件目录
│   └── README.txt
├── data/                       # 数据目录 (自动创建)
│   ├── license_recognition.db    # SQLite 数据库
│   └── cropped_plates/           # 截取的车牌图片
├── exports/                    # 导出文件目录 (自动创建)
└── logs/                       # 日志目录 (自动创建)
```

## 安装与运行

### 1. 环境要求

- Python 3.8+
- Windows 10/11 (推荐)
- 建议 8GB+ 内存，独立显卡更佳

### 2. 安装依赖

```bash
pip install -r requirements.txt
```

### 3. 准备模型文件

将训练好的 YOLOv8 车牌检测模型 (`license_plate_detector.pt`) 放入 `models/` 目录。

> 如果模型文件不存在，程序会自动降级使用 OpenCV 传统检测方法。

### 4. 启动程序

```bash
python main.py
```

## 功能说明

### 图像导入

- **单张图片**: 点击 "打开图片" 或使用快捷键 `Ctrl+O`，支持 JPG、PNG、BMP、TIFF 等格式
- **批量导入**: 点击 "批量导入" 或使用快捷键 `Ctrl+Shift+O`，选择文件夹后自动识别所有图片

### 识别流程

1. 导入图片后，点击 "开始识别" 或按 `Ctrl+R`
2. 系统自动执行: 图像预处理 → 车牌检测 → 字符分割 → OCR 识别 → 格式校验
3. 识别结果实时展示在右侧面板
4. 进度条显示识别进度

### 图像预处理

- 灰度化、高斯降噪
- 边缘检测 (Canny)
- 倾斜矫正、角度摆正
- 亮度/对比度调整
- 二值化处理 (Otsu/自适应)
- 形态学去噪
- 水印/干扰去除

### 车牌检测

- 基于 YOLOv8 的深度学习检测
- 支持蓝牌、绿牌、黄牌、新能源车牌
- 单画面多车牌同时检测
- 未加载模型时自动降级为 OpenCV 传统检测

### 字符识别

- PaddleOCR 中文车牌识别
- 省份简称、字母、数字精准识别
- 字符置信度展示
- 车牌格式合法性自动校验

### 结果管理

- 识别结果自动保存到 SQLite 数据库
- 关键词检索 (车牌号模糊搜索)
- 日期范围筛选
- 车牌类型筛选
- 单条删除 / 批量删除 / 清空全部
- 手动修正识别结果
- 重复车牌自动提示

### 数据导出

- **CSV 格式**: 通用表格格式，兼容所有办公软件
- **Excel 格式**: 带格式的专业 Excel 报表

### 界面特性

- 深色/浅色主题一键切换
- 窗口缩放自适应
- 高清屏幕支持 (DPI 缩放)
- 全局异常捕获，友好错误提示
- 实时状态栏显示操作进度

## 快捷键

| 快捷键 | 功能 |
|--------|------|
| `Ctrl+O` | 打开图片 |
| `Ctrl+Shift+O` | 批量导入文件夹 |
| `Ctrl+R` | 开始识别 |
| `Ctrl+Q` | 退出程序 |

## 配置说明

配置文件 `config.json` (首次运行自动生成):

```json
{
    "log_level": "INFO",
    "theme": "dark",
    "database_path": "data/license_recognition.db",
    "models": {
        "yolo_model_path": "models/license_plate_detector.pt",
        "ocr_language": "ch",
        "ocr_use_angle_cls": true
    },
    "detection": {
        "conf_threshold": 0.5,
        "iou_threshold": 0.45,
        "max_detected_plates": 10
    },
    "preprocessing": {
        "gaussian_kernel": 5,
        "edge_low_threshold": 50,
        "edge_high_threshold": 150,
        "morph_kernel_size": 3
    },
    "recognition": {
        "min_confidence": 0.6,
        "save_cropped_plates": true
    }
}
```

## 常见问题

### Q: 启动时提示模型文件不存在？
A: 程序会自动降级使用 OpenCV 传统检测方法。如需最佳效果，请将 YOLOv8 模型文件放入 `models/` 目录。

### Q: PaddleOCR 加载慢？
A: PaddleOCR 首次加载需要初始化模型，属于正常现象。

### Q: 识别准确率低？
A: 1. 确保图片清晰，车牌区域完整可见
   2. 调整 `detection.conf_threshold` 降低阈值可检测更多车牌
   3. 使用 YOLOv8 模型可大幅提升检测准确率

### Q: 数据库在哪里？
A: 默认在 `data/license_recognition.db`，可在配置文件中修改路径。

## 许可证

本项目仅供学习和研究使用。
