"""
YOLOv8 车牌检测模型训练脚本

使用 CCPD2020 数据集训练车牌检测模型，训练完成后自动保存到 models/ 目录
"""

import os
import argparse
from pathlib import Path
from datetime import datetime


def train_yolov8(
    dataset_yaml,
    model_name="yolov8n.pt",
    epochs=100,
    imgsz=640,
    batch=16,
    device="",
    project="runs/train",
    name="license_plate",
    output_model_path=None,
):
    """训练 YOLOv8 车牌检测模型

    Args:
        dataset_yaml: 数据集配置文件路径
        model_name: 预训练模型名称 (yolov8n/s/m/l/x.pt)
        epochs: 训练轮数
        imgsz: 输入图像尺寸
        batch: 批大小
        device: 训练设备 ('' 自动, 'cpu', '0', '0,1')
        project: 项目保存目录
        name: 实验名称
        output_model_path: 输出模型路径，默认保存到 models/license_plate_detector.pt
    """
    print("=" * 60)
    print("YOLOv8 车牌检测模型训练")
    print("=" * 60)

    if output_model_path is None:
        base_dir = Path(os.path.dirname(os.path.abspath(__file__)))
        output_model_path = base_dir / "models" / "license_plate_detector.pt"

    output_model_path = Path(output_model_path)
    output_model_path.parent.mkdir(parents=True, exist_ok=True)

    try:
        from ultralytics import YOLO
    except ImportError:
        print("[ERROR] 请先安装 ultralytics:")
        print("        pip install ultralytics")
        return False

    print(f"\n[INFO] 加载预训练模型: {model_name}")
    model = YOLO(model_name)

    print(f"[INFO] 数据集配置: {dataset_yaml}")
    print(f"[INFO] 训练参数:")
    print(f"  模型: {model_name}")
    print(f"  轮数: {epochs}")
    print(f"  图像尺寸: {imgsz}")
    print(f"  批大小: {batch}")
    print(f"  设备: {device or '自动'}")

    train_kwargs = {
        "data": dataset_yaml,
        "epochs": epochs,
        "imgsz": imgsz,
        "batch": batch,
        "project": project,
        "name": name,
        "patience": 20,
        "save": True,
        "save_period": 10,
        "cache": False,
        "device": device if device else None,
        "workers": 8,
        "pretrained": True,
        "optimizer": "auto",
        "verbose": True,
        "seed": 42,
        "deterministic": True,
        "single_cls": False,
        "rect": False,
        "cos_lr": False,
        "close_mosaic": 10,
        "resume": False,
        "amp": True,
        "fraction": 1.0,
        "profile": False,
        "overlap_mask": True,
        "mask_ratio": 4,
        "dropout": 0.0,
        "max_det": 300,
        "vid_stride": 1,
        "stream_buffer": False,
        "visualize": False,
        "augment": False,
        "agnostic_nms": False,
        "classes": None,
        "retina_masks": False,
    }

    print(f"\n[INFO] 开始训练...")
    print("-" * 60)

    results = model.train(**train_kwargs)

    print("-" * 60)
    print(f"\n[INFO] 训练完成!")

    best_model_path = Path(results.save_dir) / "weights" / "best.pt"

    if best_model_path.exists():
        print(f"[INFO] 最佳模型: {best_model_path}")

        import shutil
        shutil.copy2(best_model_path, output_model_path)
        print(f"[INFO] 模型已保存到: {output_model_path}")

        print(f"\n[INFO] 模型训练完成，可以在主程序中使用!")
        print(f"[INFO] 模型路径: {output_model_path}")
    else:
        print(f"[WARNING] 未找到最佳模型，查找所有权重文件...")
        weights_dir = Path(results.save_dir) / "weights"
        if weights_dir.exists():
            for pt_file in weights_dir.glob("*.pt"):
                print(f"  找到: {pt_file}")
                shutil.copy2(pt_file, output_model_path.parent / pt_file.name)
                print(f"  已保存到: {output_model_path.parent / pt_file.name}")

    print("\n[INFO] 训练指标:")
    if hasattr(results, 'results_dict'):
        for key, value in results.results_dict.items():
            print(f"  {key}: {value:.4f}")

    return True


def export_to_onnx(model_path, output_path=None):
    """导出模型为 ONNX 格式

    Args:
        model_path: PyTorch 模型路径
        output_path: ONNX 输出路径
    """
    try:
        from ultralytics import YOLO
    except ImportError:
        print("[ERROR] 请先安装 ultralytics")
        return False

    model_path = Path(model_path)
    if not model_path.exists():
        print(f"[ERROR] 模型文件不存在: {model_path}")
        return False

    if output_path is None:
        output_path = model_path.with_suffix(".onnx")

    print(f"[INFO] 导出模型为 ONNX 格式...")
    model = YOLO(str(model_path))
    model.export(format="onnx", imgsz=640, simplify=True)
    print(f"[INFO] ONNX 模型已保存: {output_path}")
    return True


def main():
    parser = argparse.ArgumentParser(
        description="YOLOv8 车牌检测模型训练脚本"
    )
    parser.add_argument(
        "--dataset",
        type=str,
        default=r"e:\LLMcode\License recognition\datasets\ccpd_yolo\dataset.yaml",
        help="数据集配置文件路径 (dataset.yaml)",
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
        help="训练轮数 (默认: 100)",
    )
    parser.add_argument(
        "--imgsz",
        type=int,
        default=640,
        help="输入图像尺寸 (默认: 640)",
    )
    parser.add_argument(
        "--batch",
        type=int,
        default=16,
        help="批大小 (默认: 16)",
    )
    parser.add_argument(
        "--device",
        type=str,
        default="",
        help="训练设备: '' 自动, 'cpu', '0', '0,1'",
    )
    parser.add_argument(
        "--output",
        type=str,
        default=None,
        help="输出模型路径 (默认: models/license_plate_detector.pt)",
    )
    parser.add_argument(
        "--export-onnx",
        action="store_true",
        help="训练完成后导出 ONNX 模型",
    )

    args = parser.parse_args()

    success = train_yolov8(
        dataset_yaml=args.dataset,
        model_name=args.model,
        epochs=args.epochs,
        imgsz=args.imgsz,
        batch=args.batch,
        device=args.device,
        output_model_path=args.output,
    )

    if success and args.export_onnx:
        base_dir = Path(os.path.dirname(os.path.abspath(__file__)))
        model_path = Path(args.output) if args.output else base_dir / "models" / "license_plate_detector.pt"
        export_to_onnx(model_path)

    return 0 if success else 1


if __name__ == "__main__":
    exit(main())
