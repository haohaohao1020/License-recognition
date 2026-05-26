"""
一键训练脚本

自动完成: 数据集准备 -> YOLOv8 模型训练 -> 模型保存

使用方法:
    python train_all.py

可选参数:
    python train_all.py --epochs 50 --model yolov8s.pt
    python train_all.py --source <CCPD数据集路径> --output <输出路径>
"""

import os
import sys
import argparse
from pathlib import Path


def check_dependencies():
    """检查依赖是否安装"""
    missing = []

    try:
        import cv2
    except ImportError:
        missing.append("opencv-python")

    try:
        import numpy
    except ImportError:
        missing.append("numpy")

    try:
        from ultralytics import YOLO
    except ImportError:
        missing.append("ultralytics")

    try:
        from tqdm import tqdm
    except ImportError:
        missing.append("tqdm")

    if missing:
        print("[ERROR] 以下依赖未安装:")
        for pkg in missing:
            print(f"  - {pkg}")
        print("\n请运行: pip install " + " ".join(missing))
        return False

    return True


def run_data_preparation(source_dir, output_dir, train_ratio=0.8, val_ratio=0.1, test_ratio=0.1):
    """运行数据集准备"""
    print("\n" + "=" * 60)
    print("步骤 1/2: 数据集准备")
    print("=" * 60)

    from prepare_dataset import prepare_yolo_dataset

    success = prepare_yolo_dataset(
        source_dir=source_dir,
        output_dir=output_dir,
        train_ratio=train_ratio,
        val_ratio=val_ratio,
        test_ratio=test_ratio,
    )

    if not success:
        print("[ERROR] 数据集准备失败!")
        return None

    dataset_yaml = os.path.join(output_dir, "dataset.yaml")
    if not os.path.exists(dataset_yaml):
        print(f"[ERROR] 数据集配置文件不存在: {dataset_yaml}")
        return None

    return dataset_yaml


def run_training(dataset_yaml, model_name="yolov8n.pt", epochs=100, imgsz=640, batch=16, device=""):
    """运行模型训练"""
    print("\n" + "=" * 60)
    print("步骤 2/2: 模型训练")
    print("=" * 60)

    from train_yolo import train_yolov8

    success = train_yolov8(
        dataset_yaml=dataset_yaml,
        model_name=model_name,
        epochs=epochs,
        imgsz=imgsz,
        batch=batch,
        device=device,
    )

    return success


def main():
    parser = argparse.ArgumentParser(
        description="一键训练脚本: 数据准备 + 模型训练"
    )
    parser.add_argument(
        "--source",
        type=str,
        default=r"e:\LLMcode\License recognition\resources\CCPD2020",
        help="CCPD2020 数据集目录路径",
    )
    parser.add_argument(
        "--dataset-output",
        type=str,
        default=r"e:\LLMcode\License recognition\datasets\ccpd_yolo",
        help="YOLOv8 格式数据集输出目录",
    )
    parser.add_argument(
        "--model",
        type=str,
        default="yolov8n.pt",
        help="预训练模型 (yolov8n/s/m/l/x.pt)",
    )
    parser.add_argument(
        "--epochs",
        type=int,
        default=100,
        help="训练轮数",
    )
    parser.add_argument(
        "--imgsz",
        type=int,
        default=640,
        help="输入图像尺寸",
    )
    parser.add_argument(
        "--batch",
        type=int,
        default=16,
        help="批大小",
    )
    parser.add_argument(
        "--device",
        type=str,
        default="",
        help="训练设备: '' 自动, 'cpu', '0', '0,1'",
    )
    parser.add_argument(
        "--skip-prepare",
        action="store_true",
        help="跳过数据准备，直接训练 (需已存在数据集)",
    )

    args = parser.parse_args()

    print("=" * 60)
    print("车牌检测模型一键训练")
    print("=" * 60)
    print(f"数据集路径: {args.source}")
    print(f"预训练模型: {args.model}")
    print(f"训练轮数: {args.epochs}")
    print(f"批大小: {args.batch}")
    print(f"设备: {args.device or '自动'}")

    if not check_dependencies():
        print("\n[ERROR] 缺少必要依赖，请先安装依赖!")
        return 1

    dataset_yaml = None

    if args.skip_prepare:
        dataset_yaml = os.path.join(args.dataset_output, "dataset.yaml")
        if not os.path.exists(dataset_yaml):
            print(f"[ERROR] 数据集配置文件不存在: {dataset_yaml}")
            print("[INFO] 请先运行数据集准备，或使用 --source 指定数据集路径")
            return 1
        print(f"[INFO] 跳过数据准备，使用已有数据集: {dataset_yaml}")
    else:
        if not os.path.exists(args.source):
            print(f"[ERROR] 数据集目录不存在: {args.source}")
            print("[INFO] 请使用 --source 指定 CCPD2020 数据集路径")
            return 1

        dataset_yaml = run_data_preparation(
            source_dir=args.source,
            output_dir=args.dataset_output,
        )

        if dataset_yaml is None:
            print("[ERROR] 数据集准备失败!")
            return 1

    success = run_training(
        dataset_yaml=dataset_yaml,
        model_name=args.model,
        epochs=args.epochs,
        imgsz=args.imgsz,
        batch=args.batch,
        device=args.device,
    )

    if success:
        print("\n" + "=" * 60)
        print("[SUCCESS] 训练完成!")
        print("=" * 60)
        print("\n模型已保存到: models/license_plate_detector.pt")
        print("现在可以运行主程序使用训练好的模型:")
        print("  python main.py")
    else:
        print("\n[ERROR] 训练失败!")
        return 1

    return 0


if __name__ == "__main__":
    exit(main())
