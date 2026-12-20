
CREATE DATABASE IF NOT EXISTS smart_kisan
CHARACTER SET utf8mb4
COLLATE utf8mb4_unicode_ci;

USE smart_kisan;

-- 1. FARMERS AND ADMINISTRATORS
CREATE TABLE users (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(120) NOT NULL,
    email VARCHAR(150) UNIQUE,
    phone VARCHAR(25) UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    role ENUM('admin', 'farmer') NOT NULL DEFAULT 'farmer',
    language VARCHAR(20) NOT NULL DEFAULT 'ur',
    province VARCHAR(80),
    district VARCHAR(100),
    tehsil VARCHAR(100),
    village VARCHAR(120),
    latitude DECIMAL(10,7),
    longitude DECIMAL(10,7),
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        ON UPDATE CURRENT_TIMESTAMP
);

-- 2. CROP INFORMATION
CREATE TABLE crops (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    crop_name_en VARCHAR(120) NOT NULL,
    crop_name_ur VARCHAR(120),
    crop_name_local VARCHAR(120),
    scientific_name VARCHAR(150),
    season VARCHAR(80),
    description_en TEXT,
    description_ur TEXT,
    sowing_period VARCHAR(120),
    harvesting_period VARCHAR(120),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 3. CROPS GROWN BY FARMERS
CREATE TABLE farmer_crops (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    farmer_id BIGINT NOT NULL,
    crop_id BIGINT NOT NULL,
    land_area DECIMAL(10,2) NOT NULL,
    land_unit ENUM('acre','kanal','marla','hectare') DEFAULT 'acre',
    growth_stage VARCHAR(100),
    sowing_date DATE,
    expected_harvest_date DATE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (farmer_id) REFERENCES users(id)
        ON DELETE CASCADE,
    FOREIGN KEY (crop_id) REFERENCES crops(id)
);

-- 4. WEATHER RECORDS
CREATE TABLE weather_records (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    farmer_id BIGINT,
    location_name VARCHAR(150),
    temperature DECIMAL(6,2),
    humidity DECIMAL(6,2),
    rainfall DECIMAL(8,2),
    wind_speed DECIMAL(8,2),
    weather_description VARCHAR(255),
    recorded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (farmer_id) REFERENCES users(id)
        ON DELETE SET NULL
);

-- 5. KISAN ALERTS
CREATE TABLE alerts (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    title_en VARCHAR(200) NOT NULL,
    title_ur VARCHAR(200),
    message_en TEXT NOT NULL,
    message_ur TEXT,
    alert_type ENUM(
        'weather','crop','pest','disease',
        'irrigation','market','general'
    ) DEFAULT 'general',
    severity ENUM('low','medium','high','critical')
        DEFAULT 'medium',
    province VARCHAR(80),
    district VARCHAR(100),
    created_by BIGINT,
    expires_at DATETIME,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (created_by) REFERENCES users(id)
        ON DELETE SET NULL
);

-- 6. ALERTS READ BY FARMERS
CREATE TABLE alert_reads (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    alert_id BIGINT NOT NULL,
    farmer_id BIGINT NOT NULL,
    read_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE KEY unique_alert_farmer (alert_id, farmer_id),
    FOREIGN KEY (alert_id) REFERENCES alerts(id)
        ON DELETE CASCADE,
    FOREIGN KEY (farmer_id) REFERENCES users(id)
        ON DELETE CASCADE
);

-- 7. FERTILIZER INFORMATION
CREATE TABLE fertilizers (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    name_en VARCHAR(150) NOT NULL,
    name_ur VARCHAR(150),
    fertilizer_type VARCHAR(100),
    nitrogen_percentage DECIMAL(6,2),
    phosphorus_percentage DECIMAL(6,2),
    potassium_percentage DECIMAL(6,2),
    description_en TEXT,
    description_ur TEXT,
    suitable_crops TEXT,
    application_guide_en TEXT,
    application_guide_ur TEXT,
    precautions_en TEXT,
    precautions_ur TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 8. IRRIGATION CALCULATIONS
CREATE TABLE irrigation_records (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    farmer_id BIGINT NOT NULL,
    crop_id BIGINT,
    land_area DECIMAL(10,2) NOT NULL,
    land_unit ENUM('acre','kanal','marla','hectare') NOT NULL,
    crop_stage VARCHAR(100),
    soil_type VARCHAR(100),
    irrigation_method VARCHAR(100),
    estimated_water_liters DECIMAL(15,2),
    calculation_notes TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (farmer_id) REFERENCES users(id)
        ON DELETE CASCADE,
    FOREIGN KEY (crop_id) REFERENCES crops(id)
        ON DELETE SET NULL
);

-- 9. AI CHAT SESSIONS
CREATE TABLE chat_sessions (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    farmer_id BIGINT NOT NULL,
    title VARCHAR(200),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (farmer_id) REFERENCES users(id)
        ON DELETE CASCADE
);

-- 10. AI CHAT MESSAGES
CREATE TABLE chat_messages (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    session_id BIGINT NOT NULL,
    sender ENUM('farmer','assistant') NOT NULL,
    input_type ENUM('text','voice','image','phone') DEFAULT 'text',
    message_text LONGTEXT,
    image_path VARCHAR(500),
    audio_path VARCHAR(500),
    detected_language VARCHAR(30),
    response_language VARCHAR(30),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (session_id) REFERENCES chat_sessions(id)
        ON DELETE CASCADE
);

-- Useful indexes
CREATE INDEX idx_users_location ON users(province, district);
CREATE INDEX idx_crops_name ON crops(crop_name_en);
CREATE INDEX idx_farmer_crops_farmer ON farmer_crops(farmer_id);
CREATE INDEX idx_alert_location ON alerts(province, district);
CREATE INDEX idx_weather_farmer_date
    ON weather_records(farmer_id, recorded_at);
CREATE INDEX idx_chat_session_date
    ON chat_messages(session_id, created_at);

-- Sample crop data
INSERT INTO crops (
    crop_name_en, crop_name_ur, scientific_name,
    season, description_en, description_ur,
    sowing_period, harvesting_period
) VALUES
(
    'Wheat', 'گندم', 'Triticum aestivum',
    'Rabi',
    'A major food crop grown during the winter season.',
    'گندم پاکستان کی اہم ربیع فصل ہے۔',
    'October to December',
    'March to May'
),
(
    'Rice', 'چاول', 'Oryza sativa',
    'Kharif',
    'A major cereal crop requiring careful water management.',
    'چاول پاکستان کی اہم خریف فصل ہے۔',
    'May to July',
    'September to November'
),
(
    'Cotton', 'کپاس', 'Gossypium hirsutum',
    'Kharif',
    'An important fiber and cash crop.',
    'کپاس ایک اہم نقد آور فصل ہے۔',
    'April to May',
    'October to December'
),
(
    'Maize', 'مکئی', 'Zea mays',
    'Kharif',
    'A cereal crop used for food and animal feed.',
    'مکئی خوراک اور جانوروں کی خوراک کے لیے استعمال ہوتی ہے۔',
    'February to March / July to August',
    'May to June / October to November'
);

-- Sample fertilizer data
INSERT INTO fertilizers (
    name_en, name_ur, fertilizer_type,
    nitrogen_percentage, phosphorus_percentage,
    potassium_percentage, description_en, description_ur
) VALUES
(
    'Urea', 'یوریا', 'Nitrogen fertilizer',
    46, 0, 0,
    'A nitrogen fertilizer used to support vegetative growth.',
    'یوریا نائٹروجن فراہم کرتی ہے اور پودوں کی بڑھوتری میں مدد دیتی ہے۔'
),
(
    'DAP', 'ڈی اے پی', 'Phosphorus fertilizer',
    18, 46, 0,
    'A fertilizer supplying nitrogen and phosphorus.',
    'ڈی اے پی نائٹروجن اور فاسفورس فراہم کرتی ہے۔'
),
(
    'Potash', 'پوٹاش', 'Potassium fertilizer',
    0, 0, 60,
    'A potassium fertilizer that supports plant functions.',
    'پوٹاش پودوں کی مختلف اہم سرگرمیوں میں مدد دیتی ہے۔'
);