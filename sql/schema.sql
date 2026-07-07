CREATE DATABASE IF NOT EXISTS energy_project2 DEFAULT CHARACTER SET utf8mb4;
USE energy_project2;

DROP TABLE IF EXISTS t_voltage_current;
CREATE TABLE t_voltage_current (
  id INT AUTO_INCREMENT PRIMARY KEY,
  record_hour VARCHAR(32) NOT NULL,
  avg_pack_voltage DOUBLE NOT NULL,
  avg_charge_current DOUBLE NOT NULL,
  INDEX idx_record_hour (record_hour)
);

DROP TABLE IF EXISTS t_temperature_trend;
CREATE TABLE t_temperature_trend (
  id INT AUTO_INCREMENT PRIMARY KEY,
  record_hour VARCHAR(32) NOT NULL,
  max_temperature DOUBLE NOT NULL,
  min_temperature DOUBLE NOT NULL,
  INDEX idx_record_hour (record_hour)
);

DROP TABLE IF EXISTS t_soc_temperature;
CREATE TABLE t_soc_temperature (
  id INT AUTO_INCREMENT PRIMARY KEY,
  soc_segment VARCHAR(32) NOT NULL,
  avg_max_temperature DOUBLE NOT NULL,
  avg_min_temperature DOUBLE NOT NULL,
  record_count INT NOT NULL
);

DROP TABLE IF EXISTS t_daily_charge_counts;
CREATE TABLE t_daily_charge_counts (
  charge_date VARCHAR(16) PRIMARY KEY,
  charge_count INT NOT NULL
);

DROP TABLE IF EXISTS t_charge_time_distribution;
CREATE TABLE t_charge_time_distribution (
  id INT AUTO_INCREMENT PRIMARY KEY,
  charge_time_range VARCHAR(32) NOT NULL,
  charge_count INT NOT NULL,
  ratio_percent DOUBLE NOT NULL
);

DROP TABLE IF EXISTS t_hourly_soc;
CREATE TABLE t_hourly_soc (
  id INT AUTO_INCREMENT PRIMARY KEY,
  record_hour VARCHAR(8) NOT NULL,
  avg_soc DOUBLE NOT NULL,
  record_count INT NOT NULL,
  INDEX idx_record_hour (record_hour)
);

DROP TABLE IF EXISTS t_average_charge_speed;
CREATE TABLE t_average_charge_speed (
  id INT AUTO_INCREMENT PRIMARY KEY,
  start_hour VARCHAR(8) NOT NULL,
  avg_charge_speed DOUBLE NOT NULL,
  record_count INT NOT NULL,
  INDEX idx_start_hour (start_hour)
);

DROP TABLE IF EXISTS t_performance_report;
CREATE TABLE t_performance_report (
  id INT AUTO_INCREMENT PRIMARY KEY,
  category VARCHAR(64) NOT NULL,
  record_count INT NOT NULL
);

DROP TABLE IF EXISTS t_cell_voltage;
CREATE TABLE t_cell_voltage (
  id INT AUTO_INCREMENT PRIMARY KEY,
  record_hour VARCHAR(32) NOT NULL,
  avg_max_cell_voltage DOUBLE NOT NULL,
  avg_min_cell_voltage DOUBLE NOT NULL,
  record_count INT NOT NULL,
  INDEX idx_record_hour (record_hour)
);

DROP TABLE IF EXISTS t_energy_capacity;
CREATE TABLE t_energy_capacity (
  id INT AUTO_INCREMENT PRIMARY KEY,
  record_hour VARCHAR(32) NOT NULL,
  total_available_energy DOUBLE NOT NULL,
  total_available_capacity DOUBLE NOT NULL,
  record_count INT NOT NULL,
  INDEX idx_record_hour (record_hour)
);

DROP TABLE IF EXISTS t_charge_current_stats;
CREATE TABLE t_charge_current_stats (
  id INT AUTO_INCREMENT PRIMARY KEY,
  record_hour VARCHAR(32) NOT NULL,
  avg_charge_current DOUBLE NOT NULL,
  max_charge_current DOUBLE NOT NULL,
  record_count INT NOT NULL,
  INDEX idx_record_hour (record_hour)
);

DROP TABLE IF EXISTS t_voltage_current_change_rate;
CREATE TABLE t_voltage_current_change_rate (
  id INT AUTO_INCREMENT PRIMARY KEY,
  record_hour VARCHAR(32) NOT NULL,
  pack_voltage_change DOUBLE NOT NULL,
  charge_current_change DOUBLE NOT NULL,
  record_count INT NOT NULL,
  INDEX idx_record_hour (record_hour)
);

DROP TABLE IF EXISTS t_soc_temperature_variance;
CREATE TABLE t_soc_temperature_variance (
  id INT AUTO_INCREMENT PRIMARY KEY,
  soc_segment VARCHAR(32) NOT NULL,
  avg_max_temperature DOUBLE NOT NULL,
  avg_min_temperature DOUBLE NOT NULL,
  max_temperature_variance DOUBLE NOT NULL,
  min_temperature_variance DOUBLE NOT NULL,
  record_count INT NOT NULL
);

DROP TABLE IF EXISTS t_soc_charge_rate;
CREATE TABLE t_soc_charge_rate (
  id INT AUTO_INCREMENT PRIMARY KEY,
  record_hour VARCHAR(8) NOT NULL,
  avg_soc_charge_rate DOUBLE NOT NULL,
  record_count INT NOT NULL,
  INDEX idx_record_hour (record_hour)
);

DROP TABLE IF EXISTS t_weekly_charge_counts;
CREATE TABLE t_weekly_charge_counts (
  charge_week VARCHAR(16) PRIMARY KEY,
  charge_count INT NOT NULL
);

DROP TABLE IF EXISTS t_monthly_charge_counts;
CREATE TABLE t_monthly_charge_counts (
  charge_month VARCHAR(16) PRIMARY KEY,
  charge_count INT NOT NULL
);
