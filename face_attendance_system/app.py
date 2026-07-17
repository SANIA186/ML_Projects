from flask import Flask, render_template, Response, jsonify, send_file, request
from flask_cors import CORS
import cv2
import csv
import os
import threading
import time
import numpy as np
from datetime import datetime
from collections import Counter

try:
    from deepface import DeepFace
    DEEPFACE_AVAILABLE = True
    print("✅ DeepFace loaded")
except Exception as e:
    DEEPFACE_AVAILABLE = False
    print("❌ DeepFace failed to load")
    print("Actual error:", e)

from attendance import mark_attendance, get_all_records

app  = Flask(__name__)
CORS(app)

DATASET_PATH   = "images"
UNKNOWN_PATH   = "unknown_faces"
ATTENDANCE_CSV = "attendance.csv"

os.makedirs(UNKNOWN_PATH, exist_ok=True)
os.makedirs(DATASET_PATH, exist_ok=True)

# ===== Reset attendance file on every application start =====
with open(ATTENDANCE_CSV, "w", newline="") as f:
    writer = csv.writer(f)
    writer.writerow(["Name", "Date", "CheckIn", "CheckOut"])
# ============================================================

face_cascade = cv2.CascadeClassifier(
    cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
)

lock = threading.Lock()

state = {
    "camera_running": False,
    "name":           "STANDBY",
    "is_unknown":     False,
    "alarm_active":   False,
    "last_detected":  None,
    "distance":       None,
}

latest_frame       = None
name_buffer        = []
BUFFER_SIZE        = 10
last_marked        = {}
COOLDOWN           = 60
last_unknown_saved = 0
UNKNOWN_COOLDOWN   = 10
scanning = False
freeze_frame = None
# Registration variables
registration_mode = False
registered_name = ""
capture_count = 0
TOTAL_IMAGES = 30

#RECOGINITION
def recognition_loop():

    global latest_frame
    global name_buffer
    global last_marked
    global last_unknown_saved
    global scanning
    global freeze_frame
    global registration_mode
    global registered_name
    global capture_count


    cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)

    if not cap.isOpened():
        cap = cv2.VideoCapture(0)

    if not cap.isOpened():
        print("❌ Camera error")
        return


    cap.set(cv2.CAP_PROP_FRAME_WIDTH,640)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT,480)

    print("✅ Live camera started")


    while True:

        with lock:
            if not state["camera_running"]:
                break


        ret, frame = cap.read()

        if not ret:
            continue
        


        if registration_mode:

            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)

            faces = face_cascade.detectMultiScale(gray, 1.3, 5)

            # Draw rectangle
            for (x, y, w, h) in faces:
                cv2.rectangle(frame, (x, y), (x+w, y+h), (0,255,0), 2)

            # Capture only one face
            if len(faces) == 1:

                x, y, w, h = faces[0]

                face = frame[y:y+h, x:x+w]

                face = cv2.resize(face, (160,160))

                filename = os.path.join(
                    DATASET_PATH,
                    registered_name,
                    f"{capture_count}.jpg"
                )

                cv2.imwrite(filename, face)

                capture_count += 1

                print(f"Captured {capture_count}/{TOTAL_IMAGES}")

                time.sleep(0.35)

            cv2.putText(
                frame,
                f"Registering {capture_count}/{TOTAL_IMAGES}",
                (20,40),
                cv2.FONT_HERSHEY_SIMPLEX,
                1,
                (0,255,0),
                2
            )

            with lock:
                latest_frame = frame.copy()

            if capture_count >= TOTAL_IMAGES:
                registration_mode = False
                print("Registration completed")

            continue


        # ==================================================
        # LIVE FACE DETECTION USING OPENCV
        # ==================================================

        gray=cv2.cvtColor(frame,cv2.COLOR_BGR2GRAY)

        faces=face_cascade.detectMultiScale(
            gray,
            scaleFactor=1.3,
            minNeighbors=5
        )


        # No face → keep live stream
        if len(faces)==0:

            cv2.putText(
                frame,
                "Waiting for face...",
                (20,40),
                cv2.FONT_HERSHEY_SIMPLEX,
                1,
                (0,255,255),
                2
            )

            with lock:
                latest_frame=frame.copy()

            continue



        # ==================================================
        # FACE FOUND → FREEZE FRAME
        # ==================================================

        scanning=True

        freeze_frame=frame.copy()


        # Draw green rectangle immediately

        for (x,y,w,h) in faces:

            cv2.rectangle(
                freeze_frame,
                (x,y),
                (x+w,y+h),
                (0,255,0),
                3
            )


        with lock:
            latest_frame=freeze_frame.copy()



        print("Face detected - frozen")



        # ==================================================
        # RUN DEEPFACE ONLY ONCE
        # ==================================================

        detected_name="UNKNOWN"
        distance_val=None


        if DEEPFACE_AVAILABLE and len(os.listdir(DATASET_PATH)) > 0:


            try:

                result=DeepFace.find(
                    img_path=freeze_frame,
                    db_path=DATASET_PATH,
                    model_name="Facenet",
                    detector_backend="opencv",
                    enforce_detection=False,
                    silent=True
                )


                if result and len(result[0])>0:


                    distance_val=float(
                        result[0].iloc[0]["distance"]
                    )


                    identity=result[0].iloc[0]["identity"]


                    parts=identity.replace("\\","/").split("/")

                    detected_name=parts[-2]


                    if distance_val>0.58:
                        detected_name="UNKNOWN"



            except Exception as e:

                print("DeepFace error:",e)

                detected_name="UNKNOWN"



        else:

            detected_name="UNKNOWN"



        # ==================================================
        # DISPLAY RESULT FOR 2 SECONDS
        # ==================================================


        color=(0,255,0)


        if detected_name=="UNKNOWN":

            color=(0,0,255)


            now=time.time()


            if now-last_unknown_saved > UNKNOWN_COOLDOWN:


                filename=datetime.now().strftime(
                    "unknown_%Y-%m-%d_%H-%M-%S.jpg"
                )


                cv2.imwrite(
                    os.path.join(
                        UNKNOWN_PATH,
                        filename
                    ),
                    freeze_frame
                )


                last_unknown_saved=now


            with lock:

                state["alarm_active"]=True
                state["is_unknown"]=True



        else:


            with lock:

                state["alarm_active"]=False
                state["is_unknown"]=False



            # ================================
            # Attendance
            # ================================

            now=time.time()


            if (
                detected_name not in last_marked
                or
                now-last_marked[detected_name]>COOLDOWN
            ):


                mark_attendance(
                    detected_name
                )


                last_marked[detected_name]=now




        cv2.putText(
            freeze_frame,
            detected_name,
            (30,50),
            cv2.FONT_HERSHEY_SIMPLEX,
            1.2,
            color,
            3
        )


        with lock:

            latest_frame=freeze_frame.copy()

            state["name"]=detected_name

            state["last_detected"]=datetime.now().strftime(
                "%H:%M:%S"
            )

            state["distance"]=(
                round(distance_val,4)
                if distance_val
                else None
            )



        # Freeze duration

        time.sleep(1)



        # ==================================================
        # RETURN TO LIVE MODE
        # ==================================================

        scanning=False


        with lock:

            state["alarm_active"]=False
            state["is_unknown"]=False



        time.sleep(0.2)



    cap.release()


    with lock:

        latest_frame=None

        state["name"]="Camera Off"

    print("Camera stopped")

# ══════════════════════════════════════════════════════════════════════
#  MJPEG STREAM
# ══════════════════════════════════════════════════════════════════════
def generate_frames():
    while True:
        with lock:
            frame = latest_frame.copy() if latest_frame is not None else None

        if frame is None:
            frame = np.zeros((480, 640, 3), dtype=np.uint8)
            cv2.putText(frame, "CAMERA NOT STARTED", (110, 240),
                        cv2.FONT_HERSHEY_SIMPLEX, 1, (55, 55, 55), 2)

        ret, buf = cv2.imencode(".jpg", frame, [cv2.IMWRITE_JPEG_QUALITY, 80])
        if not ret:
            time.sleep(0.05)
            continue

        yield (b"--frame\r\n"
               b"Content-Type: image/jpeg\r\n\r\n"
               + buf.tobytes()
               + b"\r\n")
        time.sleep(0.033)




# new register
@app.route("/register_user", methods=["GET", "POST"])
def register_user():

    global registration_mode
    global registered_name
    global capture_count

    if request.method == "GET":
        return "Registration API is working"

    data = request.json

    registered_name = data["name"]

    user_folder = os.path.join(DATASET_PATH, registered_name)
    os.makedirs(user_folder, exist_ok=True)

    capture_count = 0
    registration_mode = True

    return jsonify({
        "status": "started",
        "message": "Registration started"
    })
# ══════════════════════════════════════════════════════════════════════
#  ROUTES
# ══════════════════════════════════════════════════════════════════════

@app.route("/")
def index():
    return render_template("index.html")


@app.route("/video")
def video():
    return Response(generate_frames(),
                    mimetype="multipart/x-mixed-replace; boundary=frame")


@app.route("/start_camera")
def start_camera():
    with lock:
        already = state["camera_running"]
    if not already:
        name_buffer.clear()
        with lock:
            state["camera_running"] = True
        t = threading.Thread(target=recognition_loop, daemon=True)
        t.start()
        return jsonify({"status": "started"})
    return jsonify({"status": "already_running"})


@app.route("/stop_camera")
def stop_camera():
    with lock:
        state["camera_running"] = False
        state["alarm_active"]   = False
        state["is_unknown"]     = False
    time.sleep(0.5)
    return jsonify({"status": "stopped"})


@app.route("/get_status")
def get_status():
    with lock:
        return jsonify(dict(state))


@app.route("/get_attendance")
def get_attendance():
    """
    Returns attendance rows as JSON.
    Uses get_all_records() which handles missing/empty/corrupt CSV safely.
    """
    try:
        rows = get_all_records()
        print(f"[API] /get_attendance → {len(rows)} rows: {rows[:2]}")  # debug log
        return jsonify(rows)
    except Exception as e:
        print(f"[API] /get_attendance ERROR: {e}")
        return jsonify([])


@app.route("/get_unknown_faces")
def get_unknown_faces():
    files = []
    if os.path.exists(UNKNOWN_PATH):
        for fname in sorted(os.listdir(UNKNOWN_PATH), reverse=True):
            if fname.lower().endswith((".jpg", ".jpeg", ".png")):
                files.append({"filename": fname, "url": f"/unknown_image/{fname}"})
    return jsonify(files)


@app.route("/unknown_image/<filename>")
def unknown_image(filename):
    path = os.path.join(UNKNOWN_PATH, filename)
    if os.path.exists(path):
        return send_file(path, mimetype="image/jpeg")
    return "Not found", 404


@app.route("/export_csv")
def export_csv():
    if os.path.exists(ATTENDANCE_CSV):
        return send_file(ATTENDANCE_CSV,
                         as_attachment=True,
                         download_name="attendance_export.csv")
    return jsonify({"error": "No attendance file"}), 404


if __name__ == "__main__":
    print("\n" + "="*50)
    print("  FaceGuard AI — Flask Server")
    print("  Open: http://localhost:5000")
    print("="*50 + "\n")
    app.run(debug=False, threaded=True, host="0.0.0.0", port=5000)
