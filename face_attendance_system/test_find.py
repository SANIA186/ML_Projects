import time
from deepface import DeepFace

start = time.time()

result = DeepFace.find(
    img_path="images/Keerty/Keerty_1.jpg",
    db_path="images",
    enforce_detection=False,
    detector_backend="opencv",
    model_name="Facenet",
    silent=True
)

print("Completed in", time.time() - start, "seconds")
print(result)