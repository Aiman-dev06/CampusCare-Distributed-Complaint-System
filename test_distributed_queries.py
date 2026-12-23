
from distributed_queries import (
    get_all_distributed_complaints,
    get_campus_complaint_counts,
    get_status_wise_counts,
    get_pending_events
)


def print_section(title):
    print("\n" + "=" * 65)
    print(title)
    print("=" * 65)


if __name__ == "__main__":

    try:
        # 1. Distributed SELECT
        print_section("1. DISTRIBUTED SELECT QUERY")

        complaints = get_all_distributed_complaints()

        if complaints:
            for complaint in complaints:
                print(complaint)
        else:
            print("No complaints found.")

        # 2. Distributed COUNT
        print_section("2. CAMPUS-WISE COMPLAINT COUNT")

        counts = get_campus_complaint_counts()

        for item in counts:
            print(item)

        # 3. Distributed GROUP BY
        print_section("3. STATUS-WISE COMPLAINT COUNT")

        status_counts = get_status_wise_counts()

        if status_counts:
            for item in status_counts:
                print(item)
        else:
            print("No status records found.")

        # 4. Pending Synchronization
        print_section("4. PENDING SYNCHRONIZATION EVENTS")

        pending = get_pending_events()

        if pending:
            for event in pending:
                print(event)
        else:
            print("No pending synchronization events.")

        print_section("ALL DISTRIBUTED QUERY TESTS COMPLETED")

    except Exception as error:
        print("\nTEST FAILED!")
        print("Error:", error)
