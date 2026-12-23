
-- SUB CAMPUS A DATABASE

CREATE TABLE IF NOT EXISTS complaints (
    complaint_id VARCHAR(36) PRIMARY KEY,
    student_name VARCHAR(100) NOT NULL,
    student_username VARCHAR(50) NOT NULL,
    campus VARCHAR(30) DEFAULT 'SUB_A',
    subject VARCHAR(150) NOT NULL,
    description TEXT NOT NULL,
    status VARCHAR(30) DEFAULT 'Submitted',
    assigned_staff_id INTEGER,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- END OF SUB CAMPUS A SCRIPT
