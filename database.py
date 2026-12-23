
import json
import psycopg

from config import DATABASES, get_connection_string


VALID_STATUSES = (
    "Submitted",
    "Assigned",
    "In Progress",
    "Resolved"
)


def connect_to_database(database_name):
    try:
        return psycopg.connect(
            get_connection_string(database_name)
        )
    except Exception as error:
        print(f"Database connection error: {error}")
        return None


def test_all_connections():
    print("\nTesting Distributed Database Connections...\n")

    for campus, database_name in DATABASES.items():
        connection = connect_to_database(database_name)

        if connection:
            print(f"{campus}: {database_name} - CONNECTED")
            connection.close()
        else:
            print(f"{campus}: {database_name} - FAILED")


def ensure_sync_queue(connection):
    with connection.cursor() as cursor:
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
    connection.commit()


def queue_event(connection, complaint_id, event_type, payload):
    with connection.cursor() as cursor:
        cursor.execute("""
            INSERT INTO sync_outbox (
                complaint_id,
                event_type,
                payload
            )
            VALUES (%s, %s, %s::jsonb)
        """, (
            complaint_id,
            event_type,
            json.dumps(payload)
        ))


def sync_pending_complaints(campus):
    database_name = DATABASES.get(campus)

    if campus not in ("SUB_A", "SUB_B") or not database_name:
        print("Invalid campus for synchronization.")
        return False

    local_connection = None
    main_connection = None

    try:
        local_connection = connect_to_database(database_name)
        main_connection = connect_to_database(DATABASES["MAIN"])

        if not local_connection or not main_connection:
            raise Exception("Could not connect to both databases.")

        ensure_sync_queue(local_connection)

        with local_connection.cursor() as cursor:
            cursor.execute("""
                SELECT event_id, complaint_id, event_type, payload
                FROM sync_outbox
                WHERE synced_at IS NULL
                ORDER BY event_id
            """)
            events = cursor.fetchall()

        for event_id, complaint_id, event_type, payload in events:
            try:
                if isinstance(payload, str):
                    payload = json.loads(payload)

                with main_connection.cursor() as cursor:

                    if event_type == "NEW_COMPLAINT":
                        cursor.execute("""
                            INSERT INTO complaint_replica (
                                complaint_id,
                                student_name,
                                student_username,
                                campus,
                                subject,
                                description,
                                status,
                                created_at,
                                updated_at,
                                replicated_at
                            )
                            VALUES (
                                %s, %s, %s, %s, %s, %s,
                                'Submitted',
                                CURRENT_TIMESTAMP,
                                CURRENT_TIMESTAMP,
                                CURRENT_TIMESTAMP
                            )
                            ON CONFLICT (complaint_id)
                            DO NOTHING
                        """, (
                            complaint_id,
                            payload["student_name"],
                            payload["student_username"],
                            campus,
                            payload["subject"],
                            payload["description"]
                        ))

                    elif event_type == "COMPLAINT_UPDATE":
                        cursor.execute("""
                            UPDATE complaint_replica
                            SET status = %s,
                                assigned_staff_id = %s,
                                updated_at = CURRENT_TIMESTAMP
                            WHERE complaint_id = %s
                              AND campus = %s
                        """, (
                            payload["status"],
                            payload["assigned_staff_id"],
                            complaint_id,
                            campus
                        ))

                        if cursor.rowcount == 0:
                            raise Exception(
                                "Complaint not found in Main database."
                            )

                # Commit central change first.
                main_connection.commit()

                # Mark event synchronized only after central commit.
                with local_connection.cursor() as cursor:
                    cursor.execute("""
                        UPDATE sync_outbox
                        SET synced_at = CURRENT_TIMESTAMP,
                            attempts = attempts + 1,
                            last_error = NULL
                        WHERE event_id = %s
                    """, (event_id,))

                local_connection.commit()

                print(
                    f"Event {event_id}: {complaint_id} synchronized."
                )

            except Exception as event_error:
                main_connection.rollback()
                local_connection.rollback()

                with local_connection.cursor() as cursor:
                    cursor.execute("""
                        UPDATE sync_outbox
                        SET attempts = attempts + 1,
                            last_error = %s
                        WHERE event_id = %s
                    """, (str(event_error), event_id))

                local_connection.commit()

                print(
                    f"Event {event_id} remains pending: {event_error}"
                )

        return True

    except Exception as error:
        print("Synchronization error:", error)
        return False

    finally:
        if local_connection:
            local_connection.close()

        if main_connection:
            main_connection.close()


def add_complaint(complaint):
    campus = complaint["campus"]
    database_name = DATABASES.get(campus)

    if campus not in ("SUB_A", "SUB_B") or not database_name:
        print("Invalid campus.")
        return False

    local_connection = None

    try:
        local_connection = connect_to_database(database_name)

        if not local_connection:
            return False

        ensure_sync_queue(local_connection)

        # Complaint and outbox event are one local transaction.
        with local_connection.cursor() as cursor:
            cursor.execute("""
                INSERT INTO complaints (
                    complaint_id,
                    student_name,
                    student_username,
                    campus,
                    subject,
                    description,
                    created_at,
                    updated_at
                )
                VALUES (
                    %s, %s, %s, %s, %s, %s,
                    CURRENT_TIMESTAMP,
                    CURRENT_TIMESTAMP
                )
            """, (
                complaint["complaint_id"],
                complaint["student_name"],
                complaint["student_username"],
                campus,
                complaint["subject"],
                complaint["description"]
            ))

            queue_event(
                local_connection,
                complaint["complaint_id"],
                "NEW_COMPLAINT",
                complaint
            )

        local_connection.commit()

        print("Complaint saved in local database.")

        # Attempt immediate central replication.
        sync_pending_complaints(campus)

        print("Synchronization attempt completed.")
        return True

    except Exception as error:
        print("Complaint submission failed:", error)

        if local_connection:
            local_connection.rollback()

        return False

    finally:
        if local_connection:
            local_connection.close()


def update_complaint_record(
    complaint_id,
    campus,
    staff_id,
    status
):
    if campus not in ("SUB_A", "SUB_B"):
        print("Invalid campus.")
        return False

    if status not in VALID_STATUSES:
        print("Invalid complaint status.")
        return False

    local_connection = None

    try:
        local_connection = connect_to_database(
            DATABASES[campus]
        )

        if not local_connection:
            return False

        ensure_sync_queue(local_connection)

        # Update local complaint and queue its central update
        # in the same local transaction.
        with local_connection.cursor() as cursor:
            cursor.execute("""
                UPDATE complaints
                SET status = %s,
                    assigned_staff_id = %s,
                    updated_at = CURRENT_TIMESTAMP
                WHERE complaint_id = %s
            """, (
                status,
                staff_id,
                complaint_id
            ))

            if cursor.rowcount == 0:
                raise Exception(
                    "Complaint not found in campus database."
                )

            queue_event(
                local_connection,
                complaint_id,
                "COMPLAINT_UPDATE",
                {
                    "status": status,
                    "assigned_staff_id": staff_id
                }
            )

        local_connection.commit()

        print("Local complaint and assignment updated.")

        # Retry pending events, including this new event.
        sync_pending_complaints(campus)

        return True

    except Exception as error:
        print("Complaint update failed:", error)

        if local_connection:
            local_connection.rollback()

        return False

    finally:
        if local_connection:
            local_connection.close()


def update_complaint_status(complaint_id, campus, status):
    return update_complaint_record(
        complaint_id,
        campus,
        None,
        status
    )


def get_pending_sync_count(campus):
    if campus not in ("SUB_A", "SUB_B"):
        return 0

    connection = None

    try:
        connection = connect_to_database(DATABASES[campus])

        if not connection:
            return -1

        ensure_sync_queue(connection)

        with connection.cursor() as cursor:
            cursor.execute("""
                SELECT COUNT(*)
                FROM sync_outbox
                WHERE synced_at IS NULL
            """)
            return cursor.fetchone()[0]

    except Exception as error:
        print("Pending synchronization check failed:", error)
        return -1

    finally:
        if connection:
            connection.close()


if __name__ == "__main__":
    test_all_connections()

    print("\nRetrying pending synchronization...\n")

    for campus in ("SUB_A", "SUB_B"):
        sync_pending_complaints(campus)
        print(
            campus,
            "pending events:",
            get_pending_sync_count(campus)
        )
