# Student Result Management System

A web-based application to manage student results. Admins add students and enter subject marks; students log in with their roll number to view their result, total, percentage and grade.

## Features
- Secure student login and admin login (passwords are hashed)
- Admin: add/delete students, add/update/delete subject marks
- Student: view own result with total, percentage, grade and pass/fail
- Input validation (marks between 0 and 100, duplicate roll numbers blocked)

## Tech Stack
Python, Flask, MySQL, HTML, CSS

## How to Run
1. Install Python 3 and MySQL.
2. Install packages: `pip install -r requirements.txt`
3. Create the database: `mysql -u root -p < schema.sql`
4. Set your MySQL password (Windows: `set DB_PASSWORD=yourpassword`, Mac/Linux: `export DB_PASSWORD=yourpassword`).
5. Create an admin login: `python create_admin.py`
6. Start the app: `python app.py` and open http://127.0.0.1:5000

## Grading
Pass mark is 35 in every subject. Grades: A+ (90+), A (80+), B (70+), C (60+), D (50+), E (35+), F (any subject below 35).

## Project Structure
- `app.py` – routes, login logic, result calculation
- `schema.sql` – database tables
- `create_admin.py` – creates the first admin
- `templates/` – HTML pages, `static/` – CSS
