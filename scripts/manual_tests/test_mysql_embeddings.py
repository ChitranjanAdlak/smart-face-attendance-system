import numpy as np

from app.database.connection import get_connection

connection = get_connection()
if connection is None:
    raise SystemExit("Database connection failed.")

cursor = connection.cursor()

cursor.execute("""
    SELECT
        e.employee_id,
        e.employee_name,
        f.embedding
    FROM employees e
    JOIN face_embeddings f
    ON e.employee_id = f.employee_id
    WHERE e.is_active = 1
""")

employees = {}

for employee_id, name, embedding_blob in cursor.fetchall():
    embedding = np.frombuffer(embedding_blob, dtype=np.float32)

    employees.setdefault(employee_id, {
        "name": name,
        "embeddings": [],
    })

    employees[employee_id]["embeddings"].append(embedding)

for employee_id, data in employees.items():
    print("Employee ID:", employee_id)
    print("Name:", data["name"])
    print("Embeddings:", len(data["embeddings"]))
    print("Shape:", data["embeddings"][0].shape)

cursor.close()
connection.close()
