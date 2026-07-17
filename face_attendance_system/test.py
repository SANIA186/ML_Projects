"""
Run this FIRST before app.py to check everything is working.
    python test.py
"""
import sys, os

print("\n" + "="*55)
print("  FACEGUARD AI — SYSTEM CHECK")
print("="*55)

errors = []

# 1. Python version
print(f"\n[1] Python: {sys.version.split()[0]}", "✅" if sys.version_info >= (3,8) else "❌ Need 3.8+")

# 2. Folder structure
for folder in ["templates", "static/sounds", "images", "unknown_faces"]:
    exists = os.path.isdir(folder)
    print(f"[2] Folder '{folder}': {'✅ EXISTS' if exists else '❌ MISSING — create it!'}")
    if not exists:
        os.makedirs(folder, exist_ok=True)
        print(f"    ↳ Created automatically")

# 3. Required files
for f in ["templates/index.html", "attendance.py", "static/sounds/alarm.mp3"]:
    exists = os.path.isfile(f)
    print(f"[3] File '{f}': {'✅' if exists else '❌ MISSING'}")
    if not exists:
        errors.append(f"Missing file: {f}")

# 4. Images folder
imgs = [d for d in os.listdir("images") if os.path.isdir(os.path.join("images", d))] if os.path.isdir("images") else []
if imgs:
    print(f"[4] Face dataset: ✅ Found {len(imgs)} person(s): {imgs}")
else:
    print(f"[4] Face dataset: ⚠  images/ is empty — add sub-folders per person")
    print(f"    e.g.  images/Alice/photo1.jpg")

# 5. Libraries
libs = {
    "flask":      "Flask",
    "flask_cors": "Flask-CORS",
    "cv2":        "OpenCV",
    "numpy":      "NumPy",
}
for mod, name in libs.items():
    try:
        __import__(mod)
        print(f"[5] {name}: ✅")
    except ImportError:
        print(f"[5] {name}: ❌ Not installed  →  pip install {mod.replace('_','-')}")
        errors.append(f"Missing: {name}")

# 6. DeepFace (optional but needed for real recognition)
try:
    from deepface import DeepFace
    print(f"[6] DeepFace: ✅")
except ImportError:
    print(f"[6] DeepFace: ⚠  Not installed — will run in demo mode")
    print(f"    →  pip install deepface")

# 7. Camera test
print(f"[7] Camera test... ", end="", flush=True)
try:
    import cv2
    cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)
    if not cap.isOpened():
        cap = cv2.VideoCapture(0)
    if cap.isOpened():
        ret, _ = cap.read()
        cap.release()
        print("✅ Camera works!" if ret else "⚠  Opened but no frame")
    else:
        print("❌ Cannot open camera — check if another app is using it")
        errors.append("Camera not accessible")
except Exception as e:
    print(f"❌ Error: {e}")

# Summary
print("\n" + "="*55)
if errors:
    print("❌ FIX THESE ISSUES BEFORE RUNNING app.py:")
    for e in errors:
        print(f"   • {e}")
else:
    print("✅ ALL CHECKS PASSED — run:  python app.py")
    print("   Then open:  http://localhost:5000")
print("="*55 + "\n")
