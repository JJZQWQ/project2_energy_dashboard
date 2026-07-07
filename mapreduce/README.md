# Project 2 MapReduce

This directory contains the Java MapReduce jobs used by the distributed Hadoop
part of Project 2.

## Build on master

Copy this `mapreduce` directory to the Hadoop master VM, then run:

```bash
cd /home/hadoop/mapreduce
chmod +x build-mapreduce.sh
./build-mapreduce.sh
cp energy-mr.jar /home/hadoop/energy-mr.jar
```

The build script uses the Hadoop jars from `$HADOOP_HOME`, so Maven is not
required.

To let MapReduce write directly to MySQL, build the jar with MySQL Connector/J
embedded:

```bash
export MYSQL_CONNECTOR_JAR=/home/hadoop/mysql-connector-j-8.4.0.jar
./build-mapreduce.sh
cp energy-mr.jar /home/hadoop/energy-mr.jar
```

After the MySQL tables from `sql/schema.sql` have been created, run all jobs and
write results directly to MySQL:

```bash
chmod +x run-mapreduce-to-mysql.sh
./run-mapreduce-to-mysql.sh
```

You can override the default database connection:

```bash
JDBC_URL='jdbc:mysql://192.168.26.130:3306/energy_project2?useSSL=false&serverTimezone=Asia/Shanghai&characterEncoding=utf8' \
JDBC_USER=energy \
JDBC_PASSWORD=123456 \
./run-mapreduce-to-mysql.sh
```

Each job also keeps the old HDFS-output mode:

```bash
hadoop jar /home/hadoop/energy-mr.jar DailyChargeCountJob /Car/nvv2t_md.csv /Car/output/daily_charge_counts
```

Direct MySQL mode:

```bash
hadoop jar /home/hadoop/energy-mr.jar DailyChargeCountJob /Car/nvv2t_md.csv \
  --mysql 'jdbc:mysql://192.168.26.130:3306/energy_project2?useSSL=false&serverTimezone=Asia/Shanghai&characterEncoding=utf8' \
  energy 123456
```

## Core BI jobs

```bash
hdfs dfs -rm -r -f /Car/output/voltage_current
hadoop jar /home/hadoop/energy-mr.jar VoltageCurrentJob /Car/dsv13r1.csv /Car/output/voltage_current

hdfs dfs -rm -r -f /Car/output/temperature_trend
hadoop jar /home/hadoop/energy-mr.jar TemperatureTrendJob /Car/dsv13r1.csv /Car/output/temperature_trend

hdfs dfs -rm -r -f /Car/output/soc_temperature
hadoop jar /home/hadoop/energy-mr.jar SocTemperatureJob /Car/dsv13r1.csv /Car/output/soc_temperature
```

## Custom visualization support jobs

```bash
hdfs dfs -rm -r -f /Car/output/daily_charge_counts
hadoop jar /home/hadoop/energy-mr.jar DailyChargeCountJob /Car/nvv2t_md.csv /Car/output/daily_charge_counts

hdfs dfs -rm -r -f /Car/output/charge_time_distribution
hadoop jar /home/hadoop/energy-mr.jar ChargeTimeDistributionJob /Car/nvv2t_md.csv /Car/output/charge_time_distribution

hdfs dfs -rm -r -f /Car/output/hourly_soc
hadoop jar /home/hadoop/energy-mr.jar HourlySocJob /Car/dsv13r1.csv /Car/output/hourly_soc

hdfs dfs -rm -r -f /Car/output/average_charge_speed
hadoop jar /home/hadoop/energy-mr.jar AverageChargeSpeedJob /Car/nvv2t_md.csv /Car/output/average_charge_speed

hdfs dfs -rm -r -f /Car/output/performance_report
hadoop jar /home/hadoop/energy-mr.jar PerformanceReportJob /Car/dsv13r1.csv /Car/output/performance_report
```

## Supplemental jobs matching the development manual

```bash
hdfs dfs -rm -r -f /Car/output/cell_voltage
hadoop jar /home/hadoop/energy-mr.jar CellVoltageJob /Car/dsv13r1.csv /Car/output/cell_voltage

hdfs dfs -rm -r -f /Car/output/energy_capacity
hadoop jar /home/hadoop/energy-mr.jar EnergyCapacityJob /Car/dsv13r1.csv /Car/output/energy_capacity

hdfs dfs -rm -r -f /Car/output/charge_current_stats
hadoop jar /home/hadoop/energy-mr.jar ChargeCurrentStatsJob /Car/dsv13r1.csv /Car/output/charge_current_stats

hdfs dfs -rm -r -f /Car/output/voltage_current_change_rate
hadoop jar /home/hadoop/energy-mr.jar VoltageCurrentChangeRateJob /Car/dsv13r1.csv /Car/output/voltage_current_change_rate

hdfs dfs -rm -r -f /Car/output/soc_temperature_variance
hadoop jar /home/hadoop/energy-mr.jar SocTemperatureVarianceJob /Car/dsv13r1.csv /Car/output/soc_temperature_variance

hdfs dfs -rm -r -f /Car/output/soc_charge_rate
hadoop jar /home/hadoop/energy-mr.jar SocChargeRateJob /Car/dsv13r1.csv /Car/output/soc_charge_rate

hdfs dfs -rm -r -f /Car/output/weekly_charge_counts
hadoop jar /home/hadoop/energy-mr.jar WeeklyChargeCountJob /Car/nvv2t_md.csv /Car/output/weekly_charge_counts

hdfs dfs -rm -r -f /Car/output/monthly_charge_counts
hadoop jar /home/hadoop/energy-mr.jar MonthlyChargeCountJob /Car/nvv2t_md.csv /Car/output/monthly_charge_counts
```
