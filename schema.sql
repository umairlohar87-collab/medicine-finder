-- Medicine Availability Finder - Normalized MySQL Database Schema
-- Compatible with MySQL 8.0+ (UTF8MB4, InnoDB)

CREATE DATABASE IF NOT EXISTS `medicine_finder`
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_unicode_ci;

USE `medicine_finder`;

-- ---------------------------------------------------------------------------
-- 1. USER
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS `USER` (
    `user_id` INT AUTO_INCREMENT PRIMARY KEY,
    `full_name` VARCHAR(120) NOT NULL,
    `email` VARCHAR(255) NOT NULL,
    `password_hash` VARCHAR(255) NOT NULL,
    `role` ENUM('customer', 'admin') NOT NULL DEFAULT 'customer',
    `created_at` TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE KEY `uq_user_email` (`email`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ---------------------------------------------------------------------------
-- 2. MEDICINE
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS `MEDICINE` (
    `medicine_id` INT AUTO_INCREMENT PRIMARY KEY,
    `medicine_name` VARCHAR(180) NULL,
    `brand_name` VARCHAR(150) NOT NULL,
    `generic_name` VARCHAR(150) NOT NULL,
    `strength` VARCHAR(80) NOT NULL,
    `dosage_form` VARCHAR(80) NOT NULL,
    `category` VARCHAR(120) NOT NULL,
    `manufacturer` VARCHAR(150) NOT NULL DEFAULT 'Generic Pharma',
    `prescription_required` BOOLEAN NOT NULL DEFAULT FALSE,
    `description` TEXT NULL,
    `is_active` BOOLEAN NOT NULL DEFAULT TRUE,
    INDEX `idx_medicine_name` (`medicine_name`),
    INDEX `idx_medicine_brand` (`brand_name`),
    INDEX `idx_medicine_generic` (`generic_name`),
    INDEX `idx_medicine_active` (`is_active`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ---------------------------------------------------------------------------
-- 3. PHARMACY
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS `PHARMACY` (
    `pharmacy_id` INT AUTO_INCREMENT PRIMARY KEY,
    `pharmacy_name` VARCHAR(150) NOT NULL,
    `address` VARCHAR(255) NOT NULL,
    `area` VARCHAR(100) NOT NULL,
    `phone` VARCHAR(40) NOT NULL,
    `opening_hours` VARCHAR(100) NOT NULL DEFAULT '09:00 AM - 10:00 PM',
    `license_no` VARCHAR(60) NOT NULL DEFAULT '',
    `distance_km` DECIMAL(5, 2) NOT NULL DEFAULT 1.00,
    INDEX `idx_pharmacy_area` (`area`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ---------------------------------------------------------------------------
-- 4. INVENTORY
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS `INVENTORY` (
    `inventory_id` INT AUTO_INCREMENT PRIMARY KEY,
    `medicine_id` INT NOT NULL,
    `pharmacy_id` INT NOT NULL,
    `batch_no` VARCHAR(60) NOT NULL DEFAULT 'BATCH-001',
    `pack_size` VARCHAR(80) NOT NULL DEFAULT '',
    `shelf_location` VARCHAR(100) NOT NULL DEFAULT '',
    `price` DECIMAL(10, 2) NOT NULL,
    `quantity` INT NOT NULL,
    `expiry_date` DATE NOT NULL,
    `last_updated` TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT `fk_inventory_medicine`
        FOREIGN KEY (`medicine_id`) REFERENCES `MEDICINE` (`medicine_id`)
        ON UPDATE CASCADE ON DELETE CASCADE,
    CONSTRAINT `fk_inventory_pharmacy`
        FOREIGN KEY (`pharmacy_id`) REFERENCES `PHARMACY` (`pharmacy_id`)
        ON UPDATE CASCADE ON DELETE CASCADE,
    CONSTRAINT `chk_inventory_price` CHECK (`price` >= 0),
    CONSTRAINT `chk_inventory_quantity` CHECK (`quantity` >= 0),
    UNIQUE KEY `uq_inventory_medicine_pharmacy` (`medicine_id`, `pharmacy_id`),
    INDEX `idx_inventory_expiry` (`expiry_date`),
    INDEX `idx_inventory_quantity` (`quantity`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ---------------------------------------------------------------------------
-- 5. ALTERNATIVE
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS `ALTERNATIVE` (
    `alternative_id` INT AUTO_INCREMENT PRIMARY KEY,
    `medicine_id` INT NOT NULL,
    `alternative_medicine_id` INT NULL,
    `alternative_name` VARCHAR(150) NOT NULL,
    `generic_name` VARCHAR(150) NOT NULL,
    `approval_note` VARCHAR(255) NOT NULL,
    `source_or_verified_by` VARCHAR(150) NOT NULL,
    CONSTRAINT `fk_alternative_medicine`
        FOREIGN KEY (`medicine_id`) REFERENCES `MEDICINE` (`medicine_id`)
        ON UPDATE CASCADE ON DELETE CASCADE,
    CONSTRAINT `fk_alternative_target_medicine`
        FOREIGN KEY (`alternative_medicine_id`) REFERENCES `MEDICINE` (`medicine_id`)
        ON UPDATE CASCADE ON DELETE SET NULL,
    INDEX `idx_alternative_medicine` (`medicine_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
