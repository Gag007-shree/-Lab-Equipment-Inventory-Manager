
from getpass import getpass
from werkzeug.security import generate_password_hash
from config import get_db_connection

username = "giselle"

new_password = getpass("Enter your new admin password: ")
confirm_password = getpass("Confirm your new password: ")

if not new_password:
    print("Password cannot be empty.")

elif new_password != confirm_password:
    print("Passwords do not match.")

else:
    try:
        connection = get_db_connection()
        cursor = connection.cursor()

        hashed_password = generate_password_hash(new_password)

        cursor.execute(
            "UPDATE admin SET password = %s WHERE username = %s",
            (hashed_password, username)
        )

        connection.commit()

        if cursor.rowcount == 1:
            print("Admin password updated successfully!")
        else:
            print("Admin username not found.")

        cursor.close()
        connection.close()

    except Exception as e:
        print("Error:", e)
