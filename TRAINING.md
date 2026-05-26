# 车牌检测模型训练指南

本项目使用 CCPD2020 数据集训练 YOLOv8 车牌检测模型。

## 数据集说明

CCPD (Chinese City Parking Dataset) 是一个大规模的中文车牌识别数据集。
文件名包含车牌的标注信息，格式如下：

```
<序列号>-<水平倾斜>_<垂直倾斜>-<左上x>&<左上y>_<右下x>&<右下y>-<四个顶点>-<属性>-<省份>-<字母>-<数字>.jpg
```

示例：
```
00272389846743295-90_90-371&537_436&575-...
```

其中 `371&537_436&575` 表示车牌左上角(371,537) 和右下角(436,575)

## 快速开始

### 方式一：一键训练（推荐）

```bash
python train_all.py
```

这将自动完成：
1. 数据集准备（解析 CCPD 文件名，提取车牌标注
2. 转换为 YOLOv8 格式
3. 训练模型
4. 保存到 models/license_plate_detector.pt

### 方式二：分步训练

#### 步骤 1：准备数据集

```bash
python prepare_dataset.py
```

参数说明：
- `--source`: CCPD 数据集路径（默认: resources/CCPD2020）
- `--output`: YOLOv8 格式输出路径（默认: datasets/ccpd_yolo）
- `--train-ratio`: 训练集比例（默认: 0.8）
- `--val-ratio`: 验证集比例（默认: 0.1）
- `--test-ratio`: 测试集比例（默认: 0.1）

#### 步骤 2：训练模型

```bash
python train_yolo.py
```

参数说明：
- `--dataset`: 数据集配置文件（默认: datasets/ccpd_yolo/dataset.yaml）
- `--model`: 预训练模型（默认: yolov8n.pt）
- `--epochs`: 训练轮数（默认: 100）
- `--imgsz`: 输入图像尺寸（默认: 640）
- `--batch`: 批大小（默认: 16）
- `--device`: 训练设备（'' 自动, 'cpu', '0', '0,1'）
- `--output`: 输出模型路径

## 模型选择

| 模型 | 大小 | 速度 | 精度 | 说明 |
|------|------|------|------|------|
| yolov8n.pt | 6.2MB | 最快 | 一般 | 推荐入门/快速训练 |
| yolov8s.pt | 22.5MB | 快 | 较好 | 推荐平衡性能 |
| yolov8m.pt | 52.0MB | 中 | 好 | 推荐高精度 |
| yolov8l.pt | 87.5MB | 慢 | 很好 | 推荐最佳精度 |
| yolov8x.pt | 136.0MB | 最慢 | 最好 | 研究/边缘部署 |

## 硬件要求

| 配置 | 最低配置 | 推荐配置 |
|------|----------|----------|
| GPU | - | NVIDIA GPU 4GB+ 显存 |
| 内存 | 8GB | 16GB+ |
| 硬盘 | 10GB | 50GB+ SSD |
| 时间 | - | 2-10 小时 |

## 训练时间估算

使用 yolov8n.pt，100 epochs：
- CPU: 约 2-5 天
- GPU (RTX 3060): 约 2-8 小时
- GPU (RTX 4090): 约 30-60 分钟

## 训练完成后

训练完成的模型会自动保存到：
```
models/license_plate_detector.pt
```

启动主程序时会自动加载该模型：
```bash
python main.py
```

## 常见问题

### Q: 如何提高检测准确率？
1. 使用更大的模型 (yolov8s/m/l/x.pt)
2. 增加训练轮数 (--epochs 200)
3. 增加输入尺寸 (--imgsz 960)

### Q: 显存不足怎么办？
1. 减小批大小 (--batch 8)
2. 减小图像尺寸 (--imgsz 416)
3. 使用 CPU 训练 (--device cpu)
