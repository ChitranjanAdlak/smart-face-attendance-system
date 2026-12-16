# Smart Face Attendance System

An enterprise-grade AI Face Recognition Attendance Management System built with **Python**, **InsightFace (`buffalo_l`)**, **OpenCV**, **MySQL**, and a dark-themed **Streamlit** dashboard.

---

## Key Features

- **Kiosk Mode Attendance (`Mark Attendance`)**
  - Password-free employee check-in and check-out via browser snapshot or live webcam stream.
  - Built-in **Anti-Spoofing Liveness Check** (sharpness, texture, glare rejection, and multi-frame live webcam presence verification).
  - Supports **Auto (In/Out)** with configurable cooldown, **Check-In Only**, and **Check-Out Only** modes.
  - Automatically calculates **On Time / Late** punctuality status and **Working Hours**.
- **Step-by-Step Face Enrollment (`Add New Employee`)**
  - Sequential 5-sample camera capture with pose guidance, live preview strip, undo/reset controls, and employee metadata (Department, Designation, Email).
  - Duplicate name and duplicate face detection using 512-D normalized cosine similarity embeddings.
- **Admin Dashboard & Analytics (`Dashboard`)**
  - Protected by Admin authentication (`.env` credentials).
  - Live animated biometric scanner HUD, real-time KPIs, 4 interactive Plotly charts (Daily Trend, Workforce Donut, Consistent Employees, Weekday Volume), and recent logs.
- **Employee & Attendance Management (`Employees`, `Attendance`)**
  - Case-insensitive directory search, profile editing, Active/Inactive status toggles, and safe cascading delete.
  - Date/employee attendance filters, manual Check-In/Check-Out, Present vs Absent breakdown, and CSV exports.
- **Reports & Diagnostics (`Reports`, `Settings`)**
  - Date-range reports with on-demand chart toggles, punctuality & average working hours summaries, and individual employee history.
  - System configuration (`similarity_threshold`, `camera_index`, `det_size`, `shift_start_time`, `checkout_cooldown_minutes`) and MySQL health diagnostics.

---

## Tech Stack

| Layer | Technology |
| --- | --- |
| Face Detection & Embeddings | InsightFace (`buffalo_l`), ONNX Runtime, OpenCV, NumPy |
| Database | MySQL (`mysql-connector-python`) |
| Web UI & Visualization | Streamlit, Plotly, Pandas |
| Configuration & Auth | `.env` environment variables, constant-time Admin auth |

---

## Project Structure

```text
├── .streamlit/
│   └── config.toml                 # Streamlit dark theme configuration
├── app/
│   ├── database/
│   │   └── connection.py           # MySQL connection & .env loader
│   └── services/
│       ├── attendance_service.py   # Check-In/Out, working hours, punctuality
│       └── face_recognition/
│           ├── face_engine.py      # InsightFace model wrapper
│           ├── liveness.py         # Anti-spoofing & multi-frame liveness
│           └── employee/
│               ├── employee_service.py  # Enrollment, duplicate checks, CRUD
│               ├── recognition.py       # CLI webcam recognition
│               └── registration.py      # CLI webcam registration
├── database/
│   └── schema.sql                  # MySQL database & table definitions
├── scripts/                        # CLI helper & manual hardware check scripts
├── tests/                          # Automated unit & smoke tests
├── ui/
│   ├── assets/                     # Dark-navy biometric background artwork
│   ├── components/                 # Theme CSS, SVG icons, auth, shared cards
│   ├── pages/
│   │   ├── add_new_employee.py     # Sequential 5-sample registration
│   │   ├── attendance.py           # Attendance logs & manual In/Out
│   │   ├── employees.py            # Directory, edit, status & delete
│   │   ├── mark_attendance.py      # Public Kiosk Check-In / Check-Out
│   │   ├── reports.py              # Period analytics & CSV exports
│   │   └── settings.py             # Thresholds, shift & DB diagnostics
│   └── dashboard.py                # Main Admin Dashboard entrypoint
├── .env.example
├── .gitignore
├── LICENSE
└── requirements.txt
```

---

## Quick Start

### 1. Clone the Repository

```bash
git clone https://github.com/ChitranjanAdlak/smart-face-attendance-system.git
cd smart-face-attendance-system
```

### 2. Create Virtual Environment & Install Dependencies

```bash
python -m venv .venv
# Windows PowerShell
.\.venv\Scripts\Activate.ps1
# macOS / Linux
source .venv/bin/activate

pip install -r requirements.txt
```

### 3. Initialize MySQL Database

Run [`database/schema.sql`](database/schema.sql) in MySQL to create the database and tables (`employees`, `face_embeddings`, `attendance`).

### 4. Configure Environment Variables

Copy `.env.example` to `.env` and update your credentials:

```bash
cp .env.example .env
```

```env
DB_HOST=localhost
DB_PORT=3306
DB_USER=your_mysql_user
DB_PASSWORD=your_mysql_password
DB_NAME=smart_attendance

ADMIN_USERNAME=admin
ADMIN_PASSWORD=your_strong_admin_password
```

### 5. Run the Application

```bash
streamlit run ui/dashboard.py
```

Open `http://localhost:8501` in your browser.

---

## Deploying to Streamlit Community Cloud

1. Push your latest changes to GitHub (`main` branch).
2. On [share.streamlit.io](https://share.streamlit.io/), create a new app pointing to `ChitranjanAdlak/smart-face-attendance-system`, branch `main`, and Main file path `ui/dashboard.py`.
3. Add your cloud MySQL credentials and Admin password in **App Settings → Secrets** (same keys as `.env`: `DB_HOST`, `DB_PORT`, `DB_USER`, `DB_PASSWORD`, `DB_NAME`, `ADMIN_USERNAME`, `ADMIN_PASSWORD`).
4. `packages.txt` automatically installs Linux OpenCV system libraries, and browser/phone cameras work over HTTPS out of the box.

---

## Security Notes

- Never commit `.env`, `app_settings.json`, or biometric `.npy` files (already excluded in `.gitignore`).
- Change the default `ADMIN_PASSWORD` in `.env` before deploying to shared networks.
