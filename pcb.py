from flask import Flask, request, jsonify
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime
import os
import uuid
import joblib
import numpy as np
from ultralytics import YOLO

# -----------------------------
# Flask basic config
# -----------------------------
app = Flask(__name__)

# SQLite DB file will be created here: quality_twin.db
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///quality_twin.db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db = SQLAlchemy(app)

# -----------------------------
# Upload folder (temp_uploads)
# -----------------------------
UPLOAD_FOLDER = "temp_uploads"
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER


# -----------------------------
# SQL MODELS
# -----------------------------
class Asset(db.Model):
    __tablename__ = "assets"

    asset_id = db.Column(db.String(64), primary_key=True)  # e.g. "PCB_001"
    product_type = db.Column(db.String(64), nullable=True)

    current_status = db.Column(db.String(32), nullable=True)   # OK / Defective / Rework
    current_stage = db.Column(db.String(64), nullable=True)    # manufacturing / incoming / outgoing
    last_actor = db.Column(db.String(32), nullable=True)       # manufacturer / supplier / auditor

    health_score = db.Column(db.Float, nullable=True)
    last_updated = db.Column(db.DateTime, nullable=True)

    inspections = db.relationship("Inspection", backref="asset", lazy=True)


class Inspection(db.Model):
    __tablename__ = "inspections"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    asset_id = db.Column(db.String(64), db.ForeignKey("assets.asset_id"), nullable=False)

    actor_role = db.Column(db.String(32), nullable=False)   # manufacturer / supplier / auditor
    stage = db.Column(db.String(64), nullable=False)        # production / incoming_inspection / outgoing_inspection

    status = db.Column(db.String(32), nullable=False)       # OK / Defective
    defect_type = db.Column(db.String(64), nullable=True)
    health_score = db.Column(db.Float, nullable=True)

    image_path = db.Column(db.String(256), nullable=True)   # where image is saved

    twin_hash = db.Column(db.String(128), nullable=True)    # Phase 3–4
    ipfs_cid = db.Column(db.String(128), nullable=True)     # Phase 4
    tx_hash = db.Column(db.String(128), nullable=True)      # Phase 4

    created_at = db.Column(db.DateTime, default=datetime.utcnow)


# -----------------------------
# Helper: health score (simple)
# -----------------------------
def compute_health_from_defect(status, defect_type=None, confidence=0.0):
    """
    Abhi simple rule:
    - OK  => high health
    - DEFECTIVE => lower health
    Baad me tum PDM model ka health_score bhi combine kar sakti ho.
    """
    if status == "OK":
        return 100.0
    if status == "DEFECTIVE" and defect_type:
        # confidence jitna high, health utna kam
        return max(20.0, 100.0 - confidence * 100)
    return 80.0


# -----------------------------
# PREDICTIVE MAINTENANCE MODEL
# -----------------------------
print("🔹 Loading Predictive Maintenance models...")
model_pdm = joblib.load("pcb_reflow_pdm_model.joblib")
line_encoder = joblib.load("line_type_encoder.joblib")


def get_risk_label_and_health(prob):
    # prob = failure ke hone ki probability (0-1)
    if prob < 0.3:
        return "LOW", int(100 - prob * 100)
    elif prob < 0.7:
        return "MEDIUM", int(100 - prob * 100)
    else:
        return "HIGH", int(100 - prob * 100)


@app.route("/predict_maintenance", methods=["POST"])
def predict_maintenance():
    """
    JSON input:
    {
      "ambient_temp": ...,
      "reflow_temp": ...,
      "conveyor_speed": ...,
      "motor_load": ...,
      "nozzle_wear": ...,
      "line_type": "L" / "M" / "H"
    }
    """
    data = request.get_json() or {}

    print("\n--- New /predict_maintenance request ---")
    print("RAW INPUT:", data)

    required = [
        "ambient_temp",
        "reflow_temp",
        "conveyor_speed",
        "motor_load",
        "nozzle_wear",
        "line_type"
    ]

    missing = [k for k in required if k not in data]
    if missing:
        print("Missing fields:", missing)
        return jsonify({"error": f"Missing field(s): {', '.join(missing)}"}), 400

    try:
        ambient_temp   = float(data["ambient_temp"])
        reflow_temp    = float(data["reflow_temp"])
        conveyor_speed = float(data["conveyor_speed"])
        motor_load     = float(data["motor_load"])
        nozzle_wear    = float(data["nozzle_wear"])
        line_type      = data["line_type"]          # string: "L" / "M" / "H"

        line_type_encoded = int(line_encoder.transform([line_type])[0])

        features = np.array([[
            ambient_temp,
            reflow_temp,
            conveyor_speed,
            motor_load,
            nozzle_wear,
            line_type_encoded
        ]])

        failure_prob = float(model_pdm.predict_proba(features)[0, 1])
        failure_pred = int(model_pdm.predict(features)[0])

        risk_label, health_score = get_risk_label_and_health(failure_prob)

        response = {
            "input": {
                "ambient_temp": ambient_temp,
                "reflow_temp": reflow_temp,
                "conveyor_speed": conveyor_speed,
                "motor_load": motor_load,
                "nozzle_wear": nozzle_wear,
                "line_type": line_type
            },
            "output": {
                "failure_probability": round(failure_prob, 4),
                "failure_predicted": failure_pred,   # 0 = no fail, 1 = fail
                "risk_label": risk_label,
                "health_score": health_score
            }
        }

        print("RESPONSE:", response)
        return jsonify(response)

    except Exception as e:
        print("ERROR in /predict_maintenance:", e)
        return jsonify({"error": str(e)}), 500


# -----------------------------
# PCB SURFACE DEFECT MODEL (YOLO)
# -----------------------------
def load_pcb_defect_model():
    """
    Different possible paths try karega.
    Jahan file mil gayi, waha se YOLO model load ho jayega.
    """
    candidate_paths = [
        "runs/detect/deeppcb_yolo_train/weights/best.pt",
        "runs/detect/deeppcb_yolo_train5/weights/best.pt",
        "runs/detect/deeppcb_yolo_train4/weights/best.pt",
        "runs/detect/deeppcb_yolo_train3/weights/best.pt",
        "runs/detect/deeppcb_yolo_train2/weights/best.pt",
        "yolov8s.pt",  # fallback
    ]

    for p in candidate_paths:
        if os.path.exists(p):
            print(f"🔹 Loading PCB defect model from: {p}")
            return YOLO(p)

    raise FileNotFoundError(
        "PCB YOLO weights nahi mile. load_pcb_defect_model() ke candidate_paths me sahi path add karo."
    )


print("🔹 Loading PCB defect model...")
pcb_defect_model = load_pcb_defect_model()

# DeepPCB classes (data.yaml se)
PCB_CLASS_NAMES = ["open", "short", "mousebite", "spur", "copper", "pin-hole"]


def run_pcb_defect_model(image_path):
    """
    Helper: image_path leke YOLO run karega,
    defects list banayega, aur:
    - status (OK / DEFECTIVE)
    - top_defect_type
    - top_confidence
    - detections list
    return karega.
    """
    results = pcb_defect_model(image_path)
    r = results[0]

    detections = []

    if hasattr(r, "boxes") and r.boxes is not None and len(r.boxes) > 0:
        boxes = r.boxes
        cls_list = boxes.cls.cpu().tolist()
        conf_list = boxes.conf.cpu().tolist()
        xyxy_list = boxes.xyxy.cpu().tolist()

        for cls_id, conf, box in zip(cls_list, conf_list, xyxy_list):
            cls_id = int(cls_id)
            if 0 <= cls_id < len(PCB_CLASS_NAMES):
                name = PCB_CLASS_NAMES[cls_id]
            else:
                name = f"class_{cls_id}"

            detections.append({
                "class_id": cls_id,
                "class_name": name,
                "confidence": round(float(conf), 4),
                "bbox_xyxy": [round(float(v), 1) for v in box]
            })

    status = "DEFECTIVE" if len(detections) > 0 else "OK"

    if detections:
        # sabse high confidence defect ko main defect maan lete hain
        top = max(detections, key=lambda d: d["confidence"])
        defect_type = top["class_name"]
        top_confidence = top["confidence"]
    else:
        defect_type = None
        top_confidence = 0.0

    return status, defect_type, top_confidence, detections


# -----------------------------
# Old style endpoint: /detect_pcb_defect
# -----------------------------
@app.route("/detect_pcb_defect", methods=["POST"])
def detect_pcb_defect():
    """
    Expect: Form-Data with key 'image' (file upload)
    Return: status (OK / DEFECTIVE) + list of detections
    """
    print("\n--- New /detect_pcb_defect request ---")

    if "image" not in request.files:
        return jsonify({"error": "No image file uploaded with key 'image'"}), 400

    file = request.files["image"]
    if file.filename == "":
        return jsonify({"error": "Empty filename"}), 400

    # temp folder me image save karo
    file_id = str(uuid.uuid4())
    img_path = os.path.join(app.config["UPLOAD_FOLDER"], file_id + ".png")
    file.save(img_path)

    print("Saved image to:", img_path)

    try:
        status, defect_type, top_conf, detections = run_pcb_defect_model(img_path)
    except Exception as e:
        print("ERROR running YOLO:", e)
        return jsonify({"error": f"YOLO inference failed: {e}"}), 500

    response = {
        "status": status,
        "defect_type": defect_type,
        "max_confidence": top_conf,
        "num_defects": len(detections),
        "detections": detections
    }

    print("PCB DEFECT RESPONSE:", response)
    return jsonify(response)


# -----------------------------
# Main INSPECTION endpoint (SUPPLY CHAIN)
# -----------------------------
@app.route("/inspect", methods=["POST"])
def inspect():
    """
    Supply chain + digital twin base endpoint:
    - form-data: asset_id, actor_role, stage, image
    - YOLO se status/defect nikalta hai
    - assets + inspections table update karta hai
    """
    asset_id = request.form.get("asset_id")
    actor_role = request.form.get("actor_role")      # manufacturer / supplier / auditor
    stage = request.form.get("stage")                # incoming / outgoing / etc.

    if not asset_id or not actor_role or not stage:
        return jsonify({"error": "asset_id, actor_role and stage are required"}), 400

    image = request.files.get("image")
    if not image:
        return jsonify({"error": "image file required"}), 400

    # 1) save image
    filename = f"{asset_id}_{datetime.utcnow().timestamp()}.png"
    image_path = os.path.join(app.config["UPLOAD_FOLDER"], filename)
    image.save(image_path)

    # 2) run YOLO defect model
    try:
        status, defect_type, confidence, detections = run_pcb_defect_model(image_path)
    except Exception as e:
        print("ERROR in run_pcb_defect_model:", e)
        return jsonify({"error": f"Defect model failed: {e}"}), 500

    # 3) health score (from defects)
    health_score = compute_health_from_defect(status, defect_type, confidence)

    # 4) update/insert in assets table
    asset = Asset.query.get(asset_id)
    now = datetime.utcnow()

    if not asset:
        asset = Asset(
            asset_id=asset_id,
            product_type="PCB",
        )
        db.session.add(asset)

    asset.current_status = status
    asset.current_stage = stage
    asset.last_actor = actor_role
    asset.health_score = health_score
    asset.last_updated = now

    # 5) insert into inspections table
    inspection = Inspection(
        asset_id=asset_id,
        actor_role=actor_role,
        stage=stage,
        status=status,
        defect_type=defect_type,
        health_score=health_score,
        image_path=image_path,
        twin_hash=None,
        ipfs_cid=None,
        tx_hash=None
    )
    db.session.add(inspection)
    db.session.commit()

    # 6) response (yahi se frontend ko supply chain + model info milega)
    return jsonify({
        "message": "inspection stored",
        "asset": {
            "asset_id": asset.asset_id,
            "current_status": asset.current_status,
            "current_stage": asset.current_stage,
            "last_actor": asset.last_actor,
            "health_score": asset.health_score,
            "last_updated": asset.last_updated.isoformat()
        },
        "inspection_id": inspection.id,
        "model_output": {
            "status": status,
            "defect_type": defect_type,
            "confidence": confidence,
            "num_defects": len(detections)
        }
    })


# -----------------------------
# Quick check endpoint – asset + history
# -----------------------------
@app.route("/assets/<asset_id>")
def get_asset(asset_id):
    asset = Asset.query.get(asset_id)
    if not asset:
        return jsonify({"error": "asset not found"}), 404

    inspections = (
        Inspection.query
        .filter_by(asset_id=asset_id)
        .order_by(Inspection.created_at)
        .all()
    )

    history = [
        {
            "id": ins.id,
            "actor_role": ins.actor_role,
            "stage": ins.stage,
            "status": ins.status,
            "defect_type": ins.defect_type,
            "health_score": ins.health_score,
            "time": ins.created_at.isoformat()
        }
        for ins in inspections
    ]

    return jsonify({
        "asset_id": asset.asset_id,
        "current_status": asset.current_status,
        "current_stage": asset.current_stage,
        "last_actor": asset.last_actor,
        "health_score": asset.health_score,
        "last_updated": asset.last_updated.isoformat() if asset.last_updated else None,
        "history": history
    })


# -----------------------------
# Home route
# -----------------------------
@app.route("/")
def home():
    return "VeriSync: AI + PCB Defect + PDM + Supply Chain API is running 🚀"


# -----------------------------
# Run app + create tables
# -----------------------------
if __name__ == "__main__":
    with app.app_context():
        db.create_all()   # create tables if not exist
    app.run(debug=True)
