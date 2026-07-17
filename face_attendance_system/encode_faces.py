import os
import pickle
from deepface import DeepFace

dataset_path = "images"

embeddings = []
names = []

for person in os.listdir(dataset_path):
    person_path = os.path.join(dataset_path, person)

    # ✅ Skip files, only take folders
    if not os.path.isdir(person_path):
        continue

    for img_name in os.listdir(person_path):
        img_path = os.path.join(person_path, img_name)

        if not img_name.lower().endswith(('.png', '.jpg', '.jpeg')):
            continue
        img_path = os.path.join(person_path, img_name)

        try:
            embedding = DeepFace.represent(
                img_path=img_path,
                model_name='Facenet',
                enforce_detection=False
            )[0]["embedding"]

            embeddings.append(embedding)
            names.append(person)

        except:
            pass

# save file
with open("face_data.pkl", "wb") as f:
    pickle.dump((embeddings, names), f)

print("✅ Face data saved!")