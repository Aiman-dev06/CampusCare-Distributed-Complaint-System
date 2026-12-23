
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# PostgreSQL settings
DB_HOST = os.getenv("DB_HOST", "localhost")
DB_PORT = os.getenv("DB_PORT", "5432")
DB_USER = os.getenv("DB_USER", "postgres")
DB_PASSWORD = os.getenv("DB_PASSWORD")

# Distributed databases
DATABASES = {
    "MAIN": "COMPLAINT_MAIN",
    "SUB_A": "COMPLAINT_SUB_A",
    "SUB_B": "COMPLAINT_SUB_B"
}


def get_connection_string(database_name):
    if not DB_PASSWORD:
        raise ValueError("Database password is missing in .env file")

    return (
        f"host={DB_HOST} "
        f"port={DB_PORT} "
        f"dbname={database_name} "
        f"user={DB_USER} "
        f"password={DB_PASSWORD}"
    )
