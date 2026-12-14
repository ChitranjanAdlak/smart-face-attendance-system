from app.services.face_recognition.employee.employee_service import get_registered_employees

employees = get_registered_employees()

for employee_id, data in employees.items():

    print("Employee ID:", employee_id)
    print("Name:", data["name"])
    print("Embeddings:", len(data["embeddings"]))
    print("Shape:", data["embeddings"][0].shape)
    print("-" * 40)