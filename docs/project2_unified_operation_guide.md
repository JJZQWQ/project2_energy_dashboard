# 项目二统一部署与答辩操作文档

本文把下面四份旧文档统一为一个最终口径：

- `ubuntu_operation_guide_checklist.md`
- `distributed_vm_step_by_step.md`
- `two_project_deployment_guide.md`
- `project_flow.md`

统一原则：

- MapReduce 结果**优先直接写入 MySQL**，`/Car/output` + `getmerge` + `LOAD DATA` 作为备用方案。
- 正式 BI 商业智能数据可视化使用 **Datart 平台 8080**。
- 本项目的 **5056/datart** 和 **5056/bi** 是本机 Datart 风格演示页，不能替代正式 Datart 后端。
- 自定义可视化功能使用 **Windows 本机 Flask 5056/custom**。
- 预测功能以当前代码为准，训练脚本生成四个 LightGBM 模型。

## 一、最终访问入口

示例 IP `192.168.26.130` 表示 master 虚拟机地址，实际部署时用 `hostname -I` 查到的 IP 替换。

| 页面或服务 | 运行位置 | 地址 | 用途 |
| --- | --- | --- | --- |
| 正式 Datart BI 平台 | Ubuntu master | `http://masterIP:8080` | 连接 MySQL、创建 Source/View/Chart/Dashboard、发布或分享 BI 看板 |
| 本机 Datart 风格演示页 | Windows 本机 | `http://127.0.0.1:5056/datart` | 复刻视频中的 `t_enger`、`engerDashboard`、分享页效果 |
| 本机 BI 兼容入口 | Windows 本机 | `http://127.0.0.1:5056/bi` | 与 `/datart` 指向同一演示页面 |
| 自定义可视化功能 | Windows 本机 | `http://127.0.0.1:5056/custom` | 分析图、四个预测功能、答辩展示页面 |
| Flask 兼容首页 | Windows 本机 | `http://127.0.0.1:5056/` | 进入自定义可视化页面 |
| HDFS 管理页 | Ubuntu master | `http://masterIP:9870` | 检查 HDFS 文件和 DataNode |
| YARN 管理页 | Ubuntu master | `http://masterIP:8088` | 检查 MapReduce 任务 |
| Datart 前端开发页，可选 | Windows 或 master | `http://IP:3007` | 只看 Datart 前端界面，不负责保存数据源和 Dashboard |

答辩时口径：

```text
8080 是正式 Datart 平台。
5056/datart 和 5056/bi 是本项目为了复刻视频效果做的本机演示页。
5056/custom 是自定义可视化和预测功能页。
3007 只是 Datart 前端开发服务，可选展示。
```

## 二、整体链路

项目最终有两条展示链路，但数据来源保持一致。

### 1. BI 商业智能数据可视化

```text
CSV 原始数据
-> 上传到 Ubuntu master
-> 上传到 HDFS /Car
-> MapReduce 分布式统计
-> 直接写入 MySQL energy_project2
-> Datart 连接 MySQL
-> 创建 View、Chart、engerDashboard
-> http://masterIP:8080 展示 BI 看板
```

备用链路：

```text
MapReduce 输出到 /Car/output
-> hdfs dfs -getmerge 到 /tmp/*.csv
-> LOAD DATA LOCAL INFILE 导入 MySQL
-> Datart 展示
```

### 2. 自定义可视化和预测功能

```text
Hadoop/MapReduce/MySQL 结果表
-> Windows 本机 Flask 读取结果
-> 图表和页面展示
-> LightGBM 模型提供预测接口
-> http://127.0.0.1:5056/custom
```

说明：`scripts/generate_outputs.py` 只是没有 Hadoop 环境时的本机等价演示，正式答辩应说明页面读取的是 Hadoop/MapReduce/MySQL 产生的结果。

## 三、虚拟机角色

三节点推荐结构：

| 节点 | 示例 IP | 角色 |
| --- | --- | --- |
| master | `192.168.56.101` | NameNode、SecondaryNameNode、ResourceManager、MySQL、Datart、提交 MapReduce 任务 |
| slave1 | `192.168.56.102` | DataNode、NodeManager |
| slave2 | `192.168.56.103` | DataNode、NodeManager |

统一目录和账号：

```text
Linux 用户：hadoop
Hadoop 目录：/opt/hadoop
本地数据目录：/home/hadoop/CarData
HDFS 数据目录：/Car
HDFS 输出目录：/Car/output
项目数据库：energy_project2
项目数据库用户：energy / 123456
Datart 元数据库：datart
Datart 数据库用户：datart / datart123
```

单机伪分布式时，master 同时运行 DataNode 和 NodeManager；三节点分布式时，推荐 master 不写入 `workers`，`workers` 只写 `slave1`、`slave2`。

## 四、三台虚拟机基础准备

三台机器都执行：

```bash
sudo apt update
sudo apt install -y openssh-server ssh rsync vim net-tools curl wget unzip git
sudo apt install -y openjdk-11-jdk maven
```

设置主机名：

```bash
# master
sudo hostnamectl set-hostname master

# slave1
sudo hostnamectl set-hostname slave1

# slave2
sudo hostnamectl set-hostname slave2
```

三台机器都编辑 `/etc/hosts`：

```bash
sudo vim /etc/hosts
```

示例：

```text
192.168.56.101 master
192.168.56.102 slave1
192.168.56.103 slave2
```

如果没有 `hadoop` 用户，三台机器都执行：

```bash
sudo adduser hadoop
sudo usermod -aG sudo hadoop
sudo mkdir -p /opt/hadoop
sudo chown -R hadoop:hadoop /opt/hadoop
```

之后使用 `hadoop` 用户登录。

## 五、配置 SSH 免密

只在 master 执行：

```bash
ssh-keygen -t rsa -P "" -f ~/.ssh/id_rsa
ssh-copy-id hadoop@master
ssh-copy-id hadoop@slave1
ssh-copy-id hadoop@slave2
```

检查：

```bash
ssh master
exit
ssh slave1
exit
ssh slave2
exit
```

三台都不需要密码才算成功。

## 六、安装和配置 Hadoop

以下以 Hadoop 3.3.x 为例。

在 master 解压 Hadoop：

```bash
tar -zxvf ~/hadoop-3.3.x.tar.gz -C /opt
mv /opt/hadoop-3.3.x/* /opt/hadoop/
```

配置环境变量：

```bash
vim ~/.bashrc
```

追加：

```bash
export JAVA_HOME=/usr/lib/jvm/java-11-openjdk-amd64
export HADOOP_HOME=/opt/hadoop
export HADOOP_CONF_DIR=$HADOOP_HOME/etc/hadoop
export PATH=$PATH:$HADOOP_HOME/bin:$HADOOP_HOME/sbin
```

生效：

```bash
source ~/.bashrc
hadoop version
```

### 1. core-site.xml

```bash
vim $HADOOP_HOME/etc/hadoop/core-site.xml
```

```xml
<configuration>
  <property>
    <name>fs.defaultFS</name>
    <value>hdfs://master:9000</value>
  </property>
  <property>
    <name>hadoop.tmp.dir</name>
    <value>/opt/hadoop/tmp</value>
  </property>
</configuration>
```

### 2. hdfs-site.xml

```bash
vim $HADOOP_HOME/etc/hadoop/hdfs-site.xml
```

三节点推荐：

```xml
<configuration>
  <property>
    <name>dfs.replication</name>
    <value>2</value>
  </property>
  <property>
    <name>dfs.namenode.name.dir</name>
    <value>file:/opt/hadoop/dfs/name</value>
  </property>
  <property>
    <name>dfs.datanode.data.dir</name>
    <value>file:/opt/hadoop/dfs/data</value>
  </property>
</configuration>
```

单机伪分布式把 `dfs.replication` 改成 `1`。

### 3. mapred-site.xml

```bash
cp $HADOOP_HOME/etc/hadoop/mapred-site.xml.template $HADOOP_HOME/etc/hadoop/mapred-site.xml
vim $HADOOP_HOME/etc/hadoop/mapred-site.xml
```

```xml
<configuration>
  <property>
    <name>mapreduce.framework.name</name>
    <value>yarn</value>
  </property>
</configuration>
```

### 4. yarn-site.xml

```bash
vim $HADOOP_HOME/etc/hadoop/yarn-site.xml
```

```xml
<configuration>
  <property>
    <name>yarn.resourcemanager.hostname</name>
    <value>master</value>
  </property>
  <property>
    <name>yarn.nodemanager.aux-services</name>
    <value>mapreduce_shuffle</value>
  </property>
</configuration>
```

### 5. workers

三节点：

```bash
vim $HADOOP_HOME/etc/hadoop/workers
```

```text
slave1
slave2
```

单机伪分布式：

```bash
echo "master" > $HADOOP_HOME/etc/hadoop/workers
```

### 6. 分发 Hadoop 到 slave

在 master 执行：

```bash
rsync -av /opt/hadoop/ hadoop@slave1:/opt/hadoop/
rsync -av /opt/hadoop/ hadoop@slave2:/opt/hadoop/
scp ~/.bashrc hadoop@slave1:~/.bashrc
scp ~/.bashrc hadoop@slave2:~/.bashrc
```

在 slave1、slave2 执行：

```bash
source ~/.bashrc
hadoop version
mkdir -p /opt/hadoop/tmp /opt/hadoop/dfs/data
```

## 七、启动 Hadoop 集群

在 master 首次格式化：

```bash
hdfs namenode -format
```

启动：

```bash
start-dfs.sh
start-yarn.sh
```

三节点检查：

```bash
jps
ssh slave1 jps
ssh slave2 jps
```

正常情况：

```text
master：NameNode、SecondaryNameNode、ResourceManager
slave1：DataNode、NodeManager
slave2：DataNode、NodeManager
```

单机伪分布式时，master 还会看到 DataNode、NodeManager。

浏览器检查：

```text
HDFS：http://masterIP:9870
YARN：http://masterIP:8088
```

## 八、上传数据到 HDFS

把 Windows 数据集复制到 master：

```text
D:\实训\Energy\项目2资料\数据集\dsv13r1.csv
D:\实训\Energy\项目2资料\数据集\dsv13r2.csv
D:\实训\Energy\项目2资料\数据集\nvv2t.csv
D:\实训\Energy\项目2资料\数据集\nvv2t_md.csv
```

master 本地目录：

```bash
mkdir -p /home/hadoop/CarData
```

上传到 HDFS：

```bash
hdfs dfs -mkdir -p /Car
hdfs dfs -put -f /home/hadoop/CarData/dsv13r1.csv /Car/dsv13r1.csv
hdfs dfs -put -f /home/hadoop/CarData/dsv13r2.csv /Car/dsv13r2.csv
hdfs dfs -put -f /home/hadoop/CarData/nvv2t.csv /Car/nvv2t.csv
hdfs dfs -put -f /home/hadoop/CarData/nvv2t_md.csv /Car/nvv2t_md.csv
hdfs dfs -ls /Car
```

三节点可检查数据块分布：

```bash
hdfs fsck /Car/dsv13r1.csv -files -blocks -locations
```

## 九、MySQL 建库和授权

在 master 安装 MySQL：

```bash
sudo apt install -y mysql-server
sudo systemctl enable mysql
sudo systemctl start mysql
```

执行项目建表脚本：

```bash
mysql -uroot -p < /home/hadoop/schema.sql
```

如果脚本还在 Windows 项目目录，先把下面文件复制到 master：

```text
D:\实训\Energy\project2_energy_dashboard\sql\schema.sql
```

创建项目用户：

```bash
sudo mysql
```

```sql
CREATE USER IF NOT EXISTS 'energy'@'%' IDENTIFIED BY '123456';
GRANT ALL PRIVILEGES ON energy_project2.* TO 'energy'@'%';
FLUSH PRIVILEGES;
EXIT;
```

如果 Windows Flask 需要连虚拟机 MySQL，确认 MySQL 监听地址、防火墙和用户授权允许远程访问。

核心结果表共 16 张：

```text
t_voltage_current
t_temperature_trend
t_soc_temperature
t_daily_charge_counts
t_charge_time_distribution
t_hourly_soc
t_average_charge_speed
t_performance_report
t_cell_voltage
t_energy_capacity
t_charge_current_stats
t_voltage_current_change_rate
t_soc_temperature_variance
t_soc_charge_rate
t_weekly_charge_counts
t_monthly_charge_counts
```

## 十、编译 MapReduce Jar

当前项目的 MapReduce 源码在：

```text
D:\实训\Energy\project2_energy_dashboard\mapreduce
```

复制到 master，例如：

```bash
cp -r /mnt/hgfs/你的共享文件夹/mapreduce /home/hadoop/
cd /home/hadoop/mapreduce
```

把 MySQL Connector/J 放到 master，例如：

```text
/home/hadoop/mysql-connector-j-8.4.0.jar
```

编译：

```bash
chmod +x build-mapreduce.sh
export MYSQL_CONNECTOR_JAR=/home/hadoop/mysql-connector-j-8.4.0.jar
./build-mapreduce.sh
cp energy-mr.jar /home/hadoop/energy-mr.jar
ls -lh /home/hadoop/energy-mr.jar
```

## 十一、运行 MapReduce，推荐直写 MySQL

推荐执行项目脚本：

```bash
cd /home/hadoop/mapreduce
chmod +x run-mapreduce-to-mysql.sh
./run-mapreduce-to-mysql.sh
```

脚本默认配置：

```text
JAR_FILE=/home/hadoop/energy-mr.jar
JDBC_URL=jdbc:mysql://192.168.26.130:3306/energy_project2?useSSL=false&serverTimezone=Asia/Shanghai&characterEncoding=utf8
JDBC_USER=energy
JDBC_PASSWORD=123456
```

如果 master IP 不是 `192.168.26.130`，执行前覆盖环境变量：

```bash
export JDBC_URL='jdbc:mysql://masterIP:3306/energy_project2?useSSL=false&serverTimezone=Asia/Shanghai&characterEncoding=utf8'
./run-mapreduce-to-mysql.sh
```

单独运行一个任务示例：

```bash
hadoop jar /home/hadoop/energy-mr.jar DailyChargeCountJob /Car/nvv2t_md.csv \
  --mysql 'jdbc:mysql://masterIP:3306/energy_project2?useSSL=false&serverTimezone=Asia/Shanghai&characterEncoding=utf8' \
  energy 123456
```

不清空已有表数据时加：

```bash
--no-truncate
```

检查 MySQL：

```bash
mysql -h masterIP -u energy -p123456 -e "USE energy_project2; SHOW TABLES; SELECT COUNT(*) FROM t_daily_charge_counts;"
```

## 十二、备用方案：HDFS 输出后手动导入 MySQL

只有直写 MySQL 因驱动或权限暂时失败时才使用本方案。

运行 HDFS 输出模式：

```bash
hdfs dfs -rm -r -f /Car/output/daily_charge_counts
hadoop jar /home/hadoop/energy-mr.jar DailyChargeCountJob /Car/nvv2t_md.csv /Car/output/daily_charge_counts
hdfs dfs -getmerge /Car/output/daily_charge_counts /tmp/daily_charge_counts.csv
```

导入 MySQL：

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

其他任务按同样方式导入到对应表。

## 十三、部署正式 Datart BI 平台

Datart 部署在 master，推荐 Docker + `--network host`。

### 1. 安装 Docker

```bash
sudo apt install -y docker.io
sudo systemctl enable docker
sudo systemctl start docker
sudo usermod -aG docker hadoop
```

重新登录 `hadoop` 用户后检查：

```bash
docker ps
```

如权限仍不够，临时使用 `sudo docker`。

### 2. 创建 Datart 元数据库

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

### 3. Datart 配置文件

```bash
mkdir -p /home/hadoop/datart/config
vim /home/hadoop/datart/config/datart.conf
```

写入，并把 `masterIP` 换成真实 IP：

```properties
datasource.ip=127.0.0.1
datasource.port=3306
datasource.database=datart
datasource.username=datart
datasource.password=datart123

server.port=8080
server.address=0.0.0.0
datart.address=http://masterIP:8080
datart.send-mail=false
```

### 4. 启动 Datart

```bash
docker run -d \
  --name datart \
  --network host \
  -v /home/hadoop/datart/config/datart.conf:/datart/config/datart.conf \
  datart/datart
```

如果已经创建过容器：

```bash
docker restart datart
docker logs -f datart
```

访问：

```text
http://masterIP:8080
```

默认演示账号常见为：

```text
demo / 123456
```

以 Datart 页面或部署包说明为准。

### 5. Datart 连接项目库

Datart 页面中新建数据源：

```text
名称：energy_project2
类型：JDBC
数据库类型：MYSQL
连接地址：jdbc:mysql://127.0.0.1:3306/energy_project2?useUnicode=true&characterEncoding=utf8&serverTimezone=Asia/Shanghai&useSSL=false&allowPublicKeyRetrieval=true
用户：energy
密码：123456
驱动类：com.mysql.cj.jdbc.Driver
```

因为容器使用 `--network host`，所以 Datart 内连接 MySQL 可以写 `127.0.0.1:3306`。

建议 View：

```text
view_voltage_current
view_temperature_trend
view_soc_temperature
view_daily_charge_counts
view_charge_time_distribution
view_hourly_soc
view_average_charge_speed
view_performance_report
view_cell_voltage
view_energy_capacity
view_charge_current_stats
view_voltage_current_change_rate
view_soc_temperature_variance
view_soc_charge_rate
view_weekly_charge_counts
view_monthly_charge_counts
```

建议 Dashboard 命名：

```text
engerDashboard
```

视频口径可保留：

```text
t_enger
enger1 到 enger7
engerDashboard
shareDashboard
```

## 十四、Windows 本机 Flask 页面

在 Windows PowerShell 执行：

```powershell
cd D:\实训\Energy\project2_energy_dashboard
D:\anaconda3\python.exe -m pip install -r requirements.txt
D:\anaconda3\python.exe scripts\train_lightgbm_models.py
D:\anaconda3\python.exe app.py
```

访问：

```text
自定义可视化：http://127.0.0.1:5056/custom
Datart 风格演示：http://127.0.0.1:5056/datart
BI 兼容入口：http://127.0.0.1:5056/bi
```

如果自定义页面读取 MySQL，环境变量统一为：

```text
ENERGY_DATA_SOURCE=mysql
ENERGY_DB_HOST=masterIP
ENERGY_DB_USER=energy
ENERGY_DB_PASSWORD=123456
ENERGY_DB_NAME=energy_project2
```

检查 Windows 到虚拟机 MySQL 连通性：

```powershell
Test-NetConnection masterIP -Port 3306
```

## 十五、四个预测功能

当前代码以 `scripts/train_lightgbm_models.py` 和 `ml_models.py` 为准，生成并加载以下模型：

| 功能 | 当前模型文件 | 接口 |
| --- | --- | --- |
| 预测充电时间 | `models/charge_time_lightgbm.pkl` | `POST /api/custom/predict/charge_time` |
| 预测剩余电量 SOC | `models/remaining_soc_lightgbm.pkl` | `POST /api/custom/predict/remaining_soc` |
| 预测充电费用 | `models/fee_lightgbm.pkl` | `POST /api/custom/predict/fee` |
| 预测充电平台 | `models/platform_lightgbm.pkl` | `POST /api/custom/predict/platform` |

数据来源：

```text
nvv2t_md.csv：充电时间、费用、平台预测
dsv13r2.csv：剩余电量 SOC 预测
```

训练流程：

```text
CSV
-> pandas 读取和清洗
-> 构造特征 X、预测目标 y
-> LightGBM 回归或分类
-> 保存 models/*.pkl
-> Flask 加载模型并返回预测结果
```

预测参数说明见：

```text
docs/prediction_parameter_guide.md
```

## 十六、答辩演示顺序

建议按下面顺序：

1. 展示项目背景：新能源充电桩大数据分析。
2. 展示四个数据文件：`dsv13r1.csv`、`dsv13r2.csv`、`nvv2t.csv`、`nvv2t_md.csv`。
3. 打开 HDFS `9870`，展示 `/Car` 下四个 CSV。
4. 打开 YARN `8088`，展示 MapReduce 任务。
5. 在 master 展示 `run-mapreduce-to-mysql.sh` 或历史运行日志，说明 MapReduce 直写 MySQL。
6. 在 MySQL 执行 `SHOW TABLES;` 和 `SELECT COUNT(*)`，展示 16 张结果表。
7. 打开正式 Datart `8080`，展示数据源、View、Chart、`engerDashboard`。
8. 打开本机 `/datart` 或 `/bi`，说明它是复刻视频效果的演示页。
9. 打开 `/custom`，展示充电次数、每时 SOC、充电时间分布、平均充电速率、性能报告等图表。
10. 展示四个预测功能：剩余 SOC、充电时间、费用、平台。
11. 总结：Hadoop/HDFS/MapReduce 负责分布式计算，MySQL 统一承接结果，Datart 做 BI，可视化和预测由 Flask + LightGBM 完成。

## 十七、检查清单

### 基础环境

- [ ] 三台虚拟机能互相 `ping`。
- [ ] master 能免密登录 slave1、slave2。
- [ ] JDK、Maven、Hadoop 环境变量正常。
- [ ] MySQL 已安装并可登录。

### Hadoop

- [ ] master `jps` 有 NameNode、SecondaryNameNode、ResourceManager。
- [ ] slave1/slave2 `jps` 有 DataNode、NodeManager。
- [ ] HDFS `9870` 可访问。
- [ ] YARN `8088` 可访问。
- [ ] HDFS `/Car` 下有四个 CSV。
- [ ] `fsck` 能看到数据块分布。

### MapReduce/MySQL

- [ ] `energy-mr.jar` 已生成。
- [ ] MySQL Connector/J 已打进 jar。
- [ ] `run-mapreduce-to-mysql.sh` 已运行成功。
- [ ] `energy_project2` 中 16 张结果表存在。
- [ ] 关键表 `SELECT COUNT(*)` 有数据。

### Datart

- [ ] Datart 元数据库 `datart` 已创建。
- [ ] `datart` 用户已授权。
- [ ] `datart.conf` 中 IP 和数据库配置正确。
- [ ] Datart 容器已启动。
- [ ] `http://masterIP:8080` 可访问。
- [ ] Datart 能连接 `energy_project2`。
- [ ] View、Chart、`engerDashboard` 已创建。

### Flask 和预测

- [ ] Windows 已安装 Python 依赖。
- [ ] `scripts/train_lightgbm_models.py` 已运行。
- [ ] 四个 `models/*_lightgbm.pkl` 已生成。
- [ ] `python app.py` 启动成功。
- [ ] `/custom`、`/datart`、`/bi` 可访问。
- [ ] 四个预测接口可返回结果。

## 十八、常见问题

| 问题 | 处理 |
| --- | --- |
| `hdfs: command not found` | 检查 `HADOOP_HOME`、`PATH`、`source ~/.bashrc` |
| `JAVA_HOME is not set` | 在 `$HADOOP_HOME/etc/hadoop/hadoop-env.sh` 或 `~/.bashrc` 设置 `JAVA_HOME` |
| master 看不到 DataNode | 三节点推荐 master 不当 worker，这是正常的；检查 slave 上的 DataNode |
| MapReduce 找不到 MySQL 驱动 | 编译前设置 `MYSQL_CONNECTOR_JAR` 并重新运行 `build-mapreduce.sh` |
| MapReduce 连不上 MySQL | 检查 `JDBC_URL`、MySQL `bind-address`、`energy` 用户 `%` 授权和 3306 端口 |
| `Loading local data is disabled` | 只在备用手动导入模式下处理，使用 `mysql --local-infile=1` 并执行 `SET GLOBAL local_infile=1` |
| Datart `Public Key Retrieval is not allowed` | JDBC URL 增加 `allowPublicKeyRetrieval=true` |
| Datart 连不上 MySQL | 使用 `--network host` 时填 `127.0.0.1:3306`，并确认用户密码正确 |
| Flask 读不到 MySQL | 检查 `ENERGY_DB_HOST`、MySQL 授权、Windows 到 master 的 3306 连通性 |
| 预测模型文件缺失 | 运行 `D:\anaconda3\python.exe scripts\train_lightgbm_models.py` |

## 十九、答辩口径

可以这样说明：

```text
本项目按照任务书要求搭建了 Hadoop/HDFS/MapReduce 分布式计算链路。四个 CSV 数据文件上传到 HDFS 的 /Car 目录后，由 16 个 MapReduce 统计任务完成电压、电流、温度、SOC、充电次数、充电时长、充电速率和性能分类等指标计算。当前推荐方案是 MapReduce 直接把结果写入 MySQL 的 energy_project2 数据库，HDFS 输出再手动导入 MySQL 作为备用方案。

BI 商业智能数据可视化使用正式 Datart 平台完成，访问地址是 http://masterIP:8080。Datart 连接 MySQL 结果库，创建 View、Chart 和 engerDashboard，实现 BI 看板和分享页面。本项目的 5056/datart 和 5056/bi 是为了复刻视频效果做的本机演示页，正式平台仍以 8080 为准。

自定义可视化功能运行在 Windows 本机 Flask 页面，访问地址是 http://127.0.0.1:5056/custom。它读取 Hadoop/MapReduce/MySQL 的结果并展示分析图，同时加载 LightGBM 模型实现剩余电量 SOC、充电时间、充电费用和充电平台预测。
```
