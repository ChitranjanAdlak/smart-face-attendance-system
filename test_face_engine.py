import cv2
from app.services.face_recognition.face_engine import FaceEngine

engine = FaceEngine()
camera = cv2.VideoCapture(0)

if not camera.isOpened():
    print("Camera open nahi hua!")
    camera.release()
    raise SystemExit

print("Face camera ke saamne rakho. Q dabakar band karo.")

try:
    while True:
        ret, frame = camera.read()

        if not ret:
            print("Frame read nahi hua!")
            break

        faces = engine.get_faces(frame)

        for face in faces:
            x1, y1, x2, y2 = face.bbox.astype(int)

            cv2.rectangle(
                frame, (x1, y1), (x2, y2), (0, 255, 0), 2
            )

            embedding = engine.get_embedding(face)

            print("Embedding shape:", embedding.shape)
            print("First 5 values:", embedding[:5])
            print("Embedding test successful!")

            cv2.putText(
                frame,
                "Face Detected",
                (x1, max(y1 - 10, 20)),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.7,
                (0, 255, 0),
                2
            )

            break

        cv2.imshow("FaceEngine Test", frame)

        if cv2.waitKey(1) & 0xFF == ord("q"):
            break

finally:
    camera.release()
    cv2.destroyAllWindows()