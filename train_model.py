import pandas as pd
from sklearn.preprocessing import LabelEncoder
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, classification_report
import joblib

# 1) CSV load karo (ye wahi file hai jo tumne rename karke banayi)
df = pd.read_csv("data/pcb_maintenance_dataset.csv")   # file same folder me honi chahiye

# 2) line_type (L/M/H) ko numbers me convert karo
le = LabelEncoder()
df["line_type_encoded"] = le.fit_transform(df["line_type"])

# 3) Features (X) aur target (y) define karo
feature_cols = [
    "ambient_temp",
    "reflow_temp",
    "conveyor_speed",
    "motor_load",
    "nozzle_wear",
    "line_type_encoded"
]

X = df[feature_cols]
y = df["pcb_machine_failure"]   # 0 = no failure, 1 = failure

# 4) Train-test split
X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, random_state=42, stratify=y
)

# 5) Model banao aur train karo
model = RandomForestClassifier(
    n_estimators=200,
    random_state=42,
    n_jobs=-1
)
model.fit(X_train, y_train)

# 6) Performance check
y_pred = model.predict(X_test)
print("Accuracy:", accuracy_score(y_test, y_pred))
print("\nClassification report:\n", classification_report(y_test, y_pred))

# 7) Model & encoder save karo (backend me use hoga)
joblib.dump(model, "pcb_reflow_pdm_model.joblib")
joblib.dump(le, "line_type_encoder.joblib")

print("✅ Model & encoder saved successfully!")
