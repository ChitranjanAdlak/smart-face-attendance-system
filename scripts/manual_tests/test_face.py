import cv2
import insightface
import numpy as np

app = insightface.app.FaceAnalysis(name="buffalo_l")
app.prepare(ctx_id=0, det_size=(320, 320))

camera = cv2.VideoCapture(0)

saved_embedding = None

while True:
    ret, frame = camera.read()

    if not ret:
        break

    faces = app.get(frame)

    if len(faces) > 0:

        embedding = faces[0].normed_embedding

        if saved_embedding is None:
            saved_embedding = embedding
            print("First face embedding saved!")

        similarity = np.dot(saved_embedding, embedding)

        print("Similarity:", similarity)

        x1, y1, x2, y2 = faces[0].bbox.astype(int)

        cv2.rectangle(
            frame,
            (x1, y1),
            (x2, y2),
            (0, 255, 0),
            2
        )

    cv2.imshow("Face Similarity Test", frame)

    if cv2.waitKey(1) & 0xFF == ord("q"):
        break

camera.release()
cv2.destroyAllWindows()