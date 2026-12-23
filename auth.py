
import psycopg
from config import DATABASES, get_connection_string
from security import hash_password, verify_password


def create_user(full_name, username, password, role, campus):
    if role not in ("admin", "student", "staff"):
        print("Invalid role.")
        return False

    if campus not in ("MAIN", "SUB_A", "SUB_B"):
        print("Invalid campus.")
        return False

    connection = None

    try:
        connection = psycopg.connect(
            get_connection_string(DATABASES["MAIN"])
        )

        with connection.cursor() as cursor:
            cursor.execute(
                """
                INSERT INTO users (
                    full_name, username, password_hash, role, campus
                )
                VALUES (%s, %s, %s, %s, %s)
                """,
                (
                    full_name,
                    username,
                    hash_password(password),
                    role,
                    campus
                )
            )

        connection.commit()
        return True

    except Exception as error:
        if connection:
            connection.rollback()

        print("User creation error:", error)
        return False

    finally:
        if connection:
            connection.close()


def login_user(username, password):
    connection = None

    try:
        connection = psycopg.connect(
            get_connection_string(DATABASES["MAIN"])
        )

        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT user_id, full_name, username,
                       password_hash, role, campus
                FROM users
                WHERE username = %s
                """,
                (username,)
            )

            user = cursor.fetchone()

        if user and verify_password(password, user[3]):
            return {
                "user_id": user[0],
                "full_name": user[1],
                "username": user[2],
                "role": user[4],
                "campus": user[5]
            }

        return None

    except Exception as error:
        print("Login error:", error)
        return None

    finally:
        if connection:
            connection.close()
