# DeepPCB – YOLOv8 VS Code Starter

This repo is a plug‑and‑play training setup for the **DeepPCB** dataset converted to YOLO format.

## Project Tree
```
.
├─ data/
│  └─ deeppcb_yolo/
│     ├─ data.yaml
│     ├─ images/
│     │  ├─ train/  *.jpg
│     │  ├─ val/    *.jpg
│     │  └─ test/   *.jpg
│     └─ labels/
│        ├─ train/  *.txt   # YOLO: cls x_center y_center w h (normalized)
│        ├─ val/    *.txt
│        └─ test/   *.txt
├─ train_yolo_deeppcb.py     # training + test evaluation + sample predictions
└─ README.md
```

## Quickstart (VS Code Terminal)
```bash
pip install "ultralytics==8.*"
python train_yolo_deeppcb.py --data_dir data/deeppcb_yolo --model yolov8s.pt --epochs 100 --imgsz 640 --batch 16
```
- Best weights → `runs/detect/**/weights/best.pt`
- Test metrics + plots (PR, confusion matrix) are saved under `runs/detect/*_test/`
- Sample predictions from test images → `runs/detect/predict_*`

## Classes (0–5)
`open, short, mousebite, spur, copper, pin-hole`

> Images are 640×640; `--imgsz 640` keeps native resolution.