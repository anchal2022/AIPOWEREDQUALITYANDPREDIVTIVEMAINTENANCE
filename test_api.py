import requests

url = "http://127.0.0.1:5000/predict_maintenance"

payload = {
    "ambient_temp": 298.5,
    "reflow_temp": 310.2,
    "conveyor_speed": 1500,
    "motor_load": 45.0,
    "nozzle_wear": 120,
    "line_type": "M"     # L / M / H
}

res = requests.post(url, json=payload)
print(res.status_code)
print(res.json())
