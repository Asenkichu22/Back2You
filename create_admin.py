import getpass
import os
import sqlite3
from database import get_db_connection, initialize_database
from werkzeug.security import generate_password_hash


def main():
    initialize_database()
    print('Create the first Back2You administrator. This tool does not expose admin signup on the website.')
    name = input('Admin name: ').strip()
    email = input('Admin email: ').strip().lower()
    password = getpass.getpass('Admin password (10+ characters): ')
    if not name or len(name) > 100 or '@' not in email or len(password) < 10:
        raise SystemExit('Please provide a name, valid email, and password of at least 10 characters.')
    connection = get_db_connection()
    try:
        connection.execute('INSERT INTO users(name,email,password_hash,role) VALUES(?,?,?,?)', (name,email,generate_password_hash(password),'admin'))
        connection.commit()
    except sqlite3.IntegrityError:
        connection.rollback()
        raise SystemExit('That email already has an account. Promote an account using the documented SQL command instead.')
    finally:
        connection.close()
    print('Administrator account created. Log in through /login.')


if __name__ == '__main__':
    main()
