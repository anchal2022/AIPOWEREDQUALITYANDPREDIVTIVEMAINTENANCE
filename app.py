from flask import Flask, request, jsonify
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime
import os
import uuid
import joblib
import numpy as np
import json
import hashlib
from ultralytics import YOLO
from flask_cors import CORS   # React ke liye
from dotenv import load_dotenv  # .env ke liye

# -----------------------------
# Load env vars from .env
# -----------------------------
load_dotenv()

# -----------------------------
# Flask basic config
# -----------------------------
app = Flask(__name__)
CORS(app)  # all origins allowed (simple demo ke liye)

# ==== DB CONFIG (SQLite fallback, Postgres/Neon from env) ====
BASE_DIR = os.path.abspath(os.path.dirname(__file__))
DB_PATH = os.path.join(BASE_DIR, "quality_twin.db")

DATABASE_URL = os.getenv("DATABASE_URL")

if DATABASE_URL:
    # Neon / Postgres use hoga
    print("🔗 Using DATABASE_URL (Postgres/Neon)")
    app.config["SQLALCHEMY_DATABASE_URI"] = DATABASE_URL
else:
    # Local SQLite fallback
    sqlite_uri = f"sqlite:///{DB_PATH}"
    print("💾 Using local SQLite:", sqlite_uri)
    app.config["SQLALCHEMY_DATABASE_URI"] = sqlite_uri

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

    current_status = db.Column(db.String(32), nullable=True)   # OK / DEFECTIVE / Rework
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

    status = db.Column(db.String(32), nullable=False)       # OK / DEFECTIVE
    defect_type = db.Column(db.String(64), nullable=True)
    health_score = db.Column(db.Float, nullable=True)

    image_path = db.Column(db.String(256), nullable=True)

    twin_hash = db.Column(db.String(128), nullable=True)    # digital twin ka hash
    ipfs_cid = db.Column(db.String(128), nullable=True)     # future (IPFS)
    tx_hash = db.Column(db.String(128), nullable=True)      # yaha block_hash store karenge

    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    # one-to-one / one-to-many relation to blocks (yaha simple 1 block per inspection assume)
    ledger_block = db.relationship("LedgerBlock", backref="inspection", uselist=False)


# ------------- BLOCKCHAIN LEDGER MODEL -------------
class LedgerBlock(db.Model):
    __tablename__ = "ledger_blocks"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    asset_id = db.Column(db.String(64), nullable=False)
    inspection_id = db.Column(db.Integer, db.ForeignKey("inspections.id"), nullable=False)

    prev_hash = db.Column(db.String(128), nullable=True)
    block_hash = db.Column(db.String(128), nullable=False)
    twin_hash = db.Column(db.String(128), nullable=False)

    created_at = db.Column(db.DateTime, default=datetime.utcnow)


# -----------------------------
# Helper: health score (simple)
# -----------------------------
def compute_health_from_defect(status, defect_type=None, confidence=0.0):
    if status == "OK":
        return 100.0
    if status == "DEFECTIVE" and defect_type:
        return max(20.0, 100.0 - confidence * 100)
    return 80.0


# -----------------------------
# PREDICTIVE MAINTENANCE MODEL
# -----------------------------
print("🔹 Loading Predictive Maintenance models...")
model_pdm = joblib.load("pcb_reflow_pdm_model.joblib")
line_encoder = joblib.load("line_type_encoder.joblib")


def get_risk_label_and_health(prob):
    if prob < 0.3:
        return "LOW", int(100 - prob * 100)
    elif prob < 0.7:
        return "MEDIUM", int(100 - prob * 100)
    else:
        return "HIGH", int(100 - prob * 100)

# predictive maintenance 
@app.route("/predict_maintenance", methods=["POST"])
def predict_maintenance():
    data = request.get_json() or {}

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
        return jsonify({"error": f"Missing field(s): {', '.join(missing)}"}), 400

    try:
        ambient_temp = float(data["ambient_temp"])
        reflow_temp = float(data["reflow_temp"])
        conveyor_speed = float(data["conveyor_speed"])
        motor_load = float(data["motor_load"])
        nozzle_wear = float(data["nozzle_wear"])
        line_type = data["line_type"]

        # ---------------------------------------
        # 🔥 FIX: Encode line type safely ("L/M/H")
        # ---------------------------------------
        try:
            line_type_encoded = int(line_encoder.transform([line_type])[0])
        except:
            mapping = {"L": 0, "M": 1, "H": 2}
            line_type_encoded = mapping.get(line_type, 0)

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

        return jsonify({
            "input": data,
            "output": {
                "failure_probability": round(failure_prob, 4),
                "failure_predicted": failure_pred,
                "risk_label": risk_label,
                "health_score": health_score
            }
        })

    except Exception as e:
        return jsonify({"error": str(e)}), 500



# -----------------------------
# PCB SURFACE DEFECT MODEL (YOLO)
# -----------------------------
def load_pcb_defect_model():
    candidate_paths = [
        "runs/detect/deeppcb_yolo_train/weights/best.pt",
        "runs/detect/deeppcb_yolo_train5/weights/best.pt",
        "runs/detect/deeppcb_yolo_train4/weights/best.pt",
        "runs/detect/deeppcb_yolo_train3/weights/best.pt",
        "runs/detect/deeppcb_yolo_train2/weights/best.pt",
        "yolov8s.pt",
    ]
    for p in candidate_paths:
        if os.path.exists(p):
            print(f"🔹 Loading PCB defect model from: {p}")
            return YOLO(p)
    raise FileNotFoundError("PCB YOLO weights not found in candidate paths.")


print("🔹 Loading PCB defect model...")
pcb_defect_model = load_pcb_defect_model()

PCB_CLASS_NAMES = ["open", "short", "mousebite", "spur", "copper", "pin-hole"]


def run_pcb_defect_model(image_path):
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
            name = PCB_CLASS_NAMES[cls_id] if 0 <= cls_id < len(PCB_CLASS_NAMES) else f"class_{cls_id}"

            detections.append({
                "class_id": cls_id,
                "class_name": name,
                "confidence": round(float(conf), 4),
                "bbox_xyxy": [round(float(v), 1) for v in box]
            })

    status = "DEFECTIVE" if len(detections) > 0 else "OK"

    if detections:
        top = max(detections, key=lambda d: d["confidence"])
        defect_type = top["class_name"]
        top_confidence = top["confidence"]
    else:
        defect_type = None
        top_confidence = 0.0

    return status, defect_type, top_confidence, detections


@app.route("/detect_pcb_defect", methods=["POST"])
def detect_pcb_defect():
    """
    Form-data: image (file)
    """
    if "image" not in request.files:
        return jsonify({"error": "No image file with key 'image'"}), 400

    file = request.files["image"]
    if file.filename == "":
        return jsonify({"error": "Empty filename"}), 400

    file_id = str(uuid.uuid4())
    img_path = os.path.join(app.config["UPLOAD_FOLDER"], file_id + ".png")
    file.save(img_path)

    try:
        status, defect_type, top_conf, detections = run_pcb_defect_model(img_path)
    except Exception as e:
        return jsonify({"error": f"YOLO inference failed: {e}"}), 500

    return jsonify({
        "status": status,
        "defect_type": defect_type,
        "max_confidence": top_conf,
        "num_defects": len(detections),
        "detections": detections
    })


# -----------------------------
# DIGITAL TWIN + BLOCKCHAIN HELPERS
# -----------------------------
def build_block_payload(prev_hash, inspection, twin_hash):
    """Block me kya-kya data hash hoga."""
    return {
        "asset_id": inspection.asset_id,
        "inspection_id": inspection.id,
        "actor_role": inspection.actor_role,
        "stage": inspection.stage,
        "status": inspection.status,
        "defect_type": inspection.defect_type,
        "health_score": inspection.health_score,
        "twin_hash": twin_hash,
        "prev_hash": prev_hash,
        "created_at": inspection.created_at.isoformat() if inspection.created_at else None,
    }


def compute_block_hash(prev_hash, inspection, twin_hash):
    payload = build_block_payload(prev_hash, inspection, twin_hash)
    payload_str = json.dumps(payload, sort_keys=True)
    return hashlib.sha256(payload_str.encode("utf-8")).hexdigest()


def create_block_for_inspection(asset_id, inspection, twin_hash):
    """
    Last block se prev_hash leke naya block banata hai.
    Block hash ledger me save hota hai + inspection.tx_hash me bhi.
    """
    last_block = LedgerBlock.query.order_by(LedgerBlock.id.desc()).first()
    prev_hash = last_block.block_hash if last_block else "GENESIS"

    block_hash = compute_block_hash(prev_hash, inspection, twin_hash)

    block = LedgerBlock(
        asset_id=asset_id,
        inspection_id=inspection.id,
        prev_hash=prev_hash,
        block_hash=block_hash,
        twin_hash=twin_hash,
        created_at=inspection.created_at or datetime.utcnow(),
    )
    db.session.add(block)

    # inspection me bhi link store kar do
    inspection.tx_hash = block_hash
    inspection.twin_hash = twin_hash

    return block


# -----------------------------
# Main INSPECTION endpoint (SUPPLY CHAIN + BLOCKCHAIN)
# -----------------------------
@app.route("/inspect", methods=["POST"])
def inspect():
    """
    Form-data:
      - asset_id
      - actor_role (manufacturer/supplier/auditor)
      - stage (incoming_inspection/production/outgoing_inspection)
      - image (file)
    """
    asset_id = request.form.get("asset_id")
    actor_role = request.form.get("actor_role")
    stage = request.form.get("stage")

    if not asset_id or not actor_role or not stage:
        return jsonify({"error": "asset_id, actor_role and stage are required"}), 400

    image = request.files.get("image")
    if not image:
        return jsonify({"error": "image file required"}), 400

    filename = f"{asset_id}_{datetime.utcnow().timestamp()}.png"
    image_path = os.path.join(app.config["UPLOAD_FOLDER"], filename)
    image.save(image_path)

    try:
        status, defect_type, confidence, detections = run_pcb_defect_model(image_path)
    except Exception as e:
        return jsonify({"error": f"Defect model failed: {e}"}), 500

    health_score = compute_health_from_defect(status, defect_type, confidence)

    asset = Asset.query.get(asset_id)
    now = datetime.utcnow()

    if not asset:
        asset = Asset(asset_id=asset_id, product_type="PCB")
        db.session.add(asset)

    asset.current_status = status
    asset.current_stage = stage
    asset.last_actor = actor_role
    asset.health_score = health_score
    asset.last_updated = now

    inspection = Inspection(
        asset_id=asset_id,
        actor_role=actor_role,
        stage=stage,
        status=status,
        defect_type=defect_type,
        health_score=health_score,
        image_path=image_path,
    )
    db.session.add(inspection)
    db.session.flush()  # id & created_at mil jaayega

    # Digital twin + blockchain block banaao
    twin, twin_hash = build_digital_twin(asset_id)
    block = create_block_for_inspection(asset_id, inspection, twin_hash)

    db.session.commit()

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
        },
        "digital_twin": {
            "twin_hash": twin_hash
        },
        "blockchain": {
            "block_id": block.id,
            "block_hash": block.block_hash,
            "prev_hash": block.prev_hash
        }
    })


# -----------------------------
# Supply chain history endpoint
# -----------------------------
@app.route("/assets/<asset_id>", methods=["GET"])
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
# Digital Twin builder
# -----------------------------
def build_digital_twin(asset_id):
    asset = Asset.query.get(asset_id)
    if not asset:
        return None, None

    inspections = (
        Inspection.query
        .filter_by(asset_id=asset_id)
        .order_by(Inspection.created_at)
        .all()
    )

    history = [
        {
            "actor_role": ins.actor_role,
            "stage": ins.stage,
            "status": ins.status,
            "defect_type": ins.defect_type,
            "health_score": ins.health_score,
            "time": ins.created_at.isoformat()
        }
        for ins in inspections
    ]

    twin = {
        "asset_id": asset.asset_id,
        "product_type": asset.product_type,
        "current": {
            "status": asset.current_status,
            "stage": asset.current_stage,
            "last_actor": asset.last_actor,
            "health_score": asset.health_score,
            "last_updated": asset.last_updated.isoformat() if asset.last_updated else None,
        },
        "history": history
    }

    twin_str = json.dumps(twin, sort_keys=True)
    twin_hash = hashlib.sha256(twin_str.encode("utf-8")).hexdigest()
    return twin, twin_hash


@app.route("/twin/<asset_id>", methods=["GET"])
def get_twin(asset_id):
    twin, twin_hash = build_digital_twin(asset_id)
    if twin is None:
        return jsonify({"error": "asset not found"}), 404

    twin["twin_hash"] = twin_hash
    return jsonify(twin)


# -----------------------------
# BLOCKCHAIN ENDPOINTS
# -----------------------------
@app.route("/blockchain", methods=["GET"])
def get_blockchain():
    blocks = LedgerBlock.query.order_by(LedgerBlock.id).all()
    chain = [
        {
            "id": b.id,
            "asset_id": b.asset_id,
            "inspection_id": b.inspection_id,
            "prev_hash": b.prev_hash,
            "block_hash": b.block_hash,
            "twin_hash": b.twin_hash,
            "created_at": b.created_at.isoformat() if b.created_at else None,
        }
        for b in blocks
    ]
    return jsonify({"length": len(chain), "chain": chain})


@app.route("/blockchain/<asset_id>", methods=["GET"])
def get_blockchain_for_asset(asset_id):
    blocks = (
        LedgerBlock.query
        .filter_by(asset_id=asset_id)
        .order_by(LedgerBlock.id)
        .all()
    )
    chain = [
        {
            "id": b.id,
            "asset_id": b.asset_id,
            "inspection_id": b.inspection_id,
            "prev_hash": b.prev_hash,
            "block_hash": b.block_hash,
            "twin_hash": b.twin_hash,
            "created_at": b.created_at.isoformat() if b.created_at else None,
        }
        for b in blocks
    ]
    return jsonify({"asset_id": asset_id, "length": len(chain), "chain": chain})


@app.route("/verify_blockchain", methods=["GET"])
def verify_blockchain():
    """
    Puri chain ko re-calculate karke dekhta hai:
    - prev_hash chain sahi hai?
    - block_hash recompute karke stored hash se match karta hai?
    """
    blocks = LedgerBlock.query.order_by(LedgerBlock.id).all()
    if not blocks:
        return jsonify({"valid": True, "length": 0, "message": "No blocks yet."})

    prev_hash = "GENESIS"

    for b in blocks:
        inspection = Inspection.query.get(b.inspection_id)
        if not inspection:
            return jsonify({
                "valid": False,
                "error": f"Missing inspection {b.inspection_id} for block {b.id}",
            })

        expected_hash = compute_block_hash(prev_hash, inspection, b.twin_hash)

        if b.prev_hash != prev_hash or b.block_hash != expected_hash:
            return jsonify({
                "valid": False,
                "failed_block_id": b.id,
                "expected_prev_hash": prev_hash,
                "stored_prev_hash": b.prev_hash,
                "expected_hash": expected_hash,
                "stored_hash": b.block_hash,
            })

        prev_hash = b.block_hash

    return jsonify({"valid": True, "length": len(blocks)})


# -----------------------------
# Home route
# -----------------------------
@app.route("/", methods=["GET"])
def home():
    return "VeriSync backend is running 🚀"


# -----------------------------
# Create DB tables on import
# -----------------------------
with app.app_context():
    db.create_all()
    if DATABASE_URL:
        print("✅ DB READY ON (Postgres/Neon):", DATABASE_URL)
    else:
        print("✅ DB READY AT SQLite:", DB_PATH, "| EXISTS:", os.path.exists(DB_PATH))


# -----------------------------
# Run app
# -----------------------------
if __name__ == "__main__":
    app.run(debug=True)
