import cv2
import numpy as np

from app.services.face_recognition.face_engine import FaceEngine
from app.database.connection import get_connection

# Load employee embeddings from MySQL
employees = {}

connection = get_connection()
cursor = connection.cursor(dictionary=True)

query = """
SELECT
    e.employee_name,
    f.embedding
FROM employees e
JOIN face_embeddings f
ON e.employee_id = f.employee_id
WHERE e.is_active = 1
"""

cursor.execute(query)
rows = cursor.fetchall()

for row in rows:
    name = row["employee_name"]
    embedding = np.frombuffer(
        row["embedding"],
        dtype=np.float32
    )

    if name not in employees:
        employees[name] = []

    employees[name].append(embedding)

for name in employees:
    employees[name] = np.array(employees[name])

cursor.close()
connection.close()

if not employees:
    print("No registered employees found!")
    raise SystemExit

print("Registered employees:", list(employees.keys()))

for name, embeddings in employees.items():
    print(name, "Embeddings:", embeddings.shape)

print("Registered employees:", list(employees.keys()))

# Initialize FaceEngine
engine = FaceEngine()

camera = cv2.VideoCapture(0)

if not camera.isOpened():
    print("Camera open nahi hua!")
    raise SystemExit

print("Recognition start. Q dabakar band karo.")

try:
    while True:
        ret, frame = camera.read()

        if not ret:
            print("Camera frame read nahi hua.")
            break

        faces = engine.get_faces(frame)

        for face in faces:
            live_embedding = engine.get_embedding(face)

            best_name = "Unknown"
            best_similarity = -1.0

            for name, saved_embeddings in employees.items():
                similarity = engine.compare_embeddings(
                    saved_embeddings,
                    live_embedding
                )

                if similarity > best_similarity:
                    best_similarity = similarity
                    best_name = name

            # Temporary testing threshold
            result = (
                best_name
                if best_similarity >= 0.60
                else "Unknown"
            )

            x1, y1, x2, y2 = face.bbox.astype(int)

            cv2.rectangle(
                frame,
                (x1, y1),
                (x2, y2),
                (0, 255, 0),
                2
            )

            cv2.putText(
                frame,
                result,
                (x1, max(y1 - 10, 25)),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.8,
                (0, 255, 0),
                2
            )

            cv2.putText(
                frame,
                f"Similarity: {best_similarity:.2f}",
                (30, 40),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.8,
                (255, 255, 255),
                2
            )

        cv2.imshow("Employee Recognition", frame)

        if cv2.waitKey(1) & 0xFF == ord("q"):
            break

finally:
    camera.release()
    cv2.destroyAllWindows()