-- =============================================
-- XAMPP MySQL Database Setup for ITE370
-- Run this in phpMyAdmin or MySQL CLI
-- =============================================

-- Create database
CREATE DATABASE IF NOT EXISTS flask_secure_system;
USE flask_secure_system;

-- Admins table (username & password stored encrypted/hashed)
CREATE TABLE IF NOT EXISTS admins (
    id INT AUTO_INCREMENT PRIMARY KEY,
    username VARCHAR(500) NOT NULL,
    password VARCHAR(255) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Users table (name, email encrypted; password hashed)
CREATE TABLE IF NOT EXISTS users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(500) NOT NULL,
    email VARCHAR(500) NOT NULL UNIQUE,
    password VARCHAR(255) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Products table
CREATE TABLE IF NOT EXISTS products (
    id INT AUTO_INCREMENT PRIMARY KEY,
    product_name VARCHAR(255) NOT NULL,
    price DECIMAL(10,2) NOT NULL,
    description TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Insert DEFAULT ADMIN (encrypted username, hashed password)
-- Default: username=admin, password=admin123
INSERT INTO admins (username, password) VALUES (
    'gAAAAABps_xawzBFtJOAWFlXcyH3TUmo5CX9S6zu60EgJb3cHYPz9NX4EzZnb56l7nEeMfkJuAZeOrhkeIpFrSbqhMSiKGJy3A==',
    'scrypt:32768:8:1$qk9BD1nSs9q0Yvbw$614dfcb7c79c17beb24b907960073639ec87d1bf51eef369c9a225cae97c53ac6a17bd19e957c3a1937f95a780deab7dc52c920245ed8eec2889e80327cb2f53'
);

-- Insert DEFAULT USER (encrypted name & email, hashed password)
-- Default: email=user@example.com, password=user123
INSERT INTO users (name, email, password) VALUES (
    'gAAAAABps_xauZXABVYMrWe6i7Utz34P2-dG2sLQY4UHGOO2UZ1ZTGv_UzPkDyk1Uh8OiWuUVzUOFTbl8M61O8TtXvPiwMIz3w==',
    'gAAAAABps_xakssZnaE_SeYjZH7XxNizjSanItSfiRUrAh8ZZLhtF-nkVEkaVfWjuVReMSu08B70a_sok_pSW_VcryrmMdfuc7hfNp-QTOwPt4ELxHfnp6U=',
    'scrypt:32768:8:1$KnHUlsCl7CdSHShP$fef73d0590f906e33c8de9c74802d370d2430978a94c59021f5ba42919bb5a5091b1d1b85148be43e61f36df4a0b7c81e97a57edd67fc545361bbd1aa022d070'
);

-- =============================================
-- DEFAULT CREDENTIALS (change after first login!)
-- Admin: username=admin, password=admin123
-- User:  email=user@example.com, password=user123
-- =============================================
