# Cabs for Employees – Employee Cab Management System

A beginner-friendly web application for managing employee commute details, company cabs, trip schedules, trip status and monthly reports.

## Features

- Admin login with securely hashed passwords.
- Dashboard with employee, cab and trip counts.
- Add, view, search, edit and delete employee records.
- Add, view, edit and delete cab and driver records.
- Schedule pickup/drop trips for employees.
- Update trip status: Scheduled, In Progress, Completed or Cancelled.
- Filter schedules by date.
- Monthly reports with print support.
- SQLite for local development; PostgreSQL can be used for deployment.

> This is a portfolio/demo project. It does not provide live GPS tracking, real SMS alerts, driver mobile apps, route optimization or emergency monitoring. Cab status is updated by the administrator.

## Requirements

- Python 3.10 or newer
- VS Code (recommended)
- Internet connection for installing Python packages

## Run on Windows

Open PowerShell in this project folder.

### 1. Create a virtual environment

```powershell
py -m venv .venv
```

### 2. Activate it

```powershell
.venv\Scripts\activate.bat
```

### 3. Install packages

```powershell
python -m pip install -r requirements.txt
```

### 4. Set local environment variables

For the current PowerShell window:

```powershell
$env:SECRET_KEY="change-this-to-a-long-random-value"
$env:ADMIN_USERNAME="admin"
$env:ADMIN_PASSWORD="Choose-A-Strong-Password-123"
```

Use your own unique password. Do not share it or upload it to GitHub.

### 5. Create the database and admin account

```powershell
flask --app app init-db
flask --app app create-admin
```

### 6. Start the website

```powershell
python app.py
```

Open `http://127.0.0.1:5000` in your browser and sign in using the admin username and password you configured.

## Deployment

### Recommended: Render + PostgreSQL

1. Create a GitHub repository and upload the contents of this folder (not the ZIP file itself).
2. Create a PostgreSQL database in Render.
3. Copy its **Internal Database URL**.
4. In Render, choose **New → Web Service** and connect your GitHub repository.
5. Set build command to `pip install -r requirements.txt`.
6. Set start command to `gunicorn app:app`.
7. Add these environment variables in the Render service:
   - `SECRET_KEY`: a long random secret value.
   - `DATABASE_URL`: the PostgreSQL Internal Database URL.
   - `ADMIN_USERNAME`: your chosen admin username.
   - `ADMIN_PASSWORD`: a unique password of at least 10 characters.
8. Deploy the web service.
9. After deployment, open the service Shell (if available) and run:

```bash
flask --app app init-db
flask --app app create-admin
```

10. Open the deployed URL and log in.

**Important:** Do not use SQLite on an ephemeral hosting filesystem for important data. Use PostgreSQL as described above, or a host with persistent disk storage. Check the current hosting provider's database pricing, free-tier limits and shell availability before deployment. The `render.yaml` file is a starter blueprint; configure the PostgreSQL database and connect its URL as an environment variable.

## Suggested testing

- Create an employee with a unique employee ID.
- Create a cab with a unique vehicle number.
- Schedule a pickup or drop trip.
- Change its status to In Progress and then Completed.
- Open Reports and select the month to see the trip.
- Try searching employees and filtering trips by date.

## Project structure

```text
employee_cab_management/
├── app.py
├── requirements.txt
├── Procfile
├── render.yaml
├── README.md
├── .env.example
├── .gitignore
├── templates/
│   ├── base.html
│   ├── login.html
│   ├── dashboard.html
│   ├── employees.html
│   ├── employee_form.html
│   ├── cabs.html
│   ├── cab_form.html
│   ├── trips.html
│   ├── trip_form.html
│   ├── reports.html
│   └── error.html
└── static/
    └── style.css
```

## Future improvements

- Employee self-service login and cab requests.
- GPS integration through a legitimate tracking provider.
- SMS/email notifications.
- Automatic cab allocation and route grouping.
- CSV/PDF report export.
- Role-based accounts for transport managers and drivers.

## Security notes

- Passwords are stored as hashes, not plain text.
- Set a strong `SECRET_KEY` in deployment environment variables.
- Keep `.env` and real credentials out of GitHub.
- Use HTTPS and a managed database for a public deployment.
- This starter is not yet a production transport safety or emergency-response platform.
