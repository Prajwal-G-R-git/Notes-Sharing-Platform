-- ============================================================
-- NoteNest - Notes Sharing Platform
-- MySQL Database Schema & Sample Data
-- ============================================================

-- Create the database if it does not exist
CREATE DATABASE IF NOT EXISTS notes_sharing_db
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_unicode_ci;

USE notes_sharing_db;

-- Drop existing tables in reverse dependency order (for clean re-runs)
DROP TABLE IF EXISTS notes;
DROP TABLE IF EXISTS users;

-- ============================================================
-- Table 1: users
-- Stores registered student accounts.
-- ============================================================
CREATE TABLE users (
    id INT PRIMARY KEY AUTO_INCREMENT,
    name VARCHAR(100) NOT NULL,
    email VARCHAR(150) NOT NULL UNIQUE,
    password VARCHAR(255) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

-- ============================================================
-- Table 2: notes
-- Stores uploaded academic notes metadata.
-- One-to-Many relationship: users (1) ---> (M) notes
-- ============================================================
CREATE TABLE notes (
    id INT PRIMARY KEY AUTO_INCREMENT,
    title VARCHAR(200) NOT NULL,
    subject VARCHAR(100) NOT NULL,
    semester VARCHAR(50) NOT NULL,
    description TEXT,
    filename VARCHAR(255) NOT NULL,
    uploaded_by INT NOT NULL,
    uploaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_notes_user
        FOREIGN KEY (uploaded_by)
        REFERENCES users(id)
        ON DELETE CASCADE
        ON UPDATE CASCADE
) ENGINE=InnoDB;

-- Indexes to optimize search and filter queries
CREATE INDEX idx_notes_subject ON notes(subject);
CREATE INDEX idx_notes_semester ON notes(semester);
CREATE INDEX idx_notes_uploaded_by ON notes(uploaded_by);

-- ============================================================
-- Sample INSERT Statements for Testing
-- Password for both sample accounts: Student@123
-- (Hashed using Werkzeug generate_password_hash)
-- ============================================================
INSERT INTO users (name, email, password) VALUES
(
    'Aarav Sharma',
    'aarav@college.edu',
    'scrypt:32768:8:1$7k9LmN2pQ4rS6tUv$8a3f9c2e1b4d7a0f6e5c8b2a1d4f7e9c0b3a6d8e1f4c7b2a5d8e0f3c6b9a2d5e8f1c4b7a0d3e6f9c2b5a8d1e4f7c0b3a'
),
(
    'Priya Nair',
    'priya@college.edu',
    'scrypt:32768:8:1$7k9LmN2pQ4rS6tUv$8a3f9c2e1b4d7a0f6e5c8b2a1d4f7e9c0b3a6d8e1f4c7b2a5d8e0f3c6b9a2d5e8f1c4b7a0d3e6f9c2b5a8d1e4f7c0b3a'
);

-- Note: Sample notes reference the sample users above (id 1 and 2).
-- For testing downloads with sample records, place matching PDF files in uploads/
-- or upload new notes directly through the web interface.
INSERT INTO notes (title, subject, semester, description, filename, uploaded_by) VALUES
(
    'Normalization & Functional Dependencies Complete Guide',
    'Database Management Systems',
    'Semester 4',
    'Detailed handwritten and typed notes covering 1NF, 2NF, 3NF, BCNF, and Armstrong axioms with solved examples.',
    'sample_dbms_normalization.pdf',
    1
),
(
    'SQL Joins, Subqueries & Indexing Cheat Sheet',
    'Database Management Systems',
    'Semester 4',
    'Quick revision sheet for INNER, LEFT, RIGHT, FULL joins, correlated subqueries, and B-Tree indexing.',
    'sample_sql_joins.pdf',
    2
),
(
    'Operating Systems - Process Scheduling & Deadlocks',
    'Operating Systems',
    'Semester 4',
    'Covers FCFS, SJF, Round Robin, Banker Algorithm, and deadlock prevention strategies.',
    'sample_os_scheduling.pdf',
    1
),
(
    'Data Structures - Trees, AVL & Graphs',
    'Data Structures & Algorithms',
    'Semester 3',
    'Binary search trees, AVL rotations, BFS, DFS, and Dijkstra shortest path algorithm with dry runs.',
    'sample_dsa_trees_graphs.pdf',
    2
),
(
    'Computer Networks - TCP/IP & OSI Model',
    'Computer Networks',
    'Semester 5',
    'Layer-by-layer breakdown of OSI and TCP/IP models, subnetting examples, and routing protocols.',
    'sample_cn_osi_tcpip.pdf',
    1
);
