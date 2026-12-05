"""Run once to create an admin login:  python create_admin.py"""
import getpass
from werkzeug.security import generate_password_hash
from app import query

username = input("Admin username: ").strip()
password = getpass.getpass("Admin password: ")
query("INSERT INTO admins (username, password_hash) VALUES (%s, %s)",
      (username, generate_password_hash(password)), commit=True)
print("Admin created. You can now log in at /admin/login")
