
import uuid
from database import add_complaint

sample_complaint = {
    "complaint_id": str(uuid.uuid4()),
    "student_name": "Ali Ahmed",
    "student_username": "ali123",
    "campus": "SUB_A",
    "subject": "Classroom Issue",
    "description": "Classroom projector is not working."
}

result = add_complaint(sample_complaint)

if result:
    print("\nTEST PASSED: Complaint submitted and replicated.")
    print("Complaint ID:", sample_complaint["complaint_id"])
else:
    print("\nTEST FAILED: Complaint was not submitted.")
