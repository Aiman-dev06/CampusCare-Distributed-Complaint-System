
-- ==========================================
-- CAMPUSCARE - ADVANCED DBMS QUERIES
-- ==========================================

-- DATABASE 1: COMPLAINT_MAIN
-- Run these queries in COMPLAINT_MAIN


-- 1. SELECT + WHERE + ORDER BY
SELECT complaint_id, student_name, campus, subject, status
FROM complaint_replica
WHERE status = 'Resolved'
ORDER BY created_at DESC;


-- 2. GROUP BY + COUNT
SELECT campus, COUNT(*) AS total_complaints
FROM complaint_replica
GROUP BY campus
ORDER BY total_complaints DESC;


-- 3. GROUP BY + HAVING
SELECT campus, COUNT(*) AS total_complaints
FROM complaint_replica
GROUP BY campus
HAVING COUNT(*) >= 1;


-- 4. SUBQUERY
SELECT complaint_id, student_name, subject, status
FROM complaint_replica
WHERE campus IN (
    SELECT campus
    FROM complaint_replica
    GROUP BY campus
    HAVING COUNT(*) > 0
);


-- 5. JOIN
SELECT
    c.complaint_id,
    c.student_name,
    c.subject,
    c.status,
    s.full_name AS assigned_staff
FROM complaint_replica c
LEFT JOIN staff s
ON c.assigned_staff_id = s.staff_id;


-- 6. CREATE VIEW
CREATE OR REPLACE VIEW resolved_complaints AS
SELECT complaint_id, student_name, campus, subject, status
FROM complaint_replica
WHERE status = 'Resolved';


-- 7. VIEW RESULT
SELECT * FROM resolved_complaints;


-- 8. CREATE INDEX
CREATE INDEX IF NOT EXISTS idx_replica_campus
ON complaint_replica(campus);

CREATE INDEX IF NOT EXISTS idx_replica_status
ON complaint_replica(status);


-- 9. TRANSACTION - SAFE ROLLBACK DEMONSTRATION
BEGIN;

UPDATE complaint_replica
SET status = 'In Progress'
WHERE complaint_id = 'INVALID-TEST-ID';

ROLLBACK;


-- 10. QUERY EXECUTION PLAN
EXPLAIN ANALYZE
SELECT *
FROM complaint_replica
WHERE campus = 'SUB_A';


-- ==========================================
-- DATABASE 2: COMPLAINT_SUB_A
-- Run these separately in COMPLAINT_SUB_A
-- ==========================================

SELECT *
FROM complaints
WHERE status = 'Resolved'
ORDER BY created_at DESC;


SELECT status, COUNT(*) AS total
FROM complaints
GROUP BY status;


SELECT campus, COUNT(*) AS total
FROM complaints
GROUP BY campus;


SELECT *
FROM complaints
WHERE status = (
    SELECT status
    FROM complaints
    GROUP BY status
    ORDER BY COUNT(*) DESC
    LIMIT 1
);


CREATE INDEX IF NOT EXISTS idx_complaints_status
ON complaints(status);

CREATE INDEX IF NOT EXISTS idx_complaints_student
ON complaints(student_username);


CREATE OR REPLACE VIEW sub_a_complaints AS
SELECT complaint_id, student_name, subject, status
FROM complaints;


SELECT * FROM sub_a_complaints;


EXPLAIN ANALYZE
SELECT *
FROM complaints
WHERE status = 'Resolved';


-- ==========================================
-- DATABASE 3: COMPLAINT_SUB_B
-- Run these separately in COMPLAINT_SUB_B
-- ==========================================

SELECT *
FROM complaints
ORDER BY created_at DESC;


SELECT status, COUNT(*) AS total
FROM complaints
GROUP BY status;


SELECT *
FROM complaints
WHERE status = 'Submitted';


CREATE INDEX IF NOT EXISTS idx_sub_b_status
ON complaints(status);


CREATE OR REPLACE VIEW sub_b_complaints AS
SELECT complaint_id, student_name, subject, status
FROM complaints;


SELECT * FROM sub_b_complaints;


EXPLAIN ANALYZE
SELECT *
FROM complaints
WHERE status = 'Submitted';
