"""Employee management, profile CRUD, and face embedding persistence services."""

import json
from pathlib import Path

import numpy as np

from app.database.connection import get_connection
from app.services.face_recognition.face_engine import FaceEngine

_PROJECT_ROOT = Path(__file__).resolve().parents[4]
_EMBEDDINGS_DIR = _PROJECT_ROOT / "face_data" / "embeddings"
_SETTINGS_FILE = _PROJECT_ROOT / "app_settings.json"
_DEFAULT_THRESHOLD = 0.60
_employee_schema_verified = False


def _load_similarity_threshold() -> float:
    """Read configured similarity threshold from app_settings.json."""
    if _SETTINGS_FILE.exists():
        try:
            data = json.loads(_SETTINGS_FILE.read_text(encoding="utf-8"))
            return float(data.get("similarity_threshold", _DEFAULT_THRESHOLD))
        except Exception:
            pass
    return _DEFAULT_THRESHOLD


def ensure_employee_schema() -> None:
    """Idempotently ensure department, designation, and email columns exist on employees."""
    global _employee_schema_verified
    if _employee_schema_verified:
        return

    connection = get_connection()
    if connection is None:
        return

    cursor = connection.cursor()
    try:
        cursor.execute("SHOW COLUMNS FROM employees")
        existing_cols = {row[0] for row in cursor.fetchall()}

        if "department" not in existing_cols:
            cursor.execute(
                "ALTER TABLE employees ADD COLUMN department VARCHAR(80) NOT NULL DEFAULT 'General' AFTER employee_name"
            )
        if "designation" not in existing_cols:
            cursor.execute(
                "ALTER TABLE employees ADD COLUMN designation VARCHAR(80) NOT NULL DEFAULT 'Employee' AFTER department"
            )
        if "email" not in existing_cols:
            cursor.execute(
                "ALTER TABLE employees ADD COLUMN email VARCHAR(120) NOT NULL DEFAULT '' AFTER designation"
            )

        connection.commit()
        _employee_schema_verified = True
    except Exception as error:
        print("Employee Schema Check Error:", error)
    finally:
        cursor.close()
        connection.close()


class EmployeeService:
    """Handle facial embedding capture, duplicate checks, and employee persistence."""

    def __init__(self):
        self.face_engine = FaceEngine()
        self.embeddings_dir = _EMBEDDINGS_DIR
        self.embeddings_dir.mkdir(parents=True, exist_ok=True)

    def capture_employee_face(self, frame):
        """Extract normalized embedding if exactly one face is detected in frame."""
        faces = self.face_engine.get_faces(frame)

        if len(faces) != 1:
            return None

        return self.face_engine.get_embedding(faces[0])

    def find_matching_employee(self, embedding, threshold: float = None):
        """Return the closest matching registered employee if similarity >= threshold."""
        resolved_threshold = (
            float(threshold) if threshold is not None else _load_similarity_threshold()
        )
        registered = get_registered_employees(include_inactive=True)
        if not registered:
            return None

        best_match = None
        best_similarity = -1.0

        for employee_id, data in registered.items():
            saved_embeddings = np.asarray(data["embeddings"], dtype=np.float32)
            similarity = self.face_engine.compare_embeddings(
                saved_embeddings,
                embedding,
            )
            if similarity > best_similarity:
                best_similarity = similarity
                best_match = {
                    "employee_id": employee_id,
                    "employee_name": data["name"],
                    "similarity": best_similarity,
                }

        if best_match is not None and best_similarity >= resolved_threshold:
            return best_match
        return None

    def save_employee_embeddings(
        self,
        employee_name,
        embeddings,
        department: str = "General",
        designation: str = "Employee",
        email: str = "",
    ):
        """Validate name & face uniqueness, then persist employee and 5 embeddings."""
        ensure_employee_schema()
        cleaned_name = employee_name.strip()
        if not cleaned_name:
            raise ValueError("Employee name cannot be empty.")

        file_path = self.embeddings_dir / f"{cleaned_name}.npy"
        embeddings_array = np.asarray(embeddings, dtype=np.float32)

        if embeddings_array.ndim != 2 or embeddings_array.shape[0] != 5:
            raise ValueError("Exactly 5 valid face embeddings are required.")

        for sample_embedding in embeddings_array:
            match = self.find_matching_employee(sample_embedding)
            if match is not None:
                raise ValueError(
                    f"Face already registered for employee '{match['employee_name']}' "
                    f"(ID: {match['employee_id']}, similarity: {match['similarity']:.2f})."
                )

        connection = get_connection()
        if connection is None:
            raise RuntimeError("Database connection failed.")

        cursor = connection.cursor()

        try:
            cursor.execute(
                "SELECT employee_id FROM employees WHERE LOWER(employee_name) = LOWER(%s)",
                (cleaned_name,),
            )
            if cursor.fetchone() is not None:
                raise ValueError(
                    f"Employee '{cleaned_name}' is already registered."
                )

            cursor.execute(
                """
                INSERT INTO employees (employee_name, department, designation, email)
                VALUES (%s, %s, %s, %s)
                """,
                (
                    cleaned_name,
                    (department or "General").strip() or "General",
                    (designation or "Employee").strip() or "Employee",
                    (email or "").strip(),
                ),
            )
            employee_id = cursor.lastrowid

            for sample_number, embedding in enumerate(embeddings_array, start=1):
                embedding_bytes = np.ascontiguousarray(
                    embedding,
                    dtype=np.float32,
                ).tobytes()

                cursor.execute(
                    """
                    INSERT INTO face_embeddings
                    (employee_id, embedding, sample_number)
                    VALUES (%s, %s, %s)
                    """,
                    (employee_id, embedding_bytes, sample_number),
                )

            np.save(file_path, embeddings_array)
            connection.commit()

            print(
                f"Employee {cleaned_name} and 5 embeddings saved "
                f"with employee ID {employee_id}"
            )
            return employee_id

        except Exception:
            connection.rollback()
            if file_path.exists():
                file_path.unlink()
            raise

        finally:
            cursor.close()
            connection.close()


def get_registered_employees(include_inactive: bool = False):
    """Fetch registered employees and their embeddings from MySQL."""
    connection = get_connection()
    if connection is None:
        return {}

    cursor = connection.cursor()

    where_clause = "" if include_inactive else "WHERE e.is_active = 1"
    query = f"""
        SELECT
            e.employee_id,
            e.employee_name,
            fe.embedding
        FROM employees e
        JOIN face_embeddings fe
        ON e.employee_id = fe.employee_id
        {where_clause}
    """

    cursor.execute(query)
    rows = cursor.fetchall()

    employees = {}
    for employee_id, employee_name, embedding in rows:
        if employee_id not in employees:
            employees[employee_id] = {
                "name": employee_name,
                "embeddings": [],
            }
        embedding_array = np.frombuffer(embedding, dtype=np.float32)
        employees[employee_id]["embeddings"].append(embedding_array)

    cursor.close()
    connection.close()
    return employees


def get_all_employees():
    """Return all employee records ordered by newest ID first."""
    ensure_employee_schema()
    connection = get_connection()
    if connection is None:
        return []

    cursor = connection.cursor()
    query = """
        SELECT
            employee_id,
            employee_name,
            department,
            designation,
            email,
            created_at,
            is_active
        FROM employees
        ORDER BY employee_id DESC
    """
    cursor.execute(query)
    rows = cursor.fetchall()

    employees = [
        {
            "employee_id": row[0],
            "employee_name": row[1],
            "department": row[2],
            "designation": row[3],
            "email": row[4],
            "created_at": row[5],
            "is_active": row[6],
        }
        for row in rows
    ]

    cursor.close()
    connection.close()
    return employees


def get_employee_by_id(employee_id):
    """Return a single employee record by employee_id, or None."""
    ensure_employee_schema()
    connection = get_connection()
    if connection is None:
        return None

    cursor = connection.cursor()
    query = """
        SELECT
            employee_id,
            employee_name,
            department,
            designation,
            email,
            created_at,
            is_active
        FROM employees
        WHERE employee_id = %s
    """
    cursor.execute(query, (employee_id,))
    row = cursor.fetchone()

    cursor.close()
    connection.close()

    if row is None:
        return None

    return {
        "employee_id": row[0],
        "employee_name": row[1],
        "department": row[2],
        "designation": row[3],
        "email": row[4],
        "created_at": row[5],
        "is_active": row[6],
    }


def search_employee(search_term):
    """Case-insensitive search across employee name, department, or designation."""
    ensure_employee_schema()
    connection = get_connection()
    if connection is None:
        return []

    cursor = connection.cursor()
    pattern = f"%{search_term.strip().lower()}%"
    query = """
        SELECT
            employee_id,
            employee_name,
            department,
            designation,
            email,
            created_at,
            is_active
        FROM employees
        WHERE LOWER(employee_name) LIKE %s
           OR LOWER(department) LIKE %s
           OR LOWER(designation) LIKE %s
        ORDER BY employee_id DESC
    """
    cursor.execute(query, (pattern, pattern, pattern))
    rows = cursor.fetchall()

    cursor.close()
    connection.close()

    return [
        {
            "employee_id": row[0],
            "employee_name": row[1],
            "department": row[2],
            "designation": row[3],
            "email": row[4],
            "created_at": row[5],
            "is_active": row[6],
        }
        for row in rows
    ]


def update_employee_status(employee_id, status):
    """Update an employee's active status (1=Active, 0=Inactive)."""
    connection = get_connection()
    if connection is None:
        return False

    cursor = connection.cursor()
    query = """
        UPDATE employees
        SET is_active = %s
        WHERE employee_id = %s
    """
    cursor.execute(query, (status, employee_id))
    connection.commit()

    updated = cursor.rowcount > 0

    cursor.close()
    connection.close()
    return updated


def update_employee_profile(
    employee_id: int,
    employee_name: str,
    department: str = "General",
    designation: str = "Employee",
    email: str = "",
) -> tuple[bool, str]:
    """Update employee profile metadata and rename local .npy backup if name changed."""
    ensure_employee_schema()
    cleaned_name = employee_name.strip()
    if not cleaned_name:
        return False, "Employee name cannot be empty."

    connection = get_connection()
    if connection is None:
        return False, "Database connection failed."

    cursor = connection.cursor()
    try:
        cursor.execute(
            "SELECT employee_name FROM employees WHERE employee_id = %s",
            (employee_id,),
        )
        current_row = cursor.fetchone()
        if current_row is None:
            return False, "Employee not found."

        old_name = current_row[0]

        cursor.execute(
            """
            SELECT employee_id FROM employees
            WHERE LOWER(employee_name) = LOWER(%s) AND employee_id != %s
            """,
            (cleaned_name, employee_id),
        )
        if cursor.fetchone() is not None:
            return False, f"Another employee named '{cleaned_name}' already exists."

        cursor.execute(
            """
            UPDATE employees
            SET employee_name = %s,
                department = %s,
                designation = %s,
                email = %s
            WHERE employee_id = %s
            """,
            (
                cleaned_name,
                (department or "General").strip() or "General",
                (designation or "Employee").strip() or "Employee",
                (email or "").strip(),
                employee_id,
            ),
        )
        connection.commit()

        if old_name != cleaned_name and _EMBEDDINGS_DIR.exists():
            old_file = _EMBEDDINGS_DIR / f"{old_name}.npy"
            new_file = _EMBEDDINGS_DIR / f"{cleaned_name}.npy"
            if old_file.exists() and not new_file.exists():
                old_file.rename(new_file)

        return True, "Employee profile updated successfully!"
    except Exception as error:
        connection.rollback()
        return False, f"Update error: {error}"
    finally:
        cursor.close()
        connection.close()


def delete_employee(employee_id: int) -> tuple[bool, str]:
    """Permanently delete an employee, their embeddings, attendance logs, and .npy file."""
    connection = get_connection()
    if connection is None:
        return False, "Database connection failed."

    cursor = connection.cursor()
    try:
        cursor.execute(
            "SELECT employee_name FROM employees WHERE employee_id = %s",
            (employee_id,),
        )
        row = cursor.fetchone()
        if row is None:
            return False, "Employee not found."

        employee_name = row[0]

        cursor.execute("DELETE FROM face_embeddings WHERE employee_id = %s", (employee_id,))
        cursor.execute("DELETE FROM attendance WHERE employee_id = %s", (employee_id,))
        cursor.execute("DELETE FROM employees WHERE employee_id = %s", (employee_id,))
        connection.commit()

        npy_file = _EMBEDDINGS_DIR / f"{employee_name}.npy"
        if npy_file.exists():
            npy_file.unlink()

        return True, f"Employee '{employee_name}' deleted permanently."
    except Exception as error:
        connection.rollback()
        return False, f"Delete error: {error}"
    finally:
        cursor.close()
        connection.close()


def _parse_employee_id_candidate(identifier: str):
    """Extract numeric employee ID from inputs like '1', '001', 'EMP001', or 'EMP-1'."""
    cleaned = (identifier or "").strip()
    if not cleaned:
        return None
    if cleaned.isdigit():
        return int(cleaned)
    upper = cleaned.upper()
    if upper.startswith("EMP"):
        suffix = upper[3:].lstrip("-_ ")
        if suffix.isdigit():
            return int(suffix)
    return None


def resolve_employee_for_attendance(
    identifier: str,
    registered_employees: dict = None,
    all_employees: list = None,
) -> dict:
    """
    Validate an Employee ID or Name before opening the attendance camera.

    Returns a dict with `status` in:
    'empty', 'found', 'ambiguous', 'inactive', 'not_found'.
    """
    cleaned = (identifier or "").strip()
    if not cleaned:
        return {
            "status": "empty",
            "message": "Please enter your Employee ID or Name first.",
        }

    if registered_employees is None:
        registered_employees = get_registered_employees(include_inactive=False)

    parsed_id = _parse_employee_id_candidate(cleaned)
    if parsed_id is not None and parsed_id in registered_employees:
        emp_data = registered_employees[parsed_id]
        return {
            "status": "found",
            "employee_id": parsed_id,
            "employee_name": emp_data["name"],
            "data": emp_data,
            "message": f"Employee verified: {emp_data['name']} (ID: {parsed_id})",
        }

    query_lower = cleaned.lower()
    exact_matches = [
        (emp_id, data)
        for emp_id, data in registered_employees.items()
        if str(data.get("name", "")).strip().lower() == query_lower
    ]
    if len(exact_matches) == 1:
        emp_id, emp_data = exact_matches[0]
        return {
            "status": "found",
            "employee_id": emp_id,
            "employee_name": emp_data["name"],
            "data": emp_data,
            "message": f"Employee verified: {emp_data['name']} (ID: {emp_id})",
        }
    if len(exact_matches) > 1:
        return {
            "status": "ambiguous",
            "matches": [
                {"employee_id": eid, "employee_name": d["name"]}
                for eid, d in exact_matches
            ],
            "message": "Multiple employees share this name. Please enter your Employee ID.",
        }

    partial_matches = [
        (emp_id, data)
        for emp_id, data in registered_employees.items()
        if query_lower in str(data.get("name", "")).strip().lower()
    ]
    if len(partial_matches) == 1:
        emp_id, emp_data = partial_matches[0]
        return {
            "status": "found",
            "employee_id": emp_id,
            "employee_name": emp_data["name"],
            "data": emp_data,
            "message": f"Employee verified: {emp_data['name']} (ID: {emp_id})",
        }
    if len(partial_matches) > 1:
        return {
            "status": "ambiguous",
            "matches": [
                {"employee_id": eid, "employee_name": d["name"]}
                for eid, d in partial_matches
            ],
            "message": "Multiple employees matched. Please choose or enter the exact Employee ID.",
        }

    if all_employees is None:
        all_employees = get_all_employees()

    for emp in all_employees:
        emp_id = emp.get("employee_id")
        emp_name = str(emp.get("employee_name", "")).strip().lower()
        if (parsed_id is not None and emp_id == parsed_id) or emp_name == query_lower:
            if emp.get("is_active") == 0:
                return {
                    "status": "inactive",
                    "message": "Employee is inactive. Please add or activate employee first.",
                }

    return {
        "status": "not_found",
        "message": "Please add employee",
    }


if __name__ == "__main__":
    employees = search_employee("chitranjan")
    if employees:
        print("\n===== SEARCH RESULTS =====")
        for emp in employees:
            print("ID:", emp["employee_id"])
            print("Name:", emp["employee_name"])
            print("Status:", "Active" if emp["is_active"] else "Inactive")
            print("-" * 40)
    else:
        print("No employee found!")
