#!/usr/bin/env python3
"""
YOLOv8 training + evaluation on DeepPCB (converted to YOLO format).

Usage:
  pip install ultralytics==8.*
  python train_yolo_deeppcb.py --data_dir ./deeppcb_yolo --model yolov8s.pt --epochs 100 --imgsz 640 --batch 16

What it does:
  1) Trains on deeppcb_yolo/data.yaml (images/train|val, labels/...)
  2) Validates on val during training
  3) Evaluates on the TEST split after training (mAP, PR curves, confusion matrix)
  4) Runs a quick inference on a few test images
  5) Exports best weights to ONNX (optional)

Outputs (Ultralytics default):
  runs/detect/train_*/        # training logs, best.pt, plots
  runs/detect/val_*/          # validation/test plots (PR curve, confusion matrix, etc.)
  runs/detect/predict_*       # sample predictions from test images
"""

import argparse, os, random, shutil
from pathlib import Path

def get_args():
    p = argparse.ArgumentParser()
    p.add_argument("--data_dir", default="deeppcb_yolo", help="Folder with data.yaml and images/labels subdirs")
    p.add_argument("--model", default="yolov8s.pt", help="YOLOv8 model or checkpoint (yolov8n/s/m/l/x.pt)")
    p.add_argument("--epochs", type=int, default=5)
    p.add_argument("--imgsz", type=int, default=640)
    p.add_argument("--batch", type=int, default=16)
    p.add_argument("--device", default=None, help="cuda device like 0 or 0,1 or 'cpu'")
    p.add_argument("--project", default="runs/detect", help="Ultralytics project dir")
    p.add_argument("--name", default="deeppcb_yolo_train", help="Run name")
    p.add_argument("--export_onnx", action="store_true", help="Export best model to ONNX after training")
    return p.parse_args()

args = get_args()

from ultralytics import YOLO

data_yaml = str(Path(args.data_dir) / "data.yaml")
assert Path(data_yaml).exists(), f"data.yaml not found at {data_yaml}"

# 1) Train
model = YOLO(args.model)
train_results = model.train(
    data=data_yaml,
    epochs=args.epochs,
    imgsz=args.imgsz,
    batch=args.batch,
    device=args.device,
    project=args.project,
    name=args.name,
    plots=True,
)

# Path to best weights
best_pt = Path(train_results.save_dir) / "weights" / "best.pt"
print(f"[INFO] Best weights: {best_pt}")

# 2) Evaluate on TEST split explicitly (separate from val)
test_results = model.val(
    data=data_yaml,
    imgsz=args.imgsz,
    device=args.device,
    project=args.project,
    name=f"{args.name}_test",
    split="test",
    verbose=True,
    plots=True,
)
print("[INFO] Test metrics:", test_results)

# 3) Quick inference preview on a few test images
test_images_dir = Path(args.data_dir) / "images" / "test"
sample_imgs = sorted(test_images_dir.glob("*.jpg"))[:20]
if not sample_imgs:
    sample_imgs = sorted(test_images_dir.glob("*.*"))[:20]
if sample_imgs:
    predict_dir = f"{args.project}/predict_{args.name}"
    model.predict(
        source=[str(p) for p in sample_imgs[:10]],
        imgsz=args.imgsz,
        device=args.device,
        project=args.project,
        name=f"predict_{args.name}",
        save=True,
        conf=0.25,
        save_conf=True,
        line_width=1,
    )
    print(f"[INFO] Saved sample predictions to {predict_dir}")

# 4) Optional: export to ONNX
if args.export_onnx and best_pt.exists():
    export_model = YOLO(str(best_pt))
    export_model.export(format="onnx", dynamic=True, opset=12)
    print("[INFO] Exported ONNX model created next to best.pt")
