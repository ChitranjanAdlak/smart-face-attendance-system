import cv2
import insightface
import numpy as np
from app.database.connection import get_connection

# Employee name
name = input("Enter Employee Name: ").strip()

if not name:
    print("Employee name cannot be empty.")
    exit()

# Load face model
face_app = insightface.app.FaceAnalysis(name="buffalo_l")
face_app.prepare(ctx_id=0, det_size=(320, 320))

camera = cv2.VideoCapture(0)
embeddings = []

print("\nRegistration Started!")
print("Press SPACE to capture.")
print("Press Q to cancel.")

while len(embeddings) < 5:

    ret, frame = camera.read()

    if not ret:
        print("Camera error!")
        break

    faces = face_app.get(frame)

    if len(faces) > 0:

        face = faces[0]
        x1, y1, x2, y2 = face.bbox.astype(int)

        cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 255, 0), 2)

        cv2.putText(
            frame,
            f"Samples: {len(embeddings)}/5",
            (30, 50),
            cv2.FONT_HERSHEY_SIMPLEX,
            1,
            (0, 255, 0),
            2
        )

    cv2.imshow("Employee Registration", frame)

    key = cv2.waitKey(1) & 0xFF

    if key == 32 and len(faces) > 0:
        embeddings.append(faces[0].normed_embedding.copy())
        print(f"Sample {len(embeddings)}/5 captured!")

    if key == ord("q"):
        break

camera.release()
cv2.destroyAllWindows()

# Save to MySQL
if len(embeddings) == 5:

    connection = get_connection()

    if connection:

        cursor = connection.cursor()

        try:
            cursor.execute(
                "INSERT INTO employees (employee_name) VALUES (%s)",
                (name,)
            )

            employee_id = cursor.lastrowid

            for index, embedding in enumerate(embeddings, start=1):

                embedding_bytes = np.asarray(
                    embedding, dtype=np.float32
                ).tobytes()

                cursor.execute(
                    """
                    INSERT INTO face_embeddings
                    (employee_id, embedding, sample_number)
                    VALUES (%s, %s, %s)
                    """,
                    (employee_id, embedding_bytes, index)
                )

            connection.commit()

            print("\nRegistration Successful!")
            print(f"Employee ID: EMP{employee_id:03d}")
            print(f"Employee Name: {name}")
            print("5 embeddings saved in MySQL.")

        except Exception as error:
            connection.rollback()
            print("Registration Error:", error)

        finally:
            cursor.close()
            connection.close()

else:
    print("\nRegistration Cancelled. 5 samples were not captured.")