# 🐾 VetHub Management System
 
A full-stack web-based pet clinic management system built with HTML/CSS/JavaScript, Python Flask, and MySQL.
 
---
 
## 👥 User Roles
 
| Role  | Access Level |
|-------|-------------|
| Admin | Full access — manage pets, owners, appointments, and staff |
| Staff | Limited access — view records and update appointment status only |
 
---
 
## 📁 Project Structure
 
```
vethub/
├── landing.html      # Landing page with role-based login modal
├── vethub_app.html   # Main dashboard (all tabs and features)
├── app.py            # Flask backend (REST API + JWT auth)
├── schema.sql        # MySQL database schema
├── requirements.txt  # Python dependencies
└── README.md
```
 
---
 
## ⚙️ Setup Instructions
 
### 1. Database
```bash
mysql -u root -p < schema.sql
```
 
### 2. Python Environment
```bash
pip install -r requirements.txt
```
 
### 3. Configure Database
Edit `app.py` and update your credentials:
```python
app.config['MYSQL_HOST'] = 'localhost'
app.config['MYSQL_USER'] = 'root'
app.config['MYSQL_PASSWORD'] = 'your_password'
app.config['MYSQL_DB'] = 'vethub'
```
 
### 4. Run the App
```bash
python app.py
```
 
Then open your browser and go to:
```
http://localhost:5000
```
 
### 5. First-Time Setup (Create Default Accounts)
After running the app, call this once to create default admin and staff accounts:
```bash
curl -X POST http://localhost:5000/api/setup
```
 
Default credentials:
| Role  | Username | Password |
|-------|----------|----------|
| Admin | admin    | admin123 |
| Staff | staff    | staff123 |
 
---
 
## 🔐 Authentication
 
- Login is handled via **JWT (JSON Web Token)**
- Passwords are hashed using **bcrypt**
- Tokens expire after **8 hours**
- Role-based access control protects all sensitive endpoints
---
 
## 📡 API Endpoints
 
### Auth
| Method | Route | Access | Description |
|--------|-------|--------|-------------|
| POST | /api/setup | Public | Create default accounts (first-time only) |
| POST | /api/login | Public | Login and receive JWT token |
| GET | /api/me | Any user | Get current logged-in user info |
 
### Owners
| Method | Route | Access | Description |
|--------|-------|--------|-------------|
| GET | /api/owners | Any user | List all owners |
| POST | /api/owners | Any user | Add new owner |
 
### Pets
| Method | Route | Access | Description |
|--------|-------|--------|-------------|
| GET | /api/pets | Any user | List all pets with owner info |
| POST | /api/pets | Any user | Add new pet |
| DELETE | /api/pets/:id | Admin only | Delete pet and its appointments |
 
### Appointments
| Method | Route | Access | Description |
|--------|-------|--------|-------------|
| GET | /api/appointments | Any user | List all appointments |
| POST | /api/appointments | Any user | Book new appointment |
| PATCH | /api/appointments/:id | Any user | Update appointment status |
| DELETE | /api/appointments/:id | Admin only | Delete appointment |
 
### Staff / Users
| Method | Route | Access | Description |
|--------|-------|--------|-------------|
| GET | /api/users | Admin only | List all staff accounts |
| POST | /api/users | Admin only | Add new staff account |
| DELETE | /api/users/:id | Admin only | Delete staff account |
 
---
 
## 🗄️ Database Schema
 
```
owners
  └── owner_id (PK)
  └── name
  └── contact
  └── created_at
 
pets
  └── pet_id (PK)
  └── owner_id (FK → owners)
  └── pet_name
  └── type (Dog/Cat/Bird/Rabbit/Hamster/Fish/Other)
  └── breed
  └── created_at
 
appointments
  └── appointment_id (PK)
  └── pet_id (FK → pets)
  └── date
  └── time
  └── reason
  └── status (Pending/Done/Cancelled)
  └── created_at
 
users
  └── user_id (PK)
  └── username (unique)
  └── password_hash
  └── role (admin/staff)
  └── full_name
  └── created_at
```
 
---
 
## Features
 
- Animated landing page with role-based login modal
- Dashboard with live statistics (total pets, pending/done appointments)
- Add Pet & Owner in one form (linked records)
- Search and filter pets by name or owner
- Book appointments with date, time, and reason
- Filter appointments by status (Pending / Done / Cancelled)
- Update appointment status
- Admin-only delete with cascade (deleting pet removes its appointments)
- Staff management — add and remove staff accounts (admin only)
- Staff view banner — restricted UI shown to non-admin users
- Logout confirmation modal
---
 
## Tech Stack
 
| Layer | Technology |
|-------|-----------|
| Frontend | HTML, CSS, JavaScript |
| Styling | Tailwind CSS, Google Fonts (Nunito, Fraunces) |
| Backend | Python, Flask |
| Authentication | JWT (PyJWT), bcrypt |
| Database | MySQL |
| API Style | REST API |
 
---
 
## Future Improvements
 
- Full frontend-to-backend API integration for all tabs
- Environment variable support for sensitive credentials (.env)
- Appointment conflict/double-booking detection
- Patient medical history and records
- Email or SMS appointment reminders
- Deployment to cloud server (AWS, Railway, etc.)