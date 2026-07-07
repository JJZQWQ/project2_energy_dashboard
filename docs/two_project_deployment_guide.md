# 项目二两个页面部署操作总指南

本文档是项目二最终部署和演示的总入口。项目最终分成两个页面、两条链路：

```text
1. BI 商业智能数据可视化
   Hadoop/HDFS/MapReduce -> MySQL -> Datart

2. 自定义可视化功能
   Hadoop/MySQL 统计结果 + Python 机器学习模型 -> Flask + seaborn/matplotlib
```

## 一、最终访问地址

| 页面 | 运行位置 | 访问地址 | 作用 |
| --- | --- | --- | --- |
| BI 商业智能数据可视化 | Ubuntu master 虚拟机 | `http://192.168.26.130:8080` | Datart 数据源、View、Chart、Dashboard |
| 自定义可视化功能 | Windows 本机 | `http://127.0.0.1:5056/custom` | Python 图表、分析结果、四个预测功能 |
| HDFS 管理页面 | Ubuntu master 虚拟机 | `http://192.168.26.130:9870` | 检查 HDFS 文件和 DataNode |
| YARN 管理页面 | Ubuntu master 虚拟机 | `http://192.168.26.130:8088` | 检查 MapReduce 任务 |

说明：`192.168.26.130` 是当前 master 虚拟机 IP。如果虚拟机 IP 变化，以 `hostname -I` 查到的实际 IP 为准。

## 二、数据文件分工

| 文件 | 当前用途 |
| --- | --- |
| `dsv13r1.csv` | 主要用于 Java MapReduce 批处理，生成电压、电流、温度、SOC 等统计结果 |
| `dsv13r2.csv` | 有表头，适合 pandas 读取；当前用于剩余电量 SOC 预测模型训练 |
| `nvv2t.csv` | 充电行为原始数据，作为后续分析备用数据 |
| `nvv2t_md.csv` | 更适合机器学习建模；当前用于预测充电时间、费用、平台，也用于部分充电行为统计 |

当前严格链路是：

```text
CSV 原始数据
-> HDFS /Car
-> MapReduce 统计
-> MySQL energy_project2
-> Datart BI 看板
-> Flask 自定义页面读取 MySQL 结果表
-> seaborn/matplotlib 生成图表
-> 随机森林/LightGBM 模型提供预测接口
```

说明：`/Car/output/*` 现在只作为备用 HDFS 输出方案保留，主流程由 MapReduce 直接写入 MySQL 结果表。

## 三、启动 Hadoop 集群

在 master 虚拟机中执行：

```bash
su - hadoop
start-dfs.sh
start-yarn.sh
```

检查进程：

```bash
jps
ssh slave1 jps
ssh slave2 jps
```

正常情况下：

```text
master：NameNode、SecondaryNameNode、ResourceManager、NodeManager、DataNode
slave1：DataNode、NodeManager
slave2：DataNode、NodeManager
```

浏览器检查：

```text
HDFS：http://192.168.26.130:9870
YARN：http://192.168.26.130:8088
```

## 四、上传数据到 HDFS

把 CSV 文件放到 master 的 `/home/hadoop/CarData` 后执行：

```bash
hdfs dfs -mkdir -p /Car
hdfs dfs -put -f /home/hadoop/CarData/dsv13r1.csv /Car/dsv13r1.csv
hdfs dfs -put -f /home/hadoop/CarData/dsv13r2.csv /Car/dsv13r2.csv
hdfs dfs -put -f /home/hadoop/CarData/nvv2t.csv /Car/nvv2t.csv
hdfs dfs -put -f /home/hadoop/CarData/nvv2t_md.csv /Car/nvv2t_md.csv
hdfs dfs -ls /Car
```

## 五、运行 MapReduce 并直接写入 MySQL

现在推荐让 MapReduce 任务直接把统计结果写入 `energy_project2`，不再走 `getmerge` 和 `LOAD DATA` 手动导入。

MySQL 数据库：

```text
database：energy_project2
user：energy
password：123456
host：192.168.26.130
port：3306
```

先确认结果表已经创建：

```bash
sudo mysql
```

```sql
USE energy_project2;
SHOW TABLES;
EXIT;
```

如果还没有建表，先执行项目里的 `sql/schema.sql`。如果 MySQL 和 Hadoop 运行在不同节点，还要允许 YARN 任务所在机器连接 MySQL：

```sql
CREATE USER IF NOT EXISTS 'energy'@'%' IDENTIFIED BY '123456';
GRANT ALL PRIVILEGES ON energy_project2.* TO 'energy'@'%';
FLUSH PRIVILEGES;
```

重新编译 MapReduce jar 时，需要把 MySQL Connector/J 一起打进 jar。把连接器 jar 放到 master，例如 `/home/hadoop/mysql-connector-j-8.4.0.jar`，然后执行：

```bash
cd /home/hadoop/mapreduce
chmod +x build-mapreduce.sh
export MYSQL_CONNECTOR_JAR=/home/hadoop/mysql-connector-j-8.4.0.jar
./build-mapreduce.sh
cp energy-mr.jar /home/hadoop/energy-mr.jar
```

确认 jar 已在 master：

```bash
ls -lh /home/hadoop/energy-mr.jar
```

直接运行全部 16 个统计任务：

```bash
cd /home/hadoop/mapreduce
chmod +x run-mapreduce-to-mysql.sh
./run-mapreduce-to-mysql.sh
```

脚本默认会在每个任务运行前清空对应结果表，再写入最新统计结果。运行完成后检查 MySQL：

```bash
mysql -h 192.168.26.130 -u energy -p123456 -e "USE energy_project2; SELECT COUNT(*) FROM t_daily_charge_counts; SELECT COUNT(*) FROM t_weekly_charge_counts; SELECT COUNT(*) FROM t_monthly_charge_counts;"
```

如果只想单独重跑一个任务，可以这样执行：

```bash
hadoop jar /home/hadoop/energy-mr.jar DailyChargeCountJob /Car/nvv2t_md.csv \
  --mysql 'jdbc:mysql://192.168.26.130:3306/energy_project2?useSSL=false&serverTimezone=Asia/Shanghai&characterEncoding=utf8' \
  energy 123456
```

如果要保留已有表数据，不让任务先清空表，在最后加 `--no-truncate`：

```bash
hadoop jar /home/hadoop/energy-mr.jar MonthlyChargeCountJob /Car/nvv2t_md.csv \
  --mysql 'jdbc:mysql://192.168.26.130:3306/energy_project2?useSSL=false&serverTimezone=Asia/Shanghai&characterEncoding=utf8' \
  energy 123456 --no-truncate
```

## 六、备用方案：输出到 HDFS 后手动导入 MySQL

如果直接写 MySQL 因连接权限或驱动问题暂时跑不通，可以继续使用旧方式：MapReduce 输出到 HDFS，再合并到 `/tmp`，最后 `LOAD DATA LOCAL INFILE` 导入 MySQL。

单个任务示例：

```bash
hdfs dfs -rm -r -f /Car/output/daily_charge_counts
hadoop jar /home/hadoop/energy-mr.jar DailyChargeCountJob /Car/nvv2t_md.csv /Car/output/daily_charge_counts
hdfs dfs -getmerge /Car/output/daily_charge_counts /tmp/daily_charge_counts.csv
```

进入 MySQL 后导入：

```bash
sudo mysql --local-infile=1
```

```sql
SET GLOBAL local_infile = 1;
USE energy_project2;
TRUNCATE TABLE t_daily_charge_counts;
LOAD DATA LOCAL INFILE '/tmp/daily_charge_counts.csv'
INTO TABLE t_daily_charge_counts
FIELDS TERMINATED BY '\t'
(charge_date, charge_count);
```

检查表：

```sql
SHOW TABLES;
SELECT COUNT(*) FROM t_voltage_current;
SELECT COUNT(*) FROM t_average_charge_speed;
```

## 七、部署 BI 商业智能数据可视化：Datart

Datart 部署在 master 虚拟机，使用 Docker。先创建 Datart 自己的元数据库，这个库只保存 Datart 平台配置，不和项目结果库 `energy_project2` 混用：

```bash
sudo mysql
```

```sql
CREATE DATABASE IF NOT EXISTS datart DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci;

CREATE USER IF NOT EXISTS 'datart'@'localhost' IDENTIFIED BY 'datart123';
CREATE USER IF NOT EXISTS 'datart'@'%' IDENTIFIED BY 'datart123';

GRANT ALL PRIVILEGES ON datart.* TO 'datart'@'localhost';
GRANT ALL PRIVILEGES ON datart.* TO 'datart'@'%';
GRANT SELECT ON energy_project2.* TO 'datart'@'localhost';
GRANT SELECT ON energy_project2.* TO 'datart'@'%';
FLUSH PRIVILEGES;

EXIT;
```

创建 Datart 配置文件：

```bash
mkdir -p /home/hadoop/datart/config
vim /home/hadoop/datart/config/datart.conf
```

写入，注意把 `datart.address` 里的 IP 换成 master 实际 IP：

```properties
datasource.ip=127.0.0.1
datasource.port=3306
datasource.database=datart
datasource.username=datart
datasource.password=datart123

server.port=8080
server.address=0.0.0.0
datart.address=http://192.168.26.130:8080
datart.send-mail=false
```

启动 Datart 容器：

```bash
docker ps
docker run -d \
  --name datart \
  --network host \
  -v /home/hadoop/datart/config/datart.conf:/datart/config/datart.conf \
  datart/datart
```

这里统一使用 `--network host`。这样 Datart 容器会直接使用 master 虚拟机网络，Datart 页面里连接 `energy_project2` 时可以写 `127.0.0.1:3306`。

如果已经创建过容器：

```bash
docker restart datart
docker logs -f datart
```

访问：

```text
http://192.168.26.130:8080
```

Datart 数据源配置：

```text
名称：energy_project2
类型：JDBC
数据库类型：MYSQL
连接地址：jdbc:mysql://127.0.0.1:3306/energy_project2?useUnicode=true&characterEncoding=utf8&serverTimezone=Asia/Shanghai&useSSL=false&allowPublicKeyRetrieval=true
用户：energy
密码：123456
驱动类：com.mysql.cj.jdbc.Driver
```

`allowPublicKeyRetrieval=true` 用于解决 MySQL 8 常见的 `Public Key Retrieval is not allowed`。

建议先创建 8 个核心 View：

```text
view_voltage_current
view_temperature_trend
view_soc_temperature
view_daily_charge_counts
view_charge_time_distribution
view_hourly_soc
view_average_charge_speed
view_performance_report
```

如果已经运行补充统计，再增加下面 8 个 View：

```text
view_cell_voltage
view_energy_capacity
view_charge_current_stats
view_voltage_current_change_rate
view_soc_temperature_variance
view_soc_charge_rate
view_weekly_charge_counts
view_monthly_charge_counts
```

再创建 Chart 和 Dashboard：

```text
engerDashboard
```

最终 Datart 用于演示“BI 商业智能数据可视化”页面。

## 八、部署自定义可视化功能：Flask

在 Windows 本机 PowerShell 中执行：

```powershell
cd D:\实训\Energy\project2_energy_dashboard
D:\anaconda3\python.exe -m pip install -r requirements.txt
D:\anaconda3\python.exe scripts\train_lightgbm_models.py
D:\anaconda3\python.exe app.py
```

访问：

```text
http://127.0.0.1:5056/custom
```

自定义页面的数据来源默认是 MySQL 结果表：

```text
ENERGY_DATA_SOURCE=mysql
ENERGY_DB_HOST=192.168.26.130
ENERGY_DB_USER=energy
ENERGY_DB_PASSWORD=123456
ENERGY_DB_NAME=energy_project2
```

如果 Windows 连接不上虚拟机 MySQL，先检查：

```powershell
Test-NetConnection 192.168.26.130 -Port 3306
```

如果 `TcpTestSucceeded` 是 `False`，在虚拟机检查 MySQL 监听地址、用户授权和防火墙。

## 九、四个机器学习预测功能

当前已实现 4 个模型：

| 功能 | 当前实现模型 | 模型文件 | 任务类型 | 数据来源 |
| --- | --- | --- | --- | --- |
| 预测剩余电量 SOC | 随机森林回归 | `models/battery_soc_random_forest.pkl` | 回归 | `dsv13r2.csv` |
| 预测充电时间 | LightGBM Regressor | `models/charge_time_lightgbm.pkl` | 回归 | `nvv2t_md.csv` |
| 预测充电费用 | LightGBM Regressor | `models/fee_lightgbm.pkl` | 回归 | `nvv2t_md.csv` |
| 预测充电平台 | LightGBM Classifier | `models/platform_lightgbm.pkl` | 分类 | `nvv2t_md.csv` |

四个预测页面的中文参数含义、建议输入范围和示例值见：

```text
docs/prediction_parameter_guide.md
```

训练流程：

```text
CSV
-> pandas 读取和清洗
-> 构造特征 X、预测目标 y
-> 按任务训练随机森林或 LightGBM 模型
-> 保存 models/*.pkl
-> Flask 加载模型
-> 页面或 API 返回预测结果
```

说明：课程资料允许 Python 分析/机器学习直接读取 CSV 或 HDFS 数据。当前项目的统计图表走 Hadoop/MySQL 链路，预测模型训练走 pandas + scikit-learn/LightGBM 链路；如果老师要求“模型训练也必须分布式”，可升级为 Spark MLlib 或 LightGBM on Spark。

## 十、答辩演示顺序

小组成员分工和每人可能被问到的问题见：

```text
docs/team_division_and_defense.md
```

建议按下面顺序演示：

1. 打开 HDFS：展示 `/Car` 下 4 个 CSV。
2. 打开 YARN：展示 MapReduce 任务已运行。
3. 在 master 执行 `./run-mapreduce-to-mysql.sh` 或展示历史运行日志，说明 MapReduce 已直接写入 MySQL。
4. 在 MySQL 执行 `SHOW TABLES;`，展示 16 张结果表，并用 `SELECT COUNT(*)` 检查关键表行数。
5. 打开 Datart：展示数据源、View、Chart、`engerDashboard`。
6. 打开 Flask 自定义页面：展示充电时间分布、每小时 SOC、平均充电速率、性能报告等图表。
7. 展示四个预测功能：剩余 SOC、充电时间、费用、平台。

## 十一、常见问题

| 问题 | 处理方法 |
| --- | --- |
| `hdfs: command not found` | 检查 `HADOOP_HOME` 和 `PATH` |
| `JAVA_HOME is not set` | 在 `$HADOOP_HOME/etc/hadoop/hadoop-env.sh` 配置 `JAVA_HOME` |
| MapReduce 输出目录已存在 | 只在备用 HDFS 输出模式下需要先执行 `hdfs dfs -rm -r -f 输出目录` |
| MapReduce 提示找不到 MySQL 驱动 | 编译前设置 `MYSQL_CONNECTOR_JAR`，把 MySQL Connector/J 打入 `energy-mr.jar` |
| MapReduce 无法连接 MySQL | 检查 MySQL `bind-address`、`energy` 用户 `%` 授权、3306 端口和 JDBC URL |
| MySQL `Loading local data is disabled` | 只在备用手动导入模式下处理，使用 `sudo mysql --local-infile=1` 并执行 `SET GLOBAL local_infile=1;` |
| Datart `Public Key Retrieval is not allowed` | JDBC URL 增加 `allowPublicKeyRetrieval=true` |
| Flask 提示缺少 `pymysql` | 使用 Anaconda Python 执行 `D:\anaconda3\python.exe -m pip install -r requirements.txt` |
| Flask 页面无法读取 MySQL | 检查 `ENERGY_DB_HOST`、MySQL 授权、3306 端口连通性 |
| Chart 中字段选不了 | 先确认 View 已保存并运行成功，再回到 Chart 选择对应 View |
