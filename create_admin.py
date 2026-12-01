
from getpass import getpass
from werkzeug.security import generate_password_hash
from config import get_db_connection

username = input("Enter admin username: ")
password = getpass("Enter admin password: ")

if not username or not password:
    print("Username and password cannot be empty.")
else:
    try:
        connection = get_db_connection()
        cursor = connection.cursor()

        hashed_password = generate_password_hash(password)

        cursor.execute(
            "INSERT INTO admin (username, password) VALUES (%s, %s)",
            (username, hashed_password)
        )

        connection.commit()

        print("Admin account created successfully!")

        cursor.close()
        connection.close()

    except Exception as e:
        print("Error:", e)
