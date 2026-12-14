import cv2
import numpy as np

from app.services.face_recognition.face_engine import FaceEngine
from app.services.face_recognition.employee.employee_service import get_registered_employees
from app.services.attendance_service import mark_attendance


# Load registered employees
employees = get_registered_employees()

if not employees:
    print("No registered employees found!")
    exit()


# Initialize face engine
face_engine = FaceEngine()

# Recognition threshold
THRESHOLD = 0.60
attendance_processed = set()

# Start webcam
camera = cv2.VideoCapture(0)

print("Camera started. Press Q to exit.")


while True:

    ret, frame = camera.read()

    if not ret:
        print("Camera frame not available!")
        break

    faces = face_engine.get_faces(frame)

    for face in faces:

        live_embedding = face_engine.get_embedding(face)

        best_match = None
        best_similarity = 0

        # Compare with registered employees
        for employee_id, data in employees.items():

            saved_embeddings = np.array(data["embeddings"])

            similarity = face_engine.compare_embeddings(
                saved_embeddings,
                live_embedding
            )

            if similarity > best_similarity:

                best_similarity = similarity
                best_match = data["name"]
                matched_id = employee_id

        # Face bounding box
        x1, y1, x2, y2 = map(int, face.bbox)

        if best_similarity >= THRESHOLD:

            label = f"{best_match} ({best_similarity:.2f})"
            color = (0, 255, 0)
            if matched_id not in attendance_processed:

                mark_attendance(matched_id)

                attendance_processed.add(matched_id)
        else:

            label = "Unknown"
            color = (0, 0, 255)

        cv2.rectangle(
            frame,
            (x1, y1),
            (x2, y2),
            color,
            2
        )

        cv2.putText(
            frame,
            label,
            (x1, y1 - 10),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.7,
            color,
            2
        )

    cv2.imshow("RSSB Face Recognition", frame)

    if cv2.waitKey(1) & 0xFF == ord('q'):
        break


camera.release()
cv2.destroyAllWindows()