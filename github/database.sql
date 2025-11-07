-- 1. 创建数据库（命名为grade_system，可自定义）
CREATE DATABASE IF NOT EXISTS grade_system;
-- 2. 使用该数据库
USE grade_system;
-- 3. 创建成绩表（存储学生成绩，字段可根据需求调整）
CREATE TABLE IF NOT EXISTS student_grades (
    id INT AUTO_INCREMENT PRIMARY KEY,  -- 自增ID（唯一标识）
    teacher_id VARCHAR(50) NOT NULL,    -- 教师ID（关联上传成绩的教师）
    student_id VARCHAR(50) NOT NULL,    -- 学生学号（唯一）
    student_name VARCHAR(100) NOT NULL, -- 学生姓名
    subject VARCHAR(50) NOT NULL,       -- 科目（如“数学”“英语”）
    score FLOAT NOT NULL,               -- 成绩（支持小数）
    upload_time DATETIME DEFAULT CURRENT_TIMESTAMP  -- 上传时间（自动填充）
);
-- 4. 查看表结构，确认创建成功
DESCRIBE student_grades;