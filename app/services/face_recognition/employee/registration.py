import cv2
import time

from app.services.face_recognition.employee.employee_service import EmployeeService


def register_employee(employee_name):

    service = EmployeeService()

    cap = cv2.VideoCapture(0)

    embeddings = []

    print("Camera started. Look at the camera...")

    while len(embeddings) < 5:

        ret, frame = cap.read()

        if not ret:
            print("Camera error!")
            break

        embedding = service.capture_employee_face(frame)

        if embedding is not None:

            embeddings.append(embedding)

            print(f"Face sample captured: {len(embeddings)}/5")

            time.sleep(1)

        cv2.imshow("Employee Registration", frame)

        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

    cap.release()
    cv2.destroyAllWindows()

    if len(embeddings) == 5:

        service.save_employee_embeddings(
            employee_name,
            embeddings
        )

        print("Employee registered successfully!")

    else:
        print("Registration incomplete!")


if __name__ == "__main__":

    name = input("Enter employee name: ")

    register_employee(name)