import requests

url = "http://127.0.0.1:5000/detect_pcb_defect"

# yaha apni test image ka path do:
image_path = "data/deeppcb_yolo/images/test/00041200_test.jpg"

with open(image_path, "rb") as f:
    files = {"image": f}
    res = requests.post(url, files=files)

print(res.status_code)
print(res.json())
