import getpass
import sqlite3
from pathlib import Path

from werkzeug.security import generate_password_hash

database = Path(__file__).with_name("back2you.db")
email = input("Admin email: ").strip().lower()
password = getpass.getpass("New password (at least 10 characters): ")

if len(password) < 10:
    print("Password must be at least 10 characters.")
else:
    connection = sqlite3.connect(database)
    try:
        account = connection.execute(
            "SELECT user_id FROM users WHERE email = ? COLLATE NOCASE AND role = 'admin'",
            (email,),
        ).fetchone()

        if account:
            connection.execute(
                "UPDATE users SET password_hash = ? WHERE user_id = ?",
                (generate_password_hash(password), account[0]),
            )
            connection.commit()
            print("Admin password updated.")
        else:
            print("No admin account with that email was found in this folder's database.")
    finally:
        connection.close()