-- Smart Face Attendance System - MySQL Schema

CREATE DATABASE IF NOT EXISTS smart_attendance
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_0900_ai_ci;

USE smart_attendance;

CREATE TABLE IF NOT EXISTS employees (
    employee_id INT NOT NULL AUTO_INCREMENT,
    employee_name VARCHAR(100) NOT NULL,
    department VARCHAR(80) NOT NULL DEFAULT 'General',
    designation VARCHAR(80) NOT NULL DEFAULT 'Employee',
    email VARCHAR(120) NOT NULL DEFAULT '',
    created_at TIMESTAMP NULL DEFAULT CURRENT_TIMESTAMP,
    is_active TINYINT(1) DEFAULT 1,
    PRIMARY KEY (employee_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE IF NOT EXISTS face_embeddings (
    embedding_id INT NOT NULL AUTO_INCREMENT,
    employee_id INT NOT NULL,
    embedding LONGBLOB NOT NULL,
    sample_number INT DEFAULT NULL,
    created_at TIMESTAMP NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (embedding_id),
    KEY idx_face_embeddings_employee_id (employee_id),
    CONSTRAINT fk_face_embeddings_employee
        FOREIGN KEY (employee_id) REFERENCES employees (employee_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE IF NOT EXISTS attendance (
    attendance_id INT NOT NULL AUTO_INCREMENT,
    employee_id INT NOT NULL,
    attendance_date DATE NOT NULL,
    attendance_time TIME NOT NULL,
    check_out_time TIME DEFAULT NULL,
    status VARCHAR(20) NOT NULL DEFAULT 'On Time',
    PRIMARY KEY (attendance_id),
    UNIQUE KEY unique_employee_attendance (employee_id, attendance_date),
    CONSTRAINT fk_attendance_employee
        FOREIGN KEY (employee_id) REFERENCES employees (employee_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
