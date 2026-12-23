
import psycopg

from config import DATABASES, get_connection_string


# -----------------------------------------
# Database Connection
# -----------------------------------------

def connect_to_database(database_key):
    database_name = DATABASES[database_key]

    return psycopg.connect(
        get_connection_string(database_name)
    )


# -----------------------------------------
# 1. Distributed SELECT Query
# Retrieve complaints from all campuses
# -----------------------------------------

def get_all_distributed_complaints():

    all_complaints = []

    campus_queries = {
        "MAIN": """
            SELECT complaint_id, student_name, campus,
                   subject, status
            FROM complaint_replica
            WHERE campus = 'MAIN'
        """,

        "SUB_A": """
            SELECT complaint_id, student_name, campus,
                   subject, status
            FROM complaints
            WHERE campus = 'SUB_A'
        """,

        "SUB_B": """
            SELECT complaint_id, student_name, campus,
                   subject, status
            FROM complaints
            WHERE campus = 'SUB_B'
        """
    }

    for campus, query in campus_queries.items():

        connection = None

        try:
            connection = connect_to_database(campus)

            with connection.cursor() as cursor:
                cursor.execute(query)
                rows = cursor.fetchall()

                for row in rows:
                    all_complaints.append({
                        "complaint_id": row[0],
                        "student_name": row[1],
                        "campus": row[2],
                        "subject": row[3],
                        "status": row[4],
                        "source_database": DATABASES[campus]
                    })

        finally:
            if connection:
                connection.close()

    return all_complaints


# -----------------------------------------
# 2. Distributed COUNT Query
# Count complaints campus-wise
# -----------------------------------------

def get_campus_complaint_counts():

    counts = []

    campus_queries = {
        "MAIN": """
            SELECT COUNT(*)
            FROM complaint_replica
            WHERE campus = 'MAIN'
        """,

        "SUB_A": """
            SELECT COUNT(*)
            FROM complaints
            WHERE campus = 'SUB_A'
        """,

        "SUB_B": """
            SELECT COUNT(*)
            FROM complaints
            WHERE campus = 'SUB_B'
        """
    }

    for campus, query in campus_queries.items():

        connection = None

        try:
            connection = connect_to_database(campus)

            with connection.cursor() as cursor:
                cursor.execute(query)
                total = cursor.fetchone()[0]

                counts.append({
                    "campus": campus,
                    "database": DATABASES[campus],
                    "total_complaints": total
                })

        finally:
            if connection:
                connection.close()

    return counts


# -----------------------------------------
# 3. Distributed GROUP BY Query
# Count complaints according to status
# -----------------------------------------

def get_status_wise_counts():

    results = []

    campus_queries = {
        "MAIN": """
            SELECT status, COUNT(*)
            FROM complaint_replica
            WHERE campus = 'MAIN'
            GROUP BY status
            ORDER BY status
        """,

        "SUB_A": """
            SELECT status, COUNT(*)
            FROM complaints
            WHERE campus = 'SUB_A'
            GROUP BY status
            ORDER BY status
        """,

        "SUB_B": """
            SELECT status, COUNT(*)
            FROM complaints
            WHERE campus = 'SUB_B'
            GROUP BY status
            ORDER BY status
        """
    }

    for campus, query in campus_queries.items():

        connection = None

        try:
            connection = connect_to_database(campus)

            with connection.cursor() as cursor:
                cursor.execute(query)
                rows = cursor.fetchall()

                for row in rows:
                    results.append({
                        "campus": campus,
                        "status": row[0],
                        "total": row[1]
                    })

        finally:
            if connection:
                connection.close()

    return results


# -----------------------------------------
# 4. Distributed Pending Synchronization
# Check pending events in sub-campuses
# -----------------------------------------

def get_pending_events():

    pending_events = []

    for campus in ("SUB_A", "SUB_B"):

        connection = None

        try:
            connection = connect_to_database(campus)

            with connection.cursor() as cursor:

                # Ensure the synchronization table exists
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS sync_outbox (
                        event_id BIGSERIAL PRIMARY KEY,
                        complaint_id VARCHAR(36) NOT NULL,
                        event_type VARCHAR(30) NOT NULL,
                        payload JSONB NOT NULL,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        synced_at TIMESTAMP NULL,
                        attempts INTEGER DEFAULT 0,
                        last_error TEXT
                    )
                """)

                cursor.execute("""
                    SELECT event_id, complaint_id,
                           event_type, attempts, last_error
                    FROM sync_outbox
                    WHERE synced_at IS NULL
                    ORDER BY event_id
                """)

                rows = cursor.fetchall()

                for row in rows:
                    pending_events.append({
                        "campus": campus,
                        "event_id": row[0],
                        "complaint_id": row[1],
                        "event_type": row[2],
                        "attempts": row[3],
                        "last_error": row[4]
                    })

            connection.commit()

        finally:
            if connection:
                connection.close()

    return pending_events
