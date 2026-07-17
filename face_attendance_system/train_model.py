import cv2
import os
import numpy as np
import pickle

path = "images"

recognizer = cv2.face.LBPHFaceRecognizer_create()

faces = []
labels = []
label_map = {}

label_id = 0

IMG_SIZE = (200, 200)

for file in os.listdir(path):
    img_path = os.path.join(path, file)

    img = cv2.imread(img_path, cv2.IMREAD_GRAYSCALE)

    if img is None:
        continue

    # resize
    img = cv2.resize(img, IMG_SIZE)

    # convert to proper format (IMPORTANT FIX)
    img = np.array(img, dtype=np.uint8)

    name = os.path.splitext(file)[0]

    if name not in label_map:
        label_map[name] = label_id
        label_id += 1

    faces.append(img)
    labels.append(label_map[name])

print("Training faces:", len(faces))

# 🔥 CRITICAL FIX HERE
faces = np.array(faces, dtype=np.uint8)
labels = np.array(labels, dtype=np.int32)

recognizer.train(faces, labels)

recognizer.save("trainer.yml")

with open("labels.pkl", "wb") as f:
    pickle.dump(label_map, f)

print("Model trained successfully!")