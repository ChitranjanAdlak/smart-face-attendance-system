import cv2
import insightface

app = insightface.app.FaceAnalysis(name="buffalo_l")
app.prepare(ctx_id=0, det_size=(320, 320))

camera = cv2.VideoCapture(0)

embeddings = []

while len(embeddings) < 5:

    ret, frame = camera.read()

    if not ret:
        break

    faces = app.get(frame)

    if len(faces) > 0:

        face = faces[0]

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
            f"Samples: {len(embeddings)}/5",
            (30, 50),
            cv2.FONT_HERSHEY_SIMPLEX,
            1,
            (0, 255, 0),
            2
        )

        cv2.putText(
            frame,
            "Press SPACE to capture",
            (30, 90),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.7,
            (255, 255, 255),
            2
        )

    else:

        cv2.putText(
            frame,
            "Face not detected",
            (30, 50),
            cv2.FONT_HERSHEY_SIMPLEX,
            1,
            (0, 0, 255),
            2
        )

    cv2.imshow("Face Registration", frame)

    key = cv2.waitKey(1) & 0xFF

    # SPACE
    if key == 32 and len(faces) > 0:

        embeddings.append(faces[0].normed_embedding)

        print(f"Sample {len(embeddings)}/5 captured!")

    # Q = quit
    if key == ord("q"):
        break


camera.release()
cv2.destroyAllWindows()

print("\nRegistration completed!")
print("Total embeddings:", len(embeddings))

import numpy as np

np.save("employee_EMP001_embeddings.npy", embeddings)

print("Embeddings saved successfully!")