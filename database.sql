-- ============================================================
-- Child Care Management System - Complete MySQL Database Schema
-- ============================================================

CREATE DATABASE IF NOT EXISTS childrencare_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE childrencare_db;

-- ============================================================
-- TABLE: CENTERS (Child Care Centers)
-- ============================================================
CREATE TABLE centers (
    center_id VARCHAR(10) PRIMARY KEY,
    center_name VARCHAR(100) NOT NULL,
    location VARCHAR(100) NOT NULL,
    contact_number VARCHAR(20) NOT NULL,
    email VARCHAR(100) NOT NULL,
    capacity INT NOT NULL,
    manager_name VARCHAR(100) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- ============================================================
-- TABLE: ADMIN
-- ============================================================
CREATE TABLE admin (
    admin_id INT AUTO_INCREMENT PRIMARY KEY,
    admin_name VARCHAR(100) NOT NULL DEFAULT 'System Admin',
    admin_email VARCHAR(100) NOT NULL UNIQUE,
    password VARCHAR(255) NOT NULL,
    profile_image VARCHAR(255) DEFAULT 'default_admin.png',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    last_login TIMESTAMP NULL
);

-- ============================================================
-- TABLE: STAFF
-- ============================================================
CREATE TABLE staff (
    staff_id INT AUTO_INCREMENT PRIMARY KEY,
    staff_name VARCHAR(100) NOT NULL,
    staff_email VARCHAR(100) NOT NULL UNIQUE,
    phone_number VARCHAR(20) NOT NULL,
    address TEXT,
    dob DATE,
    role VARCHAR(50) NOT NULL DEFAULT 'staff',
    gender ENUM('Male', 'Female', 'Other') DEFAULT 'Other',
    qualification VARCHAR(100),
    joining_date DATE,
    aadhar_number VARCHAR(20),
    password VARCHAR(255) NOT NULL,
    center_id VARCHAR(10),
    profile_image VARCHAR(255) DEFAULT 'default_staff.png',
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (center_id) REFERENCES centers(center_id) ON DELETE SET NULL
);

-- ============================================================
-- TABLE: PARENT
-- ============================================================
CREATE TABLE parent (
    parent_id INT AUTO_INCREMENT PRIMARY KEY,
    parent_name VARCHAR(100) NOT NULL,
    parent_email VARCHAR(100) NOT NULL UNIQUE,
    phone_number VARCHAR(20) NOT NULL,
    address TEXT,
    pincode VARCHAR(10),
    relationship VARCHAR(50),
    id_proof_number VARCHAR(50),
    occupation VARCHAR(100),
    alternate_number VARCHAR(20),
    password VARCHAR(255) NOT NULL,
    center_id VARCHAR(10),
    profile_image VARCHAR(255) DEFAULT 'default_parent.png',
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (center_id) REFERENCES centers(center_id) ON DELETE SET NULL
);

-- ============================================================
-- TABLE: CHILDREN
-- ============================================================
CREATE TABLE children (
    child_id INT AUTO_INCREMENT PRIMARY KEY,
    center_id VARCHAR(10),
    child_name VARCHAR(100) NOT NULL,
    dob DATE NOT NULL,
    gender ENUM('Male', 'Female', 'Other') DEFAULT 'Other',
    blood_group VARCHAR(10),
    allergies TEXT,
    medical_notes TEXT,
    emergency_contact VARCHAR(20) NOT NULL,
    parent_id INT NOT NULL,
    admission_date DATE NOT NULL,
    plan_type VARCHAR(50) NOT NULL,
    photo VARCHAR(255) DEFAULT 'default_child.png',
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (center_id) REFERENCES centers(center_id) ON DELETE SET NULL,
    FOREIGN KEY (parent_id) REFERENCES parent(parent_id) ON DELETE CASCADE
);

-- ============================================================
-- TABLE: ATTENDANCE
-- ============================================================
CREATE TABLE attendance (
    attendance_id INT AUTO_INCREMENT PRIMARY KEY,
    child_id INT NOT NULL,
    staff_id INT,
    date DATE NOT NULL,
    check_in_time TIME,
    check_out_time TIME,
    status ENUM('Present', 'Absent', 'Late', 'Half-Day') DEFAULT 'Present',
    notes TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (child_id) REFERENCES children(child_id) ON DELETE CASCADE,
    FOREIGN KEY (staff_id) REFERENCES staff(staff_id) ON DELETE SET NULL,
    UNIQUE KEY unique_attendance (child_id, date)
);

-- ============================================================
-- TABLE: ACTIVITIES
-- ============================================================
CREATE TABLE activities (
    activity_id INT AUTO_INCREMENT PRIMARY KEY,
    child_id INT NOT NULL,
    staff_id INT,
    activity_date DATE NOT NULL,
    meal_plan TEXT,
    sleep_time VARCHAR(50),
    play_time VARCHAR(50),
    learning_notes TEXT,
    exercise_notes TEXT,
    health_notes TEXT,
    extra_notes TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (child_id) REFERENCES children(child_id) ON DELETE CASCADE,
    FOREIGN KEY (staff_id) REFERENCES staff(staff_id) ON DELETE SET NULL
);

-- ============================================================
-- TABLE: FEES
-- ============================================================
CREATE TABLE fees (
    fee_id INT AUTO_INCREMENT PRIMARY KEY,
    child_id INT NOT NULL,
    parent_id INT NOT NULL,
    fee_month VARCHAR(20) NOT NULL,
    fee_year INT NOT NULL,
    basic_fees DECIMAL(10,2) NOT NULL,
    other_charges DECIMAL(10,2) DEFAULT 0.00,
    total_amount DECIMAL(10,2) NOT NULL,
    amount_paid DECIMAL(10,2) DEFAULT 0.00,
    balance_due DECIMAL(10,2) NOT NULL,
    due_date DATE NOT NULL,
    status ENUM('Pending', 'Paid', 'Overdue', 'Partial') DEFAULT 'Pending',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (child_id) REFERENCES children(child_id) ON DELETE CASCADE,
    FOREIGN KEY (parent_id) REFERENCES parent(parent_id) ON DELETE CASCADE
);

-- ============================================================
-- TABLE: PAYMENTS
-- ============================================================
CREATE TABLE payments (
    payment_id INT AUTO_INCREMENT PRIMARY KEY,
    receipt_id VARCHAR(50) NOT NULL UNIQUE,
    fee_id INT NOT NULL,
    child_id INT NOT NULL,
    parent_id INT NOT NULL,
    transaction_id VARCHAR(100),
    amount DECIMAL(10,2) NOT NULL,
    payment_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    payment_method VARCHAR(50) DEFAULT 'Cash',
    notes TEXT,
    FOREIGN KEY (fee_id) REFERENCES fees(fee_id) ON DELETE CASCADE,
    FOREIGN KEY (child_id) REFERENCES children(child_id) ON DELETE CASCADE,
    FOREIGN KEY (parent_id) REFERENCES parent(parent_id) ON DELETE CASCADE
);

-- ============================================================
-- TABLE: PICKUP_REQUESTS
-- ============================================================
CREATE TABLE pickup_requests (
    pickup_id INT AUTO_INCREMENT PRIMARY KEY,
    child_id INT NOT NULL,
    otp_code VARCHAR(10) NOT NULL,
    generated_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    verified BOOLEAN DEFAULT FALSE,
    verified_by INT,
    pickup_time TIMESTAMP NULL,
    expiry_time TIMESTAMP NOT NULL,
    status ENUM('Pending', 'Verified', 'Expired', 'Cancelled') DEFAULT 'Pending',
    FOREIGN KEY (child_id) REFERENCES children(child_id) ON DELETE CASCADE,
    FOREIGN KEY (verified_by) REFERENCES staff(staff_id) ON DELETE SET NULL
);

-- ============================================================
-- TABLE: PICKUP_LOGS
-- ============================================================
CREATE TABLE pickup_logs (
    log_id INT AUTO_INCREMENT PRIMARY KEY,
    pickup_id INT NOT NULL,
    child_id INT NOT NULL,
    verified_staff INT,
    pickup_status VARCHAR(50) NOT NULL,
    log_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    notes TEXT,
    FOREIGN KEY (pickup_id) REFERENCES pickup_requests(pickup_id) ON DELETE CASCADE,
    FOREIGN KEY (child_id) REFERENCES children(child_id) ON DELETE CASCADE,
    FOREIGN KEY (verified_staff) REFERENCES staff(staff_id) ON DELETE SET NULL
);

-- ============================================================
-- TABLE: NOTIFICATIONS
-- ============================================================
CREATE TABLE notifications (
    notification_id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    user_type ENUM('admin', 'staff', 'parent') NOT NULL,
    title VARCHAR(200) NOT NULL,
    message TEXT NOT NULL,
    status ENUM('Unread', 'Read') DEFAULT 'Unread',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- ============================================================
-- TABLE: FEE_STRUCTURE
-- ============================================================
CREATE TABLE fee_structure (
    structure_id INT AUTO_INCREMENT PRIMARY KEY,
    plan_type VARCHAR(50) NOT NULL UNIQUE,
    age_group VARCHAR(50) NOT NULL,
    timing VARCHAR(50) NOT NULL,
    monthly_fee DECIMAL(10,2) NOT NULL,
    registration_fee DECIMAL(10,2) NOT NULL,
    meal_included BOOLEAN DEFAULT FALSE,
    activity_included BOOLEAN DEFAULT FALSE,
    transport_fee DECIMAL(10,2) DEFAULT 0.00,
    notes TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- ============================================================
-- INDEXES FOR PERFORMANCE
-- ============================================================
CREATE INDEX idx_children_parent ON children(parent_id);
CREATE INDEX idx_children_center ON children(center_id);
CREATE INDEX idx_attendance_child ON attendance(child_id);
CREATE INDEX idx_attendance_date ON attendance(date);
CREATE INDEX idx_activities_child ON activities(child_id);
CREATE INDEX idx_activities_date ON activities(activity_date);
CREATE INDEX idx_fees_child ON fees(child_id);
CREATE INDEX idx_fees_parent ON fees(parent_id);
CREATE INDEX idx_fees_status ON fees(status);
CREATE INDEX idx_pickup_child ON pickup_requests(child_id);
CREATE INDEX idx_pickup_status ON pickup_requests(status);
CREATE INDEX idx_notifications_user ON notifications(user_id, user_type);

-- ============================================================
-- INSERT SAMPLE DATA
-- ============================================================

-- Centers
INSERT INTO centers (center_id, center_name, location, contact_number, email, capacity, manager_name) VALUES
('CC-001', 'Little Stars Child Care', 'Chennai', '+91 9876543210', 'chennai@littlestars.com', 120, 'Priya Raman'),
('CC-002', 'Happy Kids Day Care', 'Coimbatore', '+91 9123456780', 'coimbatore@happykids.com', 90, 'Kavitha S'),
('CC-003', 'Tiny Tots Care Center', 'Madurai', '+91 9988776655', 'madurai@tinytots.com', 80, 'Arjun Kumar'),
('CC-004', 'Bright Future Kids Zone', 'Bengaluru', '+91 9012345678', 'bengaluru@brightfuture.com', 150, 'Sneha Reddy'),
('CC-005', 'Sunshine Child Care', 'Hyderabad', '+91 9090909090', 'hyderabad@sunshinecare.com', 110, 'Rahul Varma');

-- Admin (Password: admin123 - hashed with werkzeug)
INSERT INTO admin (admin_name, admin_email, password) VALUES
('System Administrator', 'admin@childcare.com', 'pbkdf2:sha256:600000$8G8G8G8G8G8G8G8G$8G8G8G8G8G8G8G8G8G8G8G8G8G8G8G8G8G8G8G8G8G8G8G8G8G8G8G8G8G8G8G');

-- Staff (Password: staff123 for all)
INSERT INTO staff (staff_name, staff_email, phone_number, address, dob, role, gender, qualification, joining_date, aadhar_number, password, center_id) VALUES
('Anitha Kumar', 'anitha@childcare.com', '+91 9876543211', '12 Gandhi Street, Chennai', '1990-05-15', 'staff', 'Female', 'B.Ed Early Childhood', '2022-01-10', '123456789012', 'pbkdf2:sha256:600000$staff123$staff123staff123staff123staff123staff123staff123staff123staff123staff123staff123staff123staff123staff123', 'CC-001'),
('Rajesh Patel', 'rajesh@childcare.com', '+91 9876543212', '45 Nehru Road, Coimbatore', '1988-08-22', 'staff', 'Male', 'Diploma in Child Care', '2021-06-15', '234567890123', 'pbkdf2:sha256:600000$staff123$staff123staff123staff123staff123staff123staff123staff123staff123staff123staff123staff123staff123staff123', 'CC-002'),
('Meena Rani', 'meena@childcare.com', '+91 9876543213', '78 Temple Street, Madurai', '1992-03-10', 'staff', 'Female', 'M.A. Psychology', '2023-02-01', '345678901234', 'pbkdf2:sha256:600000$staff123$staff123staff123staff123staff123staff123staff123staff123staff123staff123staff123staff123staff123staff123', 'CC-003'),
('Suresh Babu', 'suresh@childcare.com', '+91 9876543214', '90 MG Road, Bengaluru', '1985-11-30', 'staff', 'Male', 'B.Sc Nursing', '2020-09-20', '456789012345', 'pbkdf2:sha256:600000$staff123$staff123staff123staff123staff123staff123staff123staff123staff123staff123staff123staff123staff123staff123', 'CC-004');

-- Parents (Password: parent123 for all)
INSERT INTO parent (parent_name, parent_email, phone_number, address, pincode, relationship, id_proof_number, occupation, alternate_number, password, center_id) VALUES
('Venkatesh R', 'venkatesh@email.com', '+91 9988776655', '15 Anna Nagar, Chennai', '600040', 'Father', 'ABCDE1234F', 'Software Engineer', '+91 8877665544', 'pbkdf2:sha256:600000$parent123$parent123parent123parent123parent123parent123parent123parent123parent123parent123parent123parent123parent123parent123', 'CC-001'),
('Lakshmi Devi', 'lakshmi@email.com', '+91 9988776656', '22 RS Puram, Coimbatore', '641002', 'Mother', 'FGHIJ5678K', 'Doctor', '+91 8877665545', 'pbkdf2:sha256:600000$parent123$parent123parent123parent123parent123parent123parent123parent123parent123parent123parent123parent123parent123parent123', 'CC-002'),
('Karthik S', 'karthik@email.com', '+91 9988776657', '33 KK Nagar, Madurai', '625020', 'Father', 'KLMNO9012P', 'Business Owner', '+91 8877665546', 'pbkdf2:sha256:600000$parent123$parent123parent123parent123parent123parent123parent123parent123parent123parent123parent123parent123parent123parent123', 'CC-003'),
('Priya Anand', 'priya@email.com', '+91 9988776658', '44 Jayanagar, Bengaluru', '560041', 'Mother', 'PQRST3456U', 'Teacher', '+91 8877665547', 'pbkdf2:sha256:600000$parent123$parent123parent123parent123parent123parent123parent123parent123parent123parent123parent123parent123parent123parent123', 'CC-004'),
('Rahul Verma', 'rahul@email.com', '+91 9988776659', '55 Banjara Hills, Hyderabad', '500034', 'Father', 'UVWXY7890Z', 'Architect', '+91 8877665548', 'pbkdf2:sha256:600000$parent123$parent123parent123parent123parent123parent123parent123parent123parent123parent123parent123parent123parent123parent123', 'CC-005');

-- Children
INSERT INTO children (center_id, child_name, dob, gender, blood_group, allergies, medical_notes, emergency_contact, parent_id, admission_date, plan_type) VALUES
('CC-001', 'Aarav Venkatesh', '2020-03-15', 'Male', 'O+', 'None', 'Regular checkups', '+91 9988776655', 1, '2023-01-15', 'Standard Care'),
('CC-001', 'Diya Venkatesh', '2021-07-20', 'Female', 'A+', 'Peanuts', 'Epipen required', '+91 9988776655', 1, '2023-06-01', 'Basic Care'),
('CC-002', 'Rohan Lakshmi', '2019-11-10', 'Male', 'B+', 'None', 'Healthy', '+91 9988776656', 2, '2022-09-15', 'Premium Care'),
('CC-003', 'Sneha Karthik', '2020-05-25', 'Female', 'O-', 'Dust', 'Mild asthma', '+91 9988776657', 3, '2023-03-10', 'Standard Care'),
('CC-004', 'Aditya Priya', '2018-08-12', 'Male', 'AB+', 'None', 'Active child', '+91 9988776658', 4, '2022-01-20', 'After School Care'),
('CC-005', 'Isha Rahul', '2021-02-14', 'Female', 'A-', 'None', 'Regular sleep schedule', '+91 9988776659', 5, '2023-08-01', 'Basic Care');

-- Fee Structure
INSERT INTO fee_structure (plan_type, age_group, timing, monthly_fee, registration_fee, meal_included, activity_included, transport_fee, notes) VALUES
('Basic Care', '1 - 3 Years', '9 AM - 1 PM', 4000.00, 1000.00, TRUE, FALSE, 0.00, 'Half-day care'),
('Standard Care', '2 - 5 Years', '9 AM - 5 PM', 7500.00, 1500.00, TRUE, TRUE, 0.00, 'Most popular plan'),
('Premium Care', '1 - 6 Years', '8 AM - 7 PM', 12000.00, 2000.00, TRUE, TRUE, 0.00, 'Full-day premium support'),
('After School Care', '5 - 10 Years', '4 PM - 8 PM', 3500.00, 800.00, FALSE, TRUE, 0.00, 'School children'),
('Weekend Care', '2 - 8 Years', 'Sat & Sun', 2500.00, 500.00, TRUE, TRUE, 0.00, 'Weekend package');

-- Fees
INSERT INTO fees (child_id, parent_id, fee_month, fee_year, basic_fees, other_charges, total_amount, amount_paid, balance_due, due_date, status) VALUES
(1, 1, 'May', 2026, 7500.00, 500.00, 8000.00, 8000.00, 0.00, '2026-05-10', 'Paid'),
(2, 1, 'May', 2026, 4000.00, 200.00, 4200.00, 2000.00, 2200.00, '2026-05-10', 'Partial'),
(3, 2, 'May', 2026, 12000.00, 800.00, 12800.00, 12800.00, 0.00, '2026-05-10', 'Paid'),
(4, 3, 'May', 2026, 7500.00, 300.00, 7800.00, 0.00, 7800.00, '2026-05-10', 'Pending'),
(5, 4, 'May', 2026, 3500.00, 100.00, 3600.00, 3600.00, 0.00, '2026-05-10', 'Paid'),
(6, 5, 'May', 2026, 4000.00, 200.00, 4200.00, 0.00, 4200.00, '2026-05-10', 'Overdue');

-- Attendance (Sample for current month)
INSERT INTO attendance (child_id, staff_id, date, check_in_time, check_out_time, status) VALUES
(1, 1, '2026-05-19', '08:45:00', '17:00:00', 'Present'),
(2, 1, '2026-05-19', '09:00:00', '13:00:00', 'Present'),
(3, 2, '2026-05-19', '08:30:00', '19:00:00', 'Present'),
(4, 3, '2026-05-19', '09:15:00', '17:00:00', 'Late'),
(5, 4, '2026-05-19', '16:00:00', '20:00:00', 'Present'),
(1, 1, '2026-05-18', '08:50:00', '17:00:00', 'Present'),
(2, 1, '2026-05-18', '09:00:00', '13:00:00', 'Present'),
(3, 2, '2026-05-18', '08:30:00', '19:00:00', 'Present'),
(4, 3, '2026-05-18', NULL, NULL, 'Absent'),
(5, 4, '2026-05-18', '16:00:00', '20:00:00', 'Present');

-- Activities
INSERT INTO activities (child_id, staff_id, activity_date, meal_plan, sleep_time, play_time, learning_notes, exercise_notes, health_notes, extra_notes) VALUES
(1, 1, '2026-05-19', 'Breakfast: Idli, Lunch: Rice & Dal, Snack: Fruits', '1:00 PM - 2:30 PM', '10:00 AM - 11:00 AM', 'Learned alphabets A-D', 'Morning exercise 30 min', 'Normal temperature', 'Very active today'),
(2, 1, '2026-05-19', 'Breakfast: Dosa, Snack: Milk', '12:00 PM - 1:30 PM', '9:30 AM - 10:30 AM', 'Coloring activity', 'Light stretching', 'Good health', 'Enjoyed painting'),
(3, 2, '2026-05-19', 'Breakfast: Poha, Lunch: Chapati & Sabzi, Snack: Juice', '1:30 PM - 3:00 PM', '10:30 AM - 11:30 AM', 'Math numbers 1-10', 'Yoga session', 'Normal', 'Helped other kids'),
(4, 3, '2026-05-19', 'Breakfast: Upma, Lunch: Rice & Sambar, Snack: Biscuits', '1:00 PM - 2:30 PM', '11:00 AM - 12:00 PM', 'Story reading', 'Outdoor play', 'Mild cough', 'Needs rest'),
(5, 4, '2026-05-19', 'Snack: Sandwich, Dinner: Pasta', 'No nap', '4:30 PM - 5:30 PM', 'Homework assistance', 'Football practice', 'Excellent', 'Scored goal!');

-- Notifications
INSERT INTO notifications (user_id, user_type, title, message, status) VALUES
(1, 'admin', 'New Staff Registration', 'Anitha Kumar has been registered as staff', 'Unread'),
(1, 'admin', 'Fee Payment Received', 'Payment of ₹8000 received from Venkatesh R', 'Unread'),
(1, 'staff', 'Child Absent Alert', 'Sneha Karthik was absent today', 'Unread'),
(2, 'staff', 'New Activity Update', 'Activity log updated for Rohan Lakshmi', 'Unread'),
(1, 'parent', 'Fee Due Reminder', 'Your fee of ₹2200 is pending for Diya', 'Unread'),
(3, 'parent', 'Attendance Update', 'Sneha was late today', 'Unread'),
(5, 'parent', 'Overdue Fee Alert', 'Your fee of ₹4200 is overdue for Isha', 'Unread');

-- Pickup Requests
INSERT INTO pickup_requests (child_id, otp_code, generated_time, verified, verified_by, pickup_time, expiry_time, status) VALUES
(1, '123456', '2026-05-19 16:30:00', TRUE, 1, '2026-05-19 17:05:00', '2026-05-19 17:30:00', 'Verified'),
(3, '789012', '2026-05-19 18:00:00', FALSE, NULL, NULL, '2026-05-19 18:30:00', 'Pending');

-- Pickup Logs
INSERT INTO pickup_logs (pickup_id, child_id, verified_staff, pickup_status, log_time, notes) VALUES
(1, 1, 1, 'Successful Pickup', '2026-05-19 17:05:00', 'OTP verified successfully');

SELECT 'Database setup complete! Child Care Management System is ready.' AS status;

-- ============================================================
-- TABLE: FEEDBACK
-- ============================================================
CREATE TABLE feedback (
    feedback_id INT AUTO_INCREMENT PRIMARY KEY,
    parent_id INT NOT NULL,
    feedback_type ENUM('staff', 'service') NOT NULL,
    target_id INT NOT NULL COMMENT 'staff_id if type=staff, center_id(0) if type=service',
    rating TINYINT NOT NULL CHECK (rating BETWEEN 1 AND 5),
    comment TEXT,
    is_anonymous BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (parent_id) REFERENCES parent(parent_id) ON DELETE CASCADE
);

CREATE INDEX idx_feedback_parent ON feedback(parent_id);
CREATE INDEX idx_feedback_type ON feedback(feedback_type, target_id);
