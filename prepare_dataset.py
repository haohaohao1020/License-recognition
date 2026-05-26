"""
CCPD2020 车牌检测数据集转换工具

将 CCPD 数据集转换为 YOLOv8 格式，用于训练车牌检测模型

CCPD 文件名格式:
    <serial>-<h_tilt>_<v_tilt>-<x1>&<y1>_<x2>&<y2>-<vertices>-<attrs>-<province>-<letter>-<number>.jpg

其中 bbox 部分: x1&y1_x2&y2 表示车牌左上角和右下角坐标
"""

import os
import re
import shutil
import random
import argparse
from pathlib import Path
from collections import defaultdict

import cv2
import numpy as np
from tqdm import tqdm


PROVINCES = [
    "京", "津", "沪", "渝", "冀", "豫", "云", "辽", "黑", "湘",
    "鄂", "赣", "皖", "粤", "桂", "琼", "川", "贵", "云", "藏",
    "陕", "甘", "青", "宁", "新", "蒙", "晋", "吉", "闽",
]

PLATE_TYPES = {
    "blue_plate": 0,
    "green_plate": 1,
    "yellow_plate": 2,
    "new_energy": 3,
}


def parse_ccpd_filename(filename):
    """解析 CCPD 文件名，提取车牌边界框和类型

    Returns:
        dict: {"bbox": [x1, y1, x2, y2], "plate_type": str, "province": str}
              失败时返回 None
    """
    try:
        stem = Path(filename).stem
        parts = stem.split("-")

        if len(parts) < 7:
            return None

        bbox_part = parts[2]
        bbox_match = re.match(r"(\d+)&(\d+)_(\d+)&(\d+)", bbox_part)
        if not bbox_match:
            return None

        x1, y1, x2, y2 = map(int, bbox_match.groups())

        if x1 >= x2 or y1 >= y2:
            return None

        attrs_part = parts[4]
        attrs = attrs_part.split("_")

        plate_type = "blue_plate"
        if len(attrs) >= 4:
            try:
                brightness = int(attrs[0])
                if brightness < 50:
                    plate_type = "green_plate"
            except ValueError:
                pass

        province_code = None
        if len(parts) >= 6:
            try:
                province_idx = int(parts[5])
                if 0 <= province_idx < len(PROVINCES):
                    province_code = PROVINCES[province_idx]
            except (ValueError, IndexError):
                pass

        return {
            "bbox": [x1, y1, x2, y2],
            "plate_type": plate_type,
            "province": province_code,
        }

    except Exception as e:
        return None


def convert_bbox_to_yolo(bbox, img_width, img_height):
    """将 CCPD 边界框转换为 YOLO 格式

    YOLO 格式: class_id center_x center_y width height (归一化 0-1)

    Args:
        bbox: [x1, y1, x2, y2]
        img_width: 图像宽度
        img_height: 图像高度

    Returns:
        list: [center_x, center_y, width, height] (归一化)
    """
    x1, y1, x2, y2 = bbox

    center_x = (x1 + x2) / 2.0 / img_width
    center_y = (y1 + y2) / 2.0 / img_height
    width = (x2 - x1) / img_width
    height = (y2 - y1) / img_height

    center_x = max(0.0, min(1.0, center_x))
    center_y = max(0.0, min(1.0, center_y))
    width = max(0.0, min(1.0, width))
    height = max(0.0, min(1.0, height))

    return [center_x, center_y, width, height]


def find_ccpd_images(data_dir):
    """查找 CCPD 数据集中的所有图片

    Args:
        data_dir: CCPD 数据集根目录

    Returns:
        list: 图片文件路径列表
    """
    extensions = {".jpg", ".jpeg", ".png", ".bmp"}
    image_paths = []

    if not os.path.exists(data_dir):
        print(f"[ERROR] 数据集目录不存在: {data_dir}")
        return image_paths

    for root, _, files in os.walk(data_dir):
        for f in files:
            ext = Path(f).suffix.lower()
            if ext in extensions:
                image_paths.append(os.path.join(root, f))

    print(f"[INFO] 找到 {len(image_paths)} 张图片")
    return image_paths


def prepare_yolo_dataset(
    source_dir, output_dir, train_ratio=0.8, val_ratio=0.1, test_ratio=0.1
):
    """准备 YOLOv8 格式的数据集

    Args:
        source_dir: CCPD 数据集源目录
        output_dir: 输出目录
        train_ratio: 训练集比例
        val_ratio: 验证集比例
        test_ratio: 测试集比例
    """
    print("=" * 60)
    print("CCPD2020 -> YOLOv8 数据集转换工具")
    print("=" * 60)

    image_paths = find_ccpd_images(source_dir)
    if not image_paths:
        print("[ERROR] 未找到任何图片文件")
        return False

    random.shuffle(image_paths)

    total = len(image_paths)
    train_end = int(total * train_ratio)
    val_end = train_end + int(total * val_ratio)

    train_images = image_paths[:train_end]
    val_images = image_paths[train_end:val_end]
    test_images = image_paths[val_end:]

    print(f"\n[INFO] 数据集划分:")
    print(f"  训练集: {len(train_images)} 张 ({train_ratio*100:.0f}%)")
    print(f"  验证集: {len(val_images)} 张 ({val_ratio*100:.0f}%)")
    print(f"  测试集: {len(test_images)} 张 ({test_ratio*100:.0f}%)")

    splits = {
        "train": train_images,
        "val": val_images,
        "test": test_images,
    }

    stats = defaultdict(int)
    error_count = 0

    for split_name, split_images in splits.items():
        print(f"\n[INFO] 处理 {split_name} 集...")

        images_dir = os.path.join(output_dir, "images", split_name)
        labels_dir = os.path.join(output_dir, "labels", split_name)

        os.makedirs(images_dir, exist_ok=True)
        os.makedirs(labels_dir, exist_ok=True)

        for img_path in tqdm(split_images, desc=split_name):
            try:
                img = cv2.imdecode(
                    np.fromfile(img_path, dtype=np.uint8), cv2.IMREAD_COLOR
                )
                if img is None:
                    error_count += 1
                    continue

                h, w = img.shape[:2]

                annotation = parse_ccpd_filename(os.path.basename(img_path))
                if annotation is None:
                    error_count += 1
                    continue

                bbox = annotation["bbox"]
                plate_type = annotation["plate_type"]
                class_id = PLATE_TYPES.get(plate_type, 0)

                yolo_bbox = convert_bbox_to_yolo(bbox, w, h)

                img_name = os.path.basename(img_path)
                label_name = Path(img_name).stem + ".txt"

                img_dst = os.path.join(images_dir, img_name)
                label_dst = os.path.join(labels_dir, label_name)

                shutil.copy2(img_path, img_dst)

                with open(label_dst, "w", encoding="utf-8") as f:
                    f.write(f"{class_id} {' '.join(f'{v:.6f}' for v in yolo_bbox)}\n")

                stats[split_name] += 1
                stats[f"{split_name}_{plate_type}"] += 1

            except Exception as e:
                error_count += 1
                continue

    print("\n" + "=" * 60)
    print("[INFO] 转换完成!")
    print(f"  成功转换: {sum(stats.get(s, 0) for s in ['train', 'val', 'test'])} 张")
    print(f"  失败/跳过: {error_count} 张")
    print(f"\n  按类型统计:")
    for plate_type, type_id in sorted(PLATE_TYPES.items(), key=lambda x: x[1]):
        count = sum(stats.get(f"{s}_{plate_type}", 0) for s in ["train", "val", "test"])
        print(f"    {plate_type}: {count} 张")

    dataset_yaml = os.path.join(output_dir, "dataset.yaml")
    _create_dataset_yaml(dataset_yaml, output_dir)

    print(f"\n[INFO] 数据集配置文件已生成: {dataset_yaml}")
    print("=" * 60)

    return True


def _create_dataset_yaml(yaml_path, dataset_dir):
    """生成 YOLOv8 数据集配置文件"""
    content = f"""# CCPD2020 车牌检测数据集
# 生成时间: 自动生成

path: {dataset_dir}
train: images/train
val: images/val
test: images/test

names:
  0: blue_plate
  1: green_plate
  2: yellow_plate
  3: new_energy
"""
    with open(yaml_path, "w", encoding="utf-8") as f:
        f.write(content)


def main():
    parser = argparse.ArgumentParser(
        description="CCPD2020 车牌检测数据集转换工具"
    )
    parser.add_argument(
        "--source",
        type=str,
        default=r"e:\LLMcode\License recognition\resources\CCPD2020",
        help="CCPD2020 数据集目录路径",
    )
    parser.add_argument(
        "--output",
        type=str,
        default=r"e:\LLMcode\License recognition\datasets\ccpd_yolo",
        help="YOLOv8 格式数据集输出目录",
    )
    parser.add_argument(
        "--train-ratio",
        type=float,
        default=0.8,
        help="训练集比例 (默认: 0.8)",
    )
    parser.add_argument(
        "--val-ratio",
        type=float,
        default=0.1,
        help="验证集比例 (默认: 0.1)",
    )
    parser.add_argument(
        "--test-ratio",
        type=float,
        default=0.1,
        help="测试集比例 (默认: 0.1)",
    )

    args = parser.parse_args()

    total_ratio = args.train_ratio + args.val_ratio + args.test_ratio
    if abs(total_ratio - 1.0) > 0.001:
        print(f"[WARNING] 数据集比例总和为 {total_ratio}，自动归一化...")
        args.train_ratio /= total_ratio
        args.val_ratio /= total_ratio
        args.test_ratio /= total_ratio

    success = prepare_yolo_dataset(
        source_dir=args.source,
        output_dir=args.output,
        train_ratio=args.train_ratio,
        val_ratio=args.val_ratio,
        test_ratio=args.test_ratio,
    )

    if success:
        print("\n[SUCCESS] 数据集准备完成!")
        print(f"  数据集路径: {args.output}")
        print(f"  配置文件: {os.path.join(args.output, 'dataset.yaml')}")
        print("\n  接下来可以运行训练脚本:")
        print(f"  python train_yolo.py --dataset {os.path.join(args.output, 'dataset.yaml')}")
    else:
        print("\n[FAILED] 数据集准备失败!")
        return 1

    return 0


if __name__ == "__main__":
    exit(main())
