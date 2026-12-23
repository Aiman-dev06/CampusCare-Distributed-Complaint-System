
import os
import subprocess
from pathlib import Path
from datetime import datetime

from config import DATABASES, DB_HOST, DB_PORT, DB_USER, DB_PASSWORD


# PostgreSQL 19 backup tool
PG_DUMP = r"C:\Program Files\PostgreSQL\19\bin\pg_dump.exe"

# Backup folder
PROJECT_FOLDER = Path(__file__).resolve().parent
BACKUP_FOLDER = PROJECT_FOLDER / "backups"


def create_backups():
    if not DB_PASSWORD:
        print("ERROR: Database password is missing in .env")
        return

    if not Path(PG_DUMP).exists():
        print("ERROR: pg_dump.exe was not found.")
        return

    BACKUP_FOLDER.mkdir(exist_ok=True)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    environment = os.environ.copy()
    environment["PGPASSWORD"] = DB_PASSWORD

    print("\n===== CAMPUSCARE DATABASE BACKUP =====\n")

    for campus, database_name in DATABASES.items():
        backup_file = BACKUP_FOLDER / f"{database_name}_{timestamp}.dump"

        command = [
            PG_DUMP,
            "-h", DB_HOST,
            "-p", str(DB_PORT),
            "-U", DB_USER,
            "-F", "c",
            "-f", str(backup_file),
            database_name
        ]

        try:
            subprocess.run(
                command,
                env=environment,
                check=True,
                capture_output=True,
                text=True
            )

            print(f"{database_name}: BACKUP SUCCESSFUL")
            print(f"File: {backup_file.name}\n")

        except subprocess.CalledProcessError as error:
            print(f"{database_name}: BACKUP FAILED")
            print(error.stderr)

    print("===== BACKUP PROCESS COMPLETED =====")


if __name__ == "__main__":
    create_backups()
