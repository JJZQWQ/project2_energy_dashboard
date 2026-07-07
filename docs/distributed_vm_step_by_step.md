# 三台虚拟机分布式部署逐机操作指南

本文按三台 Ubuntu 虚拟机说明每台机器分别做什么。示例 IP 可按你的实际环境替换。

| 虚拟机 | 示例 IP | 角色 | 职责 |
| --- | --- | --- | --- |
| master | `192.168.56.101` | 主节点 | NameNode、ResourceManager、MySQL、Datart、提交 MapReduce 任务 |
| slave1 | `192.168.56.102` | 从节点 | DataNode、NodeManager |
| slave2 | `192.168.56.103` | 从节点 | DataNode、NodeManager |

统一约定：

```text
Linux 用户：hadoop
Hadoop 目录：/opt/hadoop
本地数据目录：/home/hadoop/CarData
HDFS 数据目录：/Car
HDFS 输出目录：/Car/output
MySQL 数据库：energy_project2
```

## 一、三台虚拟机都要做

### 1. 设置主机名

master：

```bash
sudo hostnamectl set-hostname master
```

slave1：

```bash
sudo hostnamectl set-hostname slave1
```

slave2：

```bash
sudo hostnamectl set-hostname slave2
```

设置后重新登录终端。

### 2. 配置 hosts

三台机器都执行：

```bash
sudo vim /etc/hosts
```

加入：

```text
192.168.56.101 master
192.168.56.102 slave1
192.168.56.103 slave2
```

检查：

```bash
ping master
ping slave1
ping slave2
```

### 3. 安装基础软件

三台机器都执行：

```bash
sudo apt update
sudo apt install -y openssh-server ssh rsync vim net-tools curl wget unzip
sudo apt install -y openjdk-11-jdk
```

检查：

```bash
java -version
```

### 4. 准备 hadoop 用户和目录

如果没有 `hadoop` 用户，三台机器都执行：

```bash
sudo adduser hadoop
sudo usermod -aG sudo hadoop
```

之后用 `hadoop` 用户登录。

三台机器都执行：

```bash
sudo mkdir -p /opt/hadoop
sudo chown -R hadoop:hadoop /opt/hadoop
```

## 二、master 要做

### 1. 配置 SSH 免密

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

都不需要密码才算成功。

### 2. 安装 Hadoop 到 master

把 Hadoop 安装包放到 master，例如：

```text
/home/hadoop/hadoop-3.3.x.tar.gz
```

执行：

```bash
tar -zxvf ~/hadoop-3.3.x.tar.gz -C /opt
mv /opt/hadoop-3.3.x/* /opt/hadoop/
```

配置环境变量：

```bash
vim ~/.bashrc
```

加入：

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

### 3. 在 master 配置 Hadoop

#### core-site.xml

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

#### hdfs-site.xml

```bash
vim $HADOOP_HOME/etc/hadoop/hdfs-site.xml
```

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

#### mapred-site.xml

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

#### yarn-site.xml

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

#### workers

```bash
vim $HADOOP_HOME/etc/hadoop/workers
```

```text
slave1
slave2
```

### 4. 分发 Hadoop 到两个从节点

在 master 执行：

```bash
rsync -av /opt/hadoop/ hadoop@slave1:/opt/hadoop/
rsync -av /opt/hadoop/ hadoop@slave2:/opt/hadoop/
scp ~/.bashrc hadoop@slave1:~/.bashrc
scp ~/.bashrc hadoop@slave2:~/.bashrc
```

## 三、slave1 和 slave2 要做

在 slave1 和 slave2 分别执行：

```bash
source ~/.bashrc
hadoop version
mkdir -p /opt/hadoop/tmp
mkdir -p /opt/hadoop/dfs/data
```

注意：

```text
slave1/slave2 不格式化 NameNode。
slave1/slave2 只负责 DataNode 和 NodeManager。
```

## 四、启动 Hadoop 集群

以下都在 master 执行。

### 1. 首次格式化

只第一次执行：

```bash
hdfs namenode -format
```

### 2. 启动 HDFS

```bash
start-dfs.sh
```

检查 master：

```bash
jps
```

应看到：

```text
NameNode
SecondaryNameNode
```

检查 slave：

```bash
ssh slave1 jps
ssh slave2 jps
```

应看到：

```text
DataNode
```

### 3. 启动 YARN

```bash
start-yarn.sh
```

master 检查：

```bash
jps
```

应看到：

```text
ResourceManager
```

slave 检查：

```bash
ssh slave1 jps
ssh slave2 jps
```

应看到：

```text
NodeManager
```

### 4. 浏览器检查

```text
HDFS：http://masterIP:9870
YARN：http://masterIP:8088
```

## 五、每台虚拟机具体职责

### master

master 做：

```text
管理 HDFS 元数据：NameNode
管理任务调度：ResourceManager
提交 MapReduce 任务
安装 MySQL 并保存统计结果
安装 Datart 并展示 BI 仪表板
```

### slave1

slave1 做：

```text
保存 HDFS 数据块：DataNode
执行 MapReduce 子任务：NodeManager
```

### slave2

slave2 做：

```text
保存 HDFS 数据块：DataNode
执行 MapReduce 子任务：NodeManager
```

## 六、master 上传数据到 HDFS

把 Windows 数据集上传到 master：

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

上传后执行：

```bash
hdfs dfs -mkdir -p /Car
hdfs dfs -put -f /home/hadoop/CarData/dsv13r1.csv /Car/dsv13r1.csv
hdfs dfs -put -f /home/hadoop/CarData/dsv13r2.csv /Car/dsv13r2.csv
hdfs dfs -put -f /home/hadoop/CarData/nvv2t.csv /Car/nvv2t.csv
hdfs dfs -put -f /home/hadoop/CarData/nvv2t_md.csv /Car/nvv2t_md.csv
hdfs dfs -ls /Car
```

检查数据块是否分布在 slave：

```bash
hdfs fsck /Car/dsv13r1.csv -files -blocks -locations
```

## 七、master 提交 MapReduce

本项目已经在 Windows 工程中补好了 Java MapReduce 源码：

```text
D:\实训\Energy\project2_energy_dashboard\mapreduce
```

先把整个 `mapreduce` 文件夹复制到 VMware 共享文件夹，然后在 master 上复制到 hadoop 用户目录。下面假设共享文件夹名是 `vmware的共享文件夹`：

```bash
su - hadoop
cp -r /mnt/hgfs/vmware的共享文件夹/mapreduce /home/hadoop/
cd /home/hadoop/mapreduce
```

如果共享文件夹名不一样，先用下面命令查看真实名字：

```bash
ls /mnt/hgfs
```

### 1. 在 master 编译 Jar

确认 Hadoop 环境变量正确：

```bash
echo $HADOOP_HOME
hadoop version
```

然后编译：

```bash
chmod +x build-mapreduce.sh
./build-mapreduce.sh
cp energy-mr.jar /home/hadoop/energy-mr.jar
ls -lh /home/hadoop/energy-mr.jar
```

生成的 Jar 路径应为：

```text
/home/hadoop/energy-mr.jar
```

### 2. 确认 YARN 已启动

```bash
jps
ssh slave1 jps
ssh slave2 jps
```

master 应看到 `ResourceManager`，slave1、slave2 应看到 `NodeManager`。如果没有，执行：

```bash
start-yarn.sh
```

### 3. 运行 BI 商业智能数据可视化统计任务

执行：

```bash
hdfs dfs -rm -r -f /Car/output/voltage_current
hadoop jar /home/hadoop/energy-mr.jar VoltageCurrentJob /Car/dsv13r1.csv /Car/output/voltage_current

hdfs dfs -rm -r -f /Car/output/temperature_trend
hadoop jar /home/hadoop/energy-mr.jar TemperatureTrendJob /Car/dsv13r1.csv /Car/output/temperature_trend

hdfs dfs -rm -r -f /Car/output/soc_temperature
hadoop jar /home/hadoop/energy-mr.jar SocTemperatureJob /Car/dsv13r1.csv /Car/output/soc_temperature
```

### 4. 运行自定义可视化所需的补充统计任务

这些任务对应实践任务书中的充电次数频率、每时平均 SOC、充电时间分布、性能指标分类报告等功能：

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

### 5. 查看结果

```bash
hdfs dfs -ls /Car/output
hdfs dfs -cat /Car/output/voltage_current/part-r-00000
hdfs dfs -cat /Car/output/temperature_trend/part-r-00000
hdfs dfs -cat /Car/output/soc_temperature/part-r-00000
hdfs dfs -cat /Car/output/daily_charge_counts/part-r-00000
hdfs dfs -cat /Car/output/charge_time_distribution/part-r-00000
hdfs dfs -cat /Car/output/hourly_soc/part-r-00000
hdfs dfs -cat /Car/output/average_charge_speed/part-r-00000
hdfs dfs -cat /Car/output/performance_report/part-r-00000
```

YARN 页面应看到任务记录：

```text
http://masterIP:8088
```

## 八、master 安装 MySQL 并导入结果

master 执行：

```bash
sudo apt install -y mysql-server
sudo systemctl enable mysql
sudo systemctl start mysql
```

执行建表 SQL：

```bash
mysql -uroot -p < schema.sql
```

合并 HDFS 输出：

```bash
hdfs dfs -getmerge /Car/output/voltage_current /tmp/voltage_current.csv
hdfs dfs -getmerge /Car/output/temperature_trend /tmp/temperature_trend.csv
hdfs dfs -getmerge /Car/output/soc_temperature /tmp/soc_temperature.csv
hdfs dfs -getmerge /Car/output/daily_charge_counts /tmp/daily_charge_counts.csv
hdfs dfs -getmerge /Car/output/charge_time_distribution /tmp/charge_time_distribution.csv
hdfs dfs -getmerge /Car/output/hourly_soc /tmp/hourly_soc.csv
hdfs dfs -getmerge /Car/output/average_charge_speed /tmp/average_charge_speed.csv
hdfs dfs -getmerge /Car/output/performance_report /tmp/performance_report.csv
```

导入 MySQL：

```bash
mysql --local-infile=1 -uroot -p
```

进入后执行：

```sql
USE energy_project2;

LOAD DATA LOCAL INFILE '/tmp/voltage_current.csv'
INTO TABLE t_voltage_current
FIELDS TERMINATED BY '\t'
(record_hour, avg_pack_voltage, avg_charge_current);

LOAD DATA LOCAL INFILE '/tmp/temperature_trend.csv'
INTO TABLE t_temperature_trend
FIELDS TERMINATED BY '\t'
(record_hour, max_temperature, min_temperature);

LOAD DATA LOCAL INFILE '/tmp/soc_temperature.csv'
INTO TABLE t_soc_temperature
FIELDS TERMINATED BY '\t'
(soc_segment, avg_max_temperature, avg_min_temperature, record_count);

LOAD DATA LOCAL INFILE '/tmp/daily_charge_counts.csv'
INTO TABLE t_daily_charge_counts
FIELDS TERMINATED BY '\t'
(charge_date, charge_count);

LOAD DATA LOCAL INFILE '/tmp/charge_time_distribution.csv'
INTO TABLE t_charge_time_distribution
FIELDS TERMINATED BY '\t'
(charge_time_range, charge_count, ratio_percent);

LOAD DATA LOCAL INFILE '/tmp/hourly_soc.csv'
INTO TABLE t_hourly_soc
FIELDS TERMINATED BY '\t'
(record_hour, avg_soc, record_count);

LOAD DATA LOCAL INFILE '/tmp/average_charge_speed.csv'
INTO TABLE t_average_charge_speed
FIELDS TERMINATED BY '\t'
(start_hour, avg_charge_speed, record_count);

LOAD DATA LOCAL INFILE '/tmp/performance_report.csv'
INTO TABLE t_performance_report
FIELDS TERMINATED BY '\t'
(category, record_count);
```

检查：

```sql
SELECT COUNT(*) FROM t_voltage_current;
SELECT COUNT(*) FROM t_temperature_trend;
SELECT COUNT(*) FROM t_soc_temperature;
SELECT COUNT(*) FROM t_daily_charge_counts;
SELECT COUNT(*) FROM t_charge_time_distribution;
SELECT COUNT(*) FROM t_hourly_soc;
SELECT COUNT(*) FROM t_average_charge_speed;
SELECT COUNT(*) FROM t_performance_report;
```

## 九、master 部署 Datart

本项目这里要区分三件事：

```text
1. Datart 原始前端源码：datart-master/frontend，提供 UI 风格参考。
2. BI 商业智能数据可视化改造页：project2_energy_dashboard 的 /datart，UI 按 Datart 风格做，功能按项目视频改造成 t_enger、engerDashboard、图表和分享流程。
3. 正式 Datart 平台：8080，包含后端、登录、数据源、图表、Dashboard，可连接 MySQL 结果库。
```

项目答辩建议这样展示：

```text
5056/datart：展示“BI 商业智能数据可视化”的 Datart 风格改造页面和视频效果。
8080：如果部署成功，用正式 Datart 证明可以连接 MySQL 结果表。
3007：可选，只用于查看 datart-master/frontend 原始前端开发界面。
```

### 0. 运行 BI 商业智能数据可视化改造页

这是最符合视频演示效果的页面，运行在 Windows 本机：

```powershell
cd D:\实训\Energy\project2_energy_dashboard
python app.py
```

访问：

```text
http://127.0.0.1:5056/datart
```

页面效果：

```text
左侧 Datart 模块栏
-> t_enger 资源树
-> engerDashboard 仪表板
-> 平均组电压、电流、温度、SOC、充电次数、充电时间分布等图表
-> 分享链接弹窗
-> shareDashboard 独立分享页面
```

这个页面读取 `/api/dashboard` 的数据。正式演示时可以说明：数据来自 Hadoop/HDFS/MapReduce 输出后导入 MySQL 或导出结果文件，前端按照 Datart 风格呈现 BI 看板。

### 1. 准备 Datart 元数据库

Datart 自己需要一个元数据库，用来保存用户、数据源、图表、Dashboard 配置。这个库和项目结果库 `energy_project2` 分开。

在 master 执行：

```bash
sudo mysql
```

进入 MySQL 后执行：

```sql
CREATE DATABASE IF NOT EXISTS datart DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci;

CREATE USER IF NOT EXISTS 'datart'@'%' IDENTIFIED BY 'datart123';
GRANT ALL PRIVILEGES ON datart.* TO 'datart'@'%';
GRANT SELECT ON energy_project2.* TO 'datart'@'%';
FLUSH PRIVILEGES;

SHOW DATABASES;
EXIT;
```

说明：

```text
datart：Datart 平台自己的配置库。
energy_project2：MapReduce 结果库，Datart 作为数据源读取它。
```

### 2. 路线 A：用 Docker 启动正式 Datart，推荐

如果 master 能联网，先安装 Docker：

```bash
sudo apt update
sudo apt install -y docker.io
sudo systemctl enable docker
sudo systemctl start docker
sudo usermod -aG docker hadoop
```

执行完 `usermod` 后重新登录 hadoop 用户，或者临时用 `sudo docker`。

创建 Datart 配置文件：

```bash
mkdir -p /home/hadoop/datart/config
vim /home/hadoop/datart/config/datart.conf
```

写入：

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

其中 `datart.address` 里的 `192.168.26.130` 换成 master 的真实 IP。`datasource.ip=127.0.0.1` 是因为 Datart 容器使用 `--network host`，会直接访问 master 本机 MySQL。

启动 Datart：

```bash
sudo docker run -d \
  --name datart \
  --network host \
  -v /home/hadoop/datart/config/datart.conf:/datart/config/datart.conf \
  datart/datart
```

说明：这里使用 `--network host` 是当前最终推荐配置。这样 Datart 容器直接使用 master 虚拟机网络，Datart 里连接项目结果库 `energy_project2` 时，MySQL 地址可以写 `127.0.0.1:3306`。桥接网络端口映射方式容易让容器内的 `127.0.0.1` 指向容器自己，不一定能连接 master 本机 MySQL，因此本项目不采用。

检查：

```bash
sudo docker ps
sudo docker logs -f datart
```

浏览器访问：

```text
http://192.168.26.130:8080
```

默认账号按 Datart 页面提示或部署包说明使用，常见演示账号为：

```text
demo / 123456
```

如果 Docker 拉镜像失败，说明 master 网络访问 Docker Hub 不通，可以改用路线 B，在 Windows 运行前端界面，或者把 Datart 安装包离线复制到 master。

### 3. 在正式 Datart 中连接项目结果库

登录 `http://192.168.26.130:8080` 后，创建数据源：

```text
Source -> New Source -> MySQL
```

填写：

```text
Host：192.168.26.130
Port：3306
Database：energy_project2
Username：datart
Password：datart123
```

测试连接成功后，基于这些表建 View、Chart、Dashboard：

```text
t_voltage_current
t_temperature_trend
t_soc_temperature
t_daily_charge_counts
t_charge_time_distribution
t_hourly_soc
t_average_charge_speed
t_performance_report
```

建议图表：

```text
t_voltage_current：平均组电压/平均充电电流折线图
t_temperature_trend：最高/最低温度趋势折线图
t_soc_temperature：SOC 分段温度柱状图
t_daily_charge_counts：充电次数趋势图
t_charge_time_distribution：充电时长分布图
```

### 4. 路线 B：运行演示里的 Datart 前端界面

如果你说的是“视频演示里的前端页面”，就是运行 `datart-master/frontend`。这个可以放在 Windows 本机运行，也可以复制到 master 运行。

Windows 本机运行方式：

```powershell
cd D:\实训\Energy\datart-master\frontend
npm run start:project2
```

访问：

```text
http://127.0.0.1:3007
```

如果要从局域网或虚拟机访问 Windows 前端，需要使用 Windows 的真实 IP，例如：

```text
http://WindowsIP:3007
```

注意：

```text
3007 是前端开发服务，主要用于展示视频里的界面效果。
8080 是正式 Datart 后端服务，才能登录、保存数据源、创建图表和 Dashboard。
```

访问：

```text
完整后端：http://masterIP:8080
前端开发：http://masterIP:3007
```

Datart 数据源填写：

```text
类型：MySQL
Host：master 或 127.0.0.1
Port：3306
Database：energy_project2
Username：root 或 datart
Password：你的密码
```

Datart 操作：

```text
Source -> View -> Chart -> Dashboard -> 发布/分享
```

## 十、Windows 本机做什么

Windows 本机运行自定义可视化页面，不参与 Hadoop 集群角色。

作用：

```text
读取 Hadoop/MapReduce 导出的结果
Flask 接收页面请求
seaborn/matplotlib 或前端图表展示
提供预测页面
```

启动：

```powershell
cd D:\实训\Energy\project2_energy_dashboard
python app.py
```

访问：

```text
http://127.0.0.1:5056
```

如果严格对接 Hadoop 结果，把 master 上的 `/tmp/*.csv` 复制回：

```text
D:\实训\Energy\project2_energy_dashboard\outputs
```

## 十一、验收顺序

```text
1. 三台机器互 ping 成功。
2. master 免密登录 slave1、slave2 成功。
3. master jps 有 NameNode、ResourceManager。
4. slave1/slave2 jps 有 DataNode、NodeManager。
5. HDFS 9870 页面可访问。
6. YARN 8088 页面可访问。
7. HDFS /Car 下有四个 CSV。
8. fsck 能看到数据块分布在 slave1、slave2。
9. MapReduce 任务运行成功。
10. /Car/output 下有输出。
11. MySQL 结果表有数据。
12. Datart 能连接 MySQL 并展示 Dashboard。
13. Windows 本机 5056 自定义可视化页面可访问。
```

## 十二、一句话记忆

```text
master：管集群、交任务、存 MySQL、跑 Datart。
slave1：存数据块、跑计算任务。
slave2：存数据块、跑计算任务。
Windows：跑自定义 Flask 可视化页面。
```
