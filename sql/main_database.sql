
-- DISTRIBUTED UNIVERSITY COMPLAINT SYSTEM
-- MAIN CAMPUS DATABASE

CREATE TABLE IF NOT EXISTS users (
    user_id SERIAL PRIMARY KEY,
    full_name VARCHAR(100) NOT NULL,
    username VARCHAR(50) UNIQUE NOT NULL,
    password_hash TEXT NOT NULL,
    role VARCHAR(20) NOT NULL
        CHECK (role IN ('admin', 'student', 'staff')),
    campus VARCHAR(30) NOT NULL
        CHECK (campus IN ('MAIN', 'SUB_A', 'SUB_B')),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS staff (
    staff_id SERIAL PRIMARY KEY,
    full_name VARCHAR(100) NOT NULL,
    username VARCHAR(50) UNIQUE NOT NULL,
    campus VARCHAR(30) NOT NULL,
    department VARCHAR(100)
);

CREATE TABLE IF NOT EXISTS complaint_replica (
    complaint_id VARCHAR(36) PRIMARY KEY,
    student_name VARCHAR(100) NOT NULL,
    student_username VARCHAR(50) NOT NULL,
    campus VARCHAR(30) NOT NULL,
    subject VARCHAR(150) NOT NULL,
    description TEXT NOT NULL,
    status VARCHAR(30) DEFAULT 'Submitted',
    assigned_staff_id INTEGER,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    replicated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- END OF MAIN DATABASE SCRIPT
