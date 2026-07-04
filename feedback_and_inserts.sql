-- ============================================================
-- Child Care Management System
-- PART A: FEEDBACK TABLE  (run once, adds to existing schema)
-- PART B: SAMPLE INSERT QUERIES — Staff, Parents, Children
--         organised by Center (CC-001 to CC-005)
-- ============================================================

USE childrencare_db;

-- ============================================================
-- PART A  —  FEEDBACK TABLE
-- ============================================================

CREATE TABLE IF NOT EXISTS feedback (
    feedback_id   INT AUTO_INCREMENT PRIMARY KEY,
    parent_id     INT NOT NULL,
    feedback_type ENUM('staff', 'service') NOT NULL
                  COMMENT '"staff" = rating for a staff member; "service" = rating for a center',
    target_id     INT NOT NULL
                  COMMENT 'staff_id when feedback_type=staff; center_id (numeric part) when feedback_type=service',
    rating        TINYINT NOT NULL CHECK (rating BETWEEN 1 AND 5),
    comment       TEXT,
    is_anonymous  BOOLEAN DEFAULT FALSE,
    created_at    TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (parent_id) REFERENCES parent(parent_id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_feedback_parent ON feedback(parent_id);
CREATE INDEX IF NOT EXISTS idx_feedback_type   ON feedback(feedback_type, target_id);

-- Sample feedback rows (requires parents + staff to exist first)
-- parent_id 1 → Venkatesh R  |  staff_id 1 → Anitha Kumar  |  center CC-001 = target_id = 1 (row order)
-- Adjust IDs to match your actual auto-incremented values.

INSERT INTO feedback (parent_id, feedback_type, target_id, rating, comment, is_anonymous) VALUES
(1, 'staff',   1, 5, 'Anitha is wonderful with the children. Very attentive.',       FALSE),
(1, 'service', 1, 4, 'Little Stars is a clean and well-managed center.',              FALSE),
(2, 'staff',   2, 4, 'Rajesh handles the kids patiently and professionally.',         FALSE),
(2, 'service', 2, 5, 'Happy Kids Day Care exceeded our expectations.',                TRUE),
(3, 'staff',   3, 3, 'Meena is good but communication could be more frequent.',       FALSE),
(3, 'service', 3, 4, 'Tiny Tots is comfortable and safe for our daughter.',           FALSE),
(4, 'staff',   4, 5, 'Suresh is incredibly dedicated. Aditya loves coming here.',     FALSE),
(4, 'service', 4, 5, 'Bright Future Kids Zone is the best daycare we have tried.',    TRUE),
(5, 'staff',   1, 4, 'Staff in general are caring and responsive.',                   TRUE),
(5, 'service', 5, 3, 'Sunshine is decent but the activity schedule needs variety.',   FALSE);


-- ============================================================
-- PART B  —  INSERT QUERIES PER CENTER
-- ============================================================
-- NOTE: Passwords below are hashed placeholders identical to the
-- sample data (plain-text: staff123 / parent123).
-- Replace with werkzeug generate_password_hash() output in production.
-- ============================================================

-- ─────────────────────────────────────────────────────────────
-- CC-001  Little Stars Child Care — Chennai
-- ─────────────────────────────────────────────────────────────

-- Staff for CC-001
INSERT INTO staff
    (staff_name, staff_email, phone_number, address, dob, role, gender,
     qualification, joining_date, aadhar_number, password, center_id)
VALUES
('Kaviya Vasanth',  'kaviya@childcare.com',  '+91 9876501001',
 '5 Besant Nagar, Chennai',       '1993-04-12', 'staff', 'Female',
 'B.Ed Early Childhood', '2024-01-15', '111122223333',
 'pbkdf2:sha256:600000$staff123$staff123staff123staff123staff123staff123staff123staff123staff123staff123staff123staff123staff123staff123',
 'CC-001'),

('Dharani Selvi',   'dharani@childcare.com', '+91 9876501002',
 '22 T Nagar, Chennai',           '1991-09-28', 'staff', 'Female',
 'Diploma in Child Psychology',   '2023-06-01', '111122224444',
 'pbkdf2:sha256:600000$staff123$staff123staff123staff123staff123staff123staff123staff123staff123staff123staff123staff123staff123staff123',
 'CC-001'),

('Nilan Raj',       'nilan@childcare.com',   '+91 9876501003',
 '8 Adyar, Chennai',              '1989-07-15', 'staff', 'Male',
 'B.Sc Child Development',        '2022-08-10', '111122225555',
 'pbkdf2:sha256:600000$staff123$staff123staff123staff123staff123staff123staff123staff123staff123staff123staff123staff123staff123staff123',
 'CC-001');

-- Parents for CC-001
INSERT INTO parent
    (parent_name, parent_email, phone_number, address, pincode, relationship,
     id_proof_number, occupation, alternate_number, password, center_id)
VALUES
('Ramadevi N',      'ramadevi@gmail.com',    '+91 9900001001',
 '12 Velachery, Chennai',  '600042', 'Mother', 'AAAAB1234C',
 'Homemaker', '+91 8800001001',
 'pbkdf2:sha256:600000$parent123$parent123parent123parent123parent123parent123parent123parent123parent123parent123parent123parent123parent123parent123',
 'CC-001'),

('Kumaran P',       'kumaran@gmail.com',     '+91 9900001002',
 '45 Kodambakkam, Chennai','600024', 'Father', 'BBBBC5678D',
 'IT Manager', '+91 8800001002',
 'pbkdf2:sha256:600000$parent123$parent123parent123parent123parent123parent123parent123parent123parent123parent123parent123parent123parent123parent123',
 'CC-001'),

('Nivetha N',       'nivetha@gmail.com',     '+91 9900001003',
 '78 Porur, Chennai',      '600116', 'Mother', 'CCCCE9012F',
 'Bank Officer', '+91 8800001003',
 'pbkdf2:sha256:600000$parent123$parent123parent123parent123parent123parent123parent123parent123parent123parent123parent123parent123parent123parent123',
 'CC-001');

-- Children for CC-001  (parent_id values match insertion order above;
--  adjust if your auto-increment differs: query with SELECT parent_id FROM parent WHERE parent_email='...';)
INSERT INTO children
    (center_id, child_name, dob, gender, blood_group, allergies,
     medical_notes, emergency_contact, parent_id, admission_date, plan_type)
VALUES
('CC-001', 'Arjun Ramadevi',  '2021-05-10', 'Male',   'B+',  'None',
 'Healthy', '+91 9900001001',
 (SELECT parent_id FROM parent WHERE parent_email='ramadevi@gmail.com'),
 '2024-02-01', 'Standard Care'),

('CC-001', 'Preethi Kumaran', '2020-11-22', 'Female', 'O+',  'Milk',
 'Mild lactose intolerance', '+91 9900001002',
 (SELECT parent_id FROM parent WHERE parent_email='kumaran@gmail.com'),
 '2024-03-15', 'Premium Care'),

('CC-001', 'Nila Nivetha',    '2022-02-14', 'Female', 'A+',  'None',
 'Regular checkups', '+91 9900001003',
 (SELECT parent_id FROM parent WHERE parent_email='nivetha@gmail.com'),
 '2024-06-01', 'Basic Care');


-- ─────────────────────────────────────────────────────────────
-- CC-002  Happy Kids Day Care — Coimbatore
-- ─────────────────────────────────────────────────────────────

-- Staff for CC-002
INSERT INTO staff
    (staff_name, staff_email, phone_number, address, dob, role, gender,
     qualification, joining_date, aadhar_number, password, center_id)
VALUES
('Senthil Kumar',   'senthil@childcare.com', '+91 9876502001',
 '33 Gandhipuram, Coimbatore', '1990-03-20', 'staff', 'Male',
 'B.Ed', '2023-01-10', '222233334444',
 'pbkdf2:sha256:600000$staff123$staff123staff123staff123staff123staff123staff123staff123staff123staff123staff123staff123staff123staff123',
 'CC-002'),

('Jayanthi A',      'jayanthi@childcare.com','+91 9876502002',
 '11 RS Puram, Coimbatore',    '1994-08-05', 'staff', 'Female',
 'Diploma in Early Education', '2022-11-01', '222233335555',
 'pbkdf2:sha256:600000$staff123$staff123staff123staff123staff123staff123staff123staff123staff123staff123staff123staff123staff123staff123',
 'CC-002');

-- Parents for CC-002
INSERT INTO parent
    (parent_name, parent_email, phone_number, address, pincode, relationship,
     id_proof_number, occupation, alternate_number, password, center_id)
VALUES
('Divyasri G',      'divyasri@gmail.com',    '+91 9900002001',
 '5 Saibaba Colony, Coimbatore','641011', 'Mother', 'DDDDE2345F',
 'Teacher', '+91 8800002001',
 'pbkdf2:sha256:600000$parent123$parent123parent123parent123parent123parent123parent123parent123parent123parent123parent123parent123parent123parent123',
 'CC-002'),

('Suresh Babu K',   'sureshk@gmail.com',     '+91 9900002002',
 '88 Peelamedu, Coimbatore',    '641004', 'Father', 'EEEEF6789G',
 'Engineer', '+91 8800002002',
 'pbkdf2:sha256:600000$parent123$parent123parent123parent123parent123parent123parent123parent123parent123parent123parent123parent123parent123parent123',
 'CC-002');

-- Children for CC-002
INSERT INTO children
    (center_id, child_name, dob, gender, blood_group, allergies,
     medical_notes, emergency_contact, parent_id, admission_date, plan_type)
VALUES
('CC-002', 'Varsha Divyasri',  '2020-07-18', 'Female', 'A-',  'Dust',
 'Mild dust allergy', '+91 9900002001',
 (SELECT parent_id FROM parent WHERE parent_email='divyasri@gmail.com'),
 '2023-09-01', 'Standard Care'),

('CC-002', 'Kiran Suresh',     '2019-12-05', 'Male',   'O+',  'None',
 'Healthy, active', '+91 9900002002',
 (SELECT parent_id FROM parent WHERE parent_email='sureshk@gmail.com'),
 '2023-07-15', 'Premium Care');


-- ─────────────────────────────────────────────────────────────
-- CC-003  Tiny Tots Care Center — Madurai
-- ─────────────────────────────────────────────────────────────

-- Staff for CC-003
INSERT INTO staff
    (staff_name, staff_email, phone_number, address, dob, role, gender,
     qualification, joining_date, aadhar_number, password, center_id)
VALUES
('Jayaraj S',       'jayaraj@childcare.com', '+91 9876503001',
 '14 Anna Nagar, Madurai',     '1987-06-14', 'staff', 'Male',
 'B.Sc Psychology', '2021-04-01', '333344445555',
 'pbkdf2:sha256:600000$staff123$staff123staff123staff123staff123staff123staff123staff123staff123staff123staff123staff123staff123staff123',
 'CC-003'),

('Anitha V',        'anithav@childcare.com', '+91 9876503002',
 '56 Bypass Road, Madurai',    '1992-11-30', 'staff', 'Female',
 'M.Ed Child Education', '2022-03-15', '333344446666',
 'pbkdf2:sha256:600000$staff123$staff123staff123staff123staff123staff123staff123staff123staff123staff123staff123staff123staff123staff123',
 'CC-003');

-- Parents for CC-003
INSERT INTO parent
    (parent_name, parent_email, phone_number, address, pincode, relationship,
     id_proof_number, occupation, alternate_number, password, center_id)
VALUES
('Geetha M',        'geetha@gmail.com',      '+91 9900003001',
 '7 Vilangudi, Madurai',        '625018', 'Mother', 'FFFGG3456H',
 'Nurse',   '+91 8800003001',
 'pbkdf2:sha256:600000$parent123$parent123parent123parent123parent123parent123parent123parent123parent123parent123parent123parent123parent123parent123',
 'CC-003'),

('Selvakumar R',    'selvakumar@gmail.com',  '+91 9900003002',
 '23 Mattuthavani, Madurai',    '625009', 'Father', 'GGGGH7890I',
 'Farmer',  '+91 8800003002',
 'pbkdf2:sha256:600000$parent123$parent123parent123parent123parent123parent123parent123parent123parent123parent123parent123parent123parent123parent123',
 'CC-003');

-- Children for CC-003
INSERT INTO children
    (center_id, child_name, dob, gender, blood_group, allergies,
     medical_notes, emergency_contact, parent_id, admission_date, plan_type)
VALUES
('CC-003', 'Rithika Geetha',   '2021-09-03', 'Female', 'B-',  'Pollen',
 'Seasonal allergy', '+91 9900003001',
 (SELECT parent_id FROM parent WHERE parent_email='geetha@gmail.com'),
 '2024-01-10', 'Standard Care'),

('CC-003', 'Aadhav Selva',     '2020-04-17', 'Male',   'AB+', 'None',
 'Active, no issues', '+91 9900003002',
 (SELECT parent_id FROM parent WHERE parent_email='selvakumar@gmail.com'),
 '2023-11-01', 'Basic Care');


-- ─────────────────────────────────────────────────────────────
-- CC-004  Bright Future Kids Zone — Bengaluru
-- ─────────────────────────────────────────────────────────────

-- Staff for CC-004
INSERT INTO staff
    (staff_name, staff_email, phone_number, address, dob, role, gender,
     qualification, joining_date, aadhar_number, password, center_id)
VALUES
('Lakshmi Priya',   'lakshmip@childcare.com','+91 9876504001',
 '90 Indiranagar, Bengaluru',  '1991-01-25', 'staff', 'Female',
 'B.Ed', '2023-08-01', '444455556666',
 'pbkdf2:sha256:600000$staff123$staff123staff123staff123staff123staff123staff123staff123staff123staff123staff123staff123staff123staff123',
 'CC-004'),

('Ramesh D',        'ramesh@childcare.com',  '+91 9876504002',
 '12 Koramangala, Bengaluru',  '1988-05-09', 'staff', 'Male',
 'M.Sc Child Psychology',      '2021-12-01', '444455557777',
 'pbkdf2:sha256:600000$staff123$staff123staff123staff123staff123staff123staff123staff123staff123staff123staff123staff123staff123staff123',
 'CC-004');

-- Parents for CC-004
INSERT INTO parent
    (parent_name, parent_email, phone_number, address, pincode, relationship,
     id_proof_number, occupation, alternate_number, password, center_id)
VALUES
('Meenakshi B',     'meenakshi@gmail.com',   '+91 9900004001',
 '55 Whitefield, Bengaluru',    '560066', 'Mother', 'HHHHI4567J',
 'Software Engineer', '+91 8800004001',
 'pbkdf2:sha256:600000$parent123$parent123parent123parent123parent123parent123parent123parent123parent123parent123parent123parent123parent123parent123',
 'CC-004'),

('Vijay Kumar A',   'vijay@gmail.com',        '+91 9900004002',
 '30 HSR Layout, Bengaluru',    '560102', 'Father', 'IIIIJ8901K',
 'CA',  '+91 8800004002',
 'pbkdf2:sha256:600000$parent123$parent123parent123parent123parent123parent123parent123parent123parent123parent123parent123parent123parent123parent123',
 'CC-004');

-- Children for CC-004
INSERT INTO children
    (center_id, child_name, dob, gender, blood_group, allergies,
     medical_notes, emergency_contact, parent_id, admission_date, plan_type)
VALUES
('CC-004', 'Tara Meenakshi',   '2021-03-08', 'Female', 'O+',  'None',
 'Healthy', '+91 9900004001',
 (SELECT parent_id FROM parent WHERE parent_email='meenakshi@gmail.com'),
 '2024-04-01', 'Premium Care'),

('CC-004', 'Dev Vijay',        '2019-08-20', 'Male',   'A+',  'Peanuts',
 'Carries epipen', '+91 9900004002',
 (SELECT parent_id FROM parent WHERE parent_email='vijay@gmail.com'),
 '2023-01-10', 'After School Care');


-- ─────────────────────────────────────────────────────────────
-- CC-005  Sunshine Child Care — Hyderabad
-- ─────────────────────────────────────────────────────────────

-- Staff for CC-005
INSERT INTO staff
    (staff_name, staff_email, phone_number, address, dob, role, gender,
     qualification, joining_date, aadhar_number, password, center_id)
VALUES
('Anand Kumar',     'anandkumar@childcare.com','+91 9876505001',
 '17 Jubilee Hills, Hyderabad','1993-07-11', 'staff', 'Male',
 'B.Ed Early Childhood', '2022-05-01', '555566667777',
 'pbkdf2:sha256:600000$staff123$staff123staff123staff123staff123staff123staff123staff123staff123staff123staff123staff123staff123staff123',
 'CC-005'),

('Padmaja R',       'padmaja@childcare.com',  '+91 9876505002',
 '44 Madhapur, Hyderabad',     '1990-12-19', 'staff', 'Female',
 'Diploma in Child Care', '2023-03-10', '555566668888',
 'pbkdf2:sha256:600000$staff123$staff123staff123staff123staff123staff123staff123staff123staff123staff123staff123staff123staff123staff123',
 'CC-005');

-- Parents for CC-005
INSERT INTO parent
    (parent_name, parent_email, phone_number, address, pincode, relationship,
     id_proof_number, occupation, alternate_number, password, center_id)
VALUES
('Srilatha V',      'srilatha@gmail.com',    '+91 9900005001',
 '9 Kondapur, Hyderabad',      '500084', 'Mother', 'JJJJK5678L',
 'Doctor',  '+91 8800005001',
 'pbkdf2:sha256:600000$parent123$parent123parent123parent123parent123parent123parent123parent123parent123parent123parent123parent123parent123parent123',
 'CC-005'),

('Prasad M',        'prasad@gmail.com',       '+91 9900005002',
 '63 KPHB Colony, Hyderabad',  '500072', 'Father', 'KKKKL9012M',
 'Govt. Employee', '+91 8800005002',
 'pbkdf2:sha256:600000$parent123$parent123parent123parent123parent123parent123parent123parent123parent123parent123parent123parent123parent123parent123',
 'CC-005');

-- Children for CC-005
INSERT INTO children
    (center_id, child_name, dob, gender, blood_group, allergies,
     medical_notes, emergency_contact, parent_id, admission_date, plan_type)
VALUES
('CC-005', 'Sai Srilatha',     '2022-01-30', 'Male',   'B+',  'None',
 'Regular checkups', '+91 9900005001',
 (SELECT parent_id FROM parent WHERE parent_email='srilatha@gmail.com'),
 '2024-07-01', 'Basic Care'),

('CC-005', 'Ananya Prasad',    '2020-06-12', 'Female', 'O-',  'Eggs',
 'Egg allergy, avoid egg products', '+91 9900005002',
 (SELECT parent_id FROM parent WHERE parent_email='prasad@gmail.com'),
 '2023-10-05', 'Standard Care');


-- ============================================================
-- VERIFICATION QUERIES
-- ============================================================

-- Count per center
SELECT
    c.center_id,
    c.center_name,
    COUNT(DISTINCT s.staff_id)  AS staff_count,
    COUNT(DISTINCT p.parent_id) AS parent_count,
    COUNT(DISTINCT ch.child_id) AS child_count
FROM centers c
LEFT JOIN staff    s  ON s.center_id  = c.center_id
LEFT JOIN parent   p  ON p.center_id  = c.center_id
LEFT JOIN children ch ON ch.center_id = c.center_id
GROUP BY c.center_id, c.center_name
ORDER BY c.center_id;

-- Feedback summary
SELECT feedback_type, COUNT(*) AS total, ROUND(AVG(rating),2) AS avg_rating
FROM feedback
GROUP BY feedback_type;
