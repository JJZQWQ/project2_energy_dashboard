#!/usr/bin/env bash
set -euo pipefail

JAR_FILE="${JAR_FILE:-/home/hadoop/energy-mr.jar}"
JDBC_URL="${JDBC_URL:-jdbc:mysql://192.168.26.130:3306/energy_project2?useSSL=false&serverTimezone=Asia/Shanghai&characterEncoding=utf8}"
JDBC_USER="${JDBC_USER:-energy}"
JDBC_PASSWORD="${JDBC_PASSWORD:-123456}"

run_job() {
  local job_class="$1"
  local input_path="$2"
  echo "Running ${job_class} -> MySQL"
  hadoop jar "$JAR_FILE" "$job_class" "$input_path" --mysql "$JDBC_URL" "$JDBC_USER" "$JDBC_PASSWORD"
}

run_job VoltageCurrentJob /Car/dsv13r1.csv
run_job TemperatureTrendJob /Car/dsv13r1.csv
run_job SocTemperatureJob /Car/dsv13r1.csv
run_job DailyChargeCountJob /Car/nvv2t_md.csv
run_job ChargeTimeDistributionJob /Car/nvv2t_md.csv
run_job HourlySocJob /Car/dsv13r1.csv
run_job AverageChargeSpeedJob /Car/nvv2t_md.csv
run_job PerformanceReportJob /Car/dsv13r1.csv
run_job CellVoltageJob /Car/dsv13r1.csv
run_job EnergyCapacityJob /Car/dsv13r1.csv
run_job ChargeCurrentStatsJob /Car/dsv13r1.csv
run_job VoltageCurrentChangeRateJob /Car/dsv13r1.csv
run_job SocTemperatureVarianceJob /Car/dsv13r1.csv
run_job SocChargeRateJob /Car/dsv13r1.csv
run_job WeeklyChargeCountJob /Car/nvv2t_md.csv
run_job MonthlyChargeCountJob /Car/nvv2t_md.csv

echo "All MapReduce jobs have written results to MySQL."
