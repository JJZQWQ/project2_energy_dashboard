# Ubuntu 26.04 LTS 操作指南和检查清单

本文用于项目二答辩和实际搭建，说明如何完成两条演示链路：

- Ubuntu 虚拟机：使用 Hadoop、HDFS、MapReduce、MySQL、Datart 实现分布式 BI 商业智能数据可视化。
- 本机 Windows：使用 Flask/Python 实现自定义可视化和预测功能，对应资料视频 `自定义可视化功能演示 （下）.mp4`。

如果使用三台虚拟机分布式部署，请优先查看逐机操作指南：

```text
docs/distributed_vm_step_by_step.md
```

项目最终分成两个页面入口，不能混在一起讲：

```text
1. BI 商业智能数据可视化页面
   正式 Datart 平台：http://虚拟机IP:8080
   Datart 前端开发页：http://虚拟机IP:3007
   本项目复刻演示入口：http://127.0.0.1:5056/bi

2. 自定义可视化功能页面
   本机 Flask 页面：http://127.0.0.1:5056/custom
   兼容首页入口：http://127.0.0.1:5056/
```

资料视频对应关系：

```text
BI商业智能数据可视化 项目演示(上).mp4
-> 对应 Ubuntu 虚拟机 + Hadoop/HDFS/MapReduce/MySQL + Datart 平台流程
-> 截图中的地址是 192.168.172.100:8080，资源树有 t_enger、engerDashboard
-> 页面形态是 Datart 项目界面，不是本机 Flask 自定义页面

自定义可视化功能演示 （下）.mp4
-> 对应本机 Flask/Python + 自定义前端页面流程
-> 截图中的地址是 127.0.0.1:5056
-> 页面形态是深灰左侧菜单、金色顶部横幅、白色内容区
```

## 一、整体流程

### 1. BI 商业智能数据可视化

```text
CSV 原始数据
-> 上传到 Ubuntu 虚拟机
-> 上传到 HDFS /Car
-> MapReduce 分布式统计
-> HDFS 输出 /Car/output
-> 导入 MySQL 结果表
-> Datart 连接 MySQL 数据源
-> 创建 View、Chart、Dashboard
-> Datart Dashboard 展示 BI 商业智能数据可视化
```

数据流：

```text
项目2资料/数据集/*.csv
-> /home/hadoop/CarData
-> hdfs://.../Car
-> hdfs://.../Car/output/...
-> energy_project2 数据库
-> Datart 数据源
-> Datart 仪表板
-> http://虚拟机IP:8080
```

说明：

- 这是资料视频 `BI商业智能数据可视化 项目演示(上).mp4` 的页面。
- 视频里的页面是 Datart 平台界面，地址栏为 `192.168.172.100:8080`。
- 本项目代码中 `/bi` 是为了复刻这个 BI 页面效果，方便本机查看；正式分布式演示仍以 Datart `8080` 页面为准。

### 2. 自定义可视化功能

自定义可视化功能按资料视频 `自定义可视化功能演示 （下）.mp4` 的效果运行在本机，页面入口是 `http://127.0.0.1:5056/custom`。它对应任务书里的功能 2 到功能 10，包括充电时间与次数频率分析、每时电池平均 SOC、充电时间分布图、平均充电速率、性能指标分类报告，以及剩余电量、充电时间、充电费用、充电平台选用等预测功能。

这部分不是 Datart 页面，也不是 `8080` 端口页面。它是 Flask 自定义页面，但数据来源应来自 Hadoop/HDFS 的分析结果或机器学习结果。

也就是说：**Hadoop/HDFS 是数据分析计算来源，Flask/seaborn/matplotlib 是本机页面展示方式。**

```text
CSV 原始数据
-> 上传到 HDFS /Car
-> MapReduce 或数据分析挖掘任务
-> HDFS 输出结果或 MySQL 结果表
-> 本机 Flask 读取分析结果
-> seaborn/matplotlib 生成图表
-> 自定义前端页面展示图表和预测结果
```

数据流：

```text
项目2资料/数据集/*.csv
-> Ubuntu HDFS：/Car
-> MapReduce/数据分析挖掘输出：/Car/output/...
-> getmerge 导出结果或写入 MySQL
-> 本机 project2_energy_dashboard
-> Flask 路由
-> seaborn/matplotlib 图表
-> http://127.0.0.1:5056/custom
```

当前代码中的 `scripts/generate_outputs.py` 是为了没有 Hadoop 环境时进行本机等价演示，不能替代任务书中的 Hadoop/HDFS/数据分析挖掘链路。正式答辩时应表述为“本机页面读取分布式计算结果并完成可视化呈现”，而不是“本机直接从原始 CSV 完成全部流程”。

## 二、虚拟机配置建议

### 1. 单机伪分布式演示

适合课程答辩和本地演示：

```text
系统：Ubuntu Server 26.04 LTS
CPU：2 核以上
内存：6GB 以上，推荐 8GB
硬盘：40GB 以上
网络：桥接模式或 NAT + 端口转发
```

### 2. 三节点分布式演示

适合展示完整分布式结构：

```text
master：NameNode、ResourceManager、MySQL、Datart
slave1：DataNode、NodeManager
slave2：DataNode、NodeManager
```

建议资源：

```text
master：2 核 4GB+
slave1：1-2 核 2GB+
slave2：1-2 核 2GB+
```

### 3. 软件版本建议

```text
Ubuntu：26.04 LTS
JDK：OpenJDK 11
Hadoop：3.3.x
MySQL：5.7+ 或 8.x
Maven：3.6+
Node.js：16 或 18，Datart 前端更推荐 16/18
Python：3.10+
```

说明：

- 指导书写的是 CentOS7.x、Hadoop2.x+、MySQL5.5.62，这是课程参考环境。
- Ubuntu 26.04 LTS 可以使用，但建议配新一些的 Hadoop 3.3.x 和 MySQL 8。
- Datart 文档要求 JDK 1.8+、MySQL 5.7+，因此 JDK11 和 MySQL8 可以作为推荐组合。

## 三、Ubuntu 基础准备

### 1. 更新系统

```bash
sudo apt update
sudo apt upgrade -y
```

### 2. 安装基础工具

```bash
sudo apt install -y openssh-server ssh rsync vim net-tools curl wget unzip git
sudo apt install -y openjdk-11-jdk maven mysql-server python3 python3-pip
```

### 3. 配置主机名

单机伪分布式：

```bash
sudo hostnamectl set-hostname master
```

三节点时分别设置：

```text
master
slave1
slave2
```

编辑 hosts：

```bash
sudo vim /etc/hosts
```

示例：

```text
192.168.56.101 master
192.168.56.102 slave1
192.168.56.103 slave2
```

### 4. 配置 SSH 免密

```bash
ssh-keygen -t rsa -P "" -f ~/.ssh/id_rsa
cat ~/.ssh/id_rsa.pub >> ~/.ssh/authorized_keys
chmod 600 ~/.ssh/authorized_keys
ssh localhost
```

三节点时，把 master 的公钥复制到 slave：

```bash
ssh-copy-id hadoop@slave1
ssh-copy-id hadoop@slave2
```

## 四、安装和配置 Hadoop

以下以 Hadoop 3.3.x 为例。

### 1. 解压 Hadoop

```bash
sudo mkdir -p /opt
sudo tar -zxvf hadoop-3.3.x.tar.gz -C /opt
sudo mv /opt/hadoop-3.3.x /opt/hadoop
sudo chown -R $USER:$USER /opt/hadoop
```

### 2. 配置环境变量

编辑：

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
java -version
hadoop version
```

### 3. 配置 core-site.xml

```bash
vim $HADOOP_HOME/etc/hadoop/core-site.xml
```

内容：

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

### 4. 配置 hdfs-site.xml

```bash
vim $HADOOP_HOME/etc/hadoop/hdfs-site.xml
```

单机伪分布式：

```xml
<configuration>
  <property>
    <name>dfs.replication</name>
    <value>1</value>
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

三节点时 `dfs.replication` 可改为 `2` 或 `3`。

### 5. 配置 mapred-site.xml

```bash
cp $HADOOP_HOME/etc/hadoop/mapred-site.xml.template $HADOOP_HOME/etc/hadoop/mapred-site.xml
vim $HADOOP_HOME/etc/hadoop/mapred-site.xml
```

内容：

```xml
<configuration>
  <property>
    <name>mapreduce.framework.name</name>
    <value>yarn</value>
  </property>
</configuration>
```

### 6. 配置 yarn-site.xml

```bash
vim $HADOOP_HOME/etc/hadoop/yarn-site.xml
```

内容：

```xml
<configuration>
  <property>
    <name>yarn.nodemanager.aux-services</name>
    <value>mapreduce_shuffle</value>
  </property>
  <property>
    <name>yarn.resourcemanager.hostname</name>
    <value>master</value>
  </property>
</configuration>
```

### 7. 配置 workers

单机：

```bash
echo "master" > $HADOOP_HOME/etc/hadoop/workers
```

三节点：

```text
slave1
slave2
```

### 8. 格式化并启动 Hadoop

首次运行：

```bash
hdfs namenode -format
start-dfs.sh
start-yarn.sh
jps
```

正常应看到：

```text
NameNode
DataNode
ResourceManager
NodeManager
SecondaryNameNode
```

Web 页面：

```text
HDFS：http://master:9870
YARN：http://master:8088
```

## 五、上传数据到 HDFS

### 1. 上传数据到虚拟机

把 Windows 中的数据：

```text
D:\实训\Energy\项目2资料\数据集
```

上传到 Ubuntu：

```text
/home/hadoop/CarData
```

文件包括：

```text
dsv13r1.csv
dsv13r2.csv
nvv2t.csv
nvv2t_md.csv
```

### 2. 上传到 HDFS

```bash
hdfs dfs -mkdir -p /Car
hdfs dfs -put -f /home/hadoop/CarData/dsv13r1.csv /Car/dsv13r1.csv
hdfs dfs -put -f /home/hadoop/CarData/dsv13r2.csv /Car/dsv13r2.csv
hdfs dfs -put -f /home/hadoop/CarData/nvv2t.csv /Car/nvv2t.csv
hdfs dfs -put -f /home/hadoop/CarData/nvv2t_md.csv /Car/nvv2t_md.csv
hdfs dfs -ls /Car
```

## 六、MapReduce 统计任务

当前项目设计了 3 个基础 MapReduce 统计任务，输入文件均为：

```text
/Car/dsv13r1.csv
```

### 1. 每小时平均组电压和平均充电电流

```text
输入：/Car/dsv13r1.csv
输出：/Car/output/voltage_current
MySQL 表：t_voltage_current
```

统计口径：

```text
key：record_time 截取到小时
value：pack_voltage, abs(charge_current)
reduce：同一小时求平均电压和平均电流
```

### 2. 最高和最低温度趋势

```text
输入：/Car/dsv13r1.csv
输出：/Car/output/temperature_trend
MySQL 表：t_temperature_trend
```

统计口径：

```text
key：record_time 截取到小时
value：max_temperature, min_temperature
reduce：同一小时取最高温度最大值、最低温度最小值
```

### 3. 不同 SOC 状态下平均温度

```text
输入：/Car/dsv13r1.csv
输出：/Car/output/soc_temperature
MySQL 表：t_soc_temperature
```

统计口径：

```text
key：SOC 分段，0-20%、20-40%、40-60%、60-80%、80-100%
value：max_temperature, min_temperature
reduce：每个 SOC 分段求平均最高温度和平均最低温度
```

### 4. 运行命令模板

如果你把 Java MapReduce 程序打成 `energy-mr.jar`，运行方式如下：

```bash
hdfs dfs -rm -r -f /Car/output/voltage_current
hadoop jar energy-mr.jar VoltageCurrentJob /Car/dsv13r1.csv /Car/output/voltage_current

hdfs dfs -rm -r -f /Car/output/temperature_trend
hadoop jar energy-mr.jar TemperatureTrendJob /Car/dsv13r1.csv /Car/output/temperature_trend

hdfs dfs -rm -r -f /Car/output/soc_temperature
hadoop jar energy-mr.jar SocTemperatureJob /Car/dsv13r1.csv /Car/output/soc_temperature
```

查看输出：

```bash
hdfs dfs -cat /Car/output/voltage_current/part-r-00000
hdfs dfs -cat /Car/output/temperature_trend/part-r-00000
hdfs dfs -cat /Car/output/soc_temperature/part-r-00000
```

## 七、MySQL 建库和导入结果

### 1. 初始化 MySQL

```bash
sudo systemctl start mysql
sudo systemctl enable mysql
sudo mysql
```

如需设置 root 密码：

```sql
ALTER USER 'root'@'localhost' IDENTIFIED WITH mysql_native_password BY '123456';
FLUSH PRIVILEGES;
```

### 2. 创建项目结果表

项目已有脚本：

```text
project2_energy_dashboard/sql/schema.sql
```

复制到 Ubuntu 后执行：

```bash
mysql -uroot -p < schema.sql
```

核心表：

```text
t_voltage_current
t_temperature_trend
t_soc_temperature
t_daily_charge_counts
t_charge_time_distribution
```

### 3. 合并 HDFS 输出到本地

```bash
hdfs dfs -getmerge /Car/output/voltage_current /tmp/voltage_current.csv
hdfs dfs -getmerge /Car/output/temperature_trend /tmp/temperature_trend.csv
hdfs dfs -getmerge /Car/output/soc_temperature /tmp/soc_temperature.csv
```

### 4. 导入 MySQL

如果 MapReduce 输出使用制表符分隔，可用以下 SQL：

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
```

检查：

```sql
SELECT COUNT(*) FROM t_voltage_current;
SELECT COUNT(*) FROM t_temperature_trend;
SELECT COUNT(*) FROM t_soc_temperature;
SELECT * FROM t_voltage_current LIMIT 5;
```

## 八、Datart BI 平台

Datart 用于展示 BI 商业智能数据可视化。

### 1. 推荐部署方式：master 虚拟机 Docker 部署

本项目推荐把 Datart Docker 部署在 `master` 虚拟机上：

```text
master：NameNode、ResourceManager、MySQL、Datart Docker
slave1：DataNode、NodeManager
slave2：DataNode、NodeManager
```

这样 Datart 连接 MySQL 和 Hadoop 结果库最直接，浏览器访问：

```text
http://masterIP:8080
```

如果你的 master IP 是 `192.168.26.130`，则访问：

```text
http://192.168.26.130:8080
```

### 2. Docker 权限检查

在 `master` 上切换到 `hadoop` 用户：

```bash
su - hadoop
```

检查 Docker：

```bash
docker ps
```

如果出现：

```text
permission denied while trying to connect to the docker API
```

说明当前 `hadoop` 会话没有 Docker 权限。处理方式：

```bash
sudo usermod -aG docker hadoop
exit
su - hadoop
groups
docker ps
```

`groups` 输出中应包含 `docker`。如果只是临时继续操作，也可以所有 Docker 命令前加 `sudo`。

### 3. Docker Hub 拉取失败处理

如果拉取镜像时报错：

```text
failed to resolve reference "docker.io/datart/datart:latest"
connect: connection refused
```

这是 Docker Hub 网络问题，不是 Datart 配置问题。先配置镜像加速器：

```bash
sudo mkdir -p /etc/docker
sudo vim /etc/docker/daemon.json
```

可写入：

```json
{
  "builder": {
    "gc": {
      "defaultKeepStorage": "20GB",
      "enabled": true
    }
  },
  "experimental": false,
  "registry-mirrors": [
    "https://docker.1ms.run",
    "https://docker.xuanyuan.me",
    "https://docker.m.daocloud.io"
  ]
}
```

重启 Docker：

```bash
sudo systemctl daemon-reload
sudo systemctl restart docker
docker info
```

确认 `docker info` 中出现 `Registry Mirrors` 后，再拉取：

```bash
docker pull datart/datart
```

如果 `latest` 拉取失败，可尝试指定版本：

```bash
docker pull datart/datart:1.0.0-beta.4
```

如果镜像源仍不可用，改用 Windows 下载后导入 Ubuntu：

```powershell
docker pull datart/datart
docker save datart/datart -o datart.tar
```

把 `datart.tar` 放入 VMware 共享文件夹后，在 Ubuntu master 执行：

```bash
docker load -i /mnt/hgfs/你的共享文件夹/datart.tar
docker images
```

### 4. 创建 Datart 元数据库

Datart 需要一个自己的元数据库，用来保存用户、数据源、图表、Dashboard 配置。这个库建议叫 `datart`，不要和项目结果库 `energy_project2` 混用。

```bash
sudo mysql
```

```sql
CREATE DATABASE IF NOT EXISTS datart DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci;

CREATE USER IF NOT EXISTS 'datart'@'localhost' IDENTIFIED BY 'datart123';
CREATE USER IF NOT EXISTS 'datart'@'%' IDENTIFIED BY 'datart123';

ALTER USER 'datart'@'localhost' IDENTIFIED BY 'datart123';
ALTER USER 'datart'@'%' IDENTIFIED BY 'datart123';

GRANT ALL PRIVILEGES ON datart.* TO 'datart'@'localhost';
GRANT ALL PRIVILEGES ON datart.* TO 'datart'@'%';
GRANT SELECT ON energy_project2.* TO 'datart'@'localhost';
GRANT SELECT ON energy_project2.* TO 'datart'@'%';

FLUSH PRIVILEGES;

EXIT;
```

两个数据库的作用：

```text
datart：Datart 平台配置库
energy_project2：MapReduce 结果库，给 BI 图表读取
```

### 5. 编写 Datart 配置文件

```bash
mkdir -p /home/hadoop/datart/config
vim /home/hadoop/datart/config/datart.conf
```

写入以下内容。把 `192.168.26.130` 换成你的 master IP：

```text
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

检查配置：

```bash
cat /home/hadoop/datart/config/datart.conf
```

### 6. 启动 Datart 容器

如果使用 `latest` 镜像：

```bash
docker run -d \
  --name datart \
  --network host \
  -v /home/hadoop/datart/config/datart.conf:/datart/config/datart.conf \
  datart/datart
```

如果使用指定版本镜像：

```bash
docker run -d \
  --name datart \
  --network host \
  -v /home/hadoop/datart/config/datart.conf:/datart/config/datart.conf \
  datart/datart:1.0.0-beta.4
```

检查容器：

```bash
docker ps
docker logs -f datart
```

如果容器名已存在，先看旧容器状态：

```bash
docker ps -a
docker logs datart
```

确认不需要旧容器时再删除重建：

```bash
docker rm -f datart
```

### 7. 浏览器访问 Datart

在 Windows 浏览器访问：

```text
http://192.168.26.130:8080
```

如果打不开，在 master 检查：

```bash
ss -lntp | grep 8080
docker ps
docker logs datart
sudo ufw allow 8080/tcp
```

默认账号一般为：

```text
demo / 123456
```

### 8. Datart 连接项目结果库

登录 Datart 后，新建 MySQL 数据源，连接的是项目结果库 `energy_project2`：

```text
类型：MySQL
host：127.0.0.1
port：3306
database：energy_project2
username：root 或项目数据库用户docker logs -f datart
password：MySQL 密码
```

因为 Datart 容器使用了 `--network host`，所以 MySQL host 可以写 `127.0.0.1`。

如果不用 `--network host`，则 host 应写 master IP，并且 MySQL 需要允许远程连接。

### 9. 创建 BI 可视化资源

Datart 中按以下顺序创建：

```text
1. 创建 Source：连接 energy_project2。
2. 创建 View：选择 t_voltage_current、t_temperature_trend、t_soc_temperature 等表。
3. 创建 Chart：配置折线图、柱状图、饼图。
4. 创建 Dashboard：命名为 engerDashboard 或按视频命名。
5. 发布或分享 Dashboard。
```

建议图表：

```text
t_voltage_current：每小时平均组电压/平均充电电流折线图
t_temperature_trend：最高/最低温度趋势折线图
t_soc_temperature：SOC 分段温度柱状图
t_charge_time_distribution：充电时间分布柱状图或饼图
```

最终对应视频上半部分：

```text
http://masterIP:8080
-> Datart 平台
-> t_enger
-> enger1 到 enger7
-> engerDashboard
-> shareDashboard 页面
```

### 10. 其他启动方式选择

方式一：使用 Datart 后端完整服务，端口 `8080`。

```text
http://虚拟机IP:8080
```

方式二：只启动 Datart 前端开发页面，端口 `3007`。

```bash
cd datart-master/frontend
npm run start:project2
```

访问：

```text
http://虚拟机IP:3007
```

注意：

- 只看前端界面，用 `3007` 可以。
- 要登录、建数据源、建图表、保存 Dashboard，需要 Datart 后端 `8080`。

### 11. Datart 连接 MySQL 的操作流程

在 Datart 页面中：

```text
数据源
-> 新建数据源
-> 选择 MySQL
-> 填写 host、port、database、username、password
-> 测试连接
-> 保存
```

建议配置：

```text
host：master 或虚拟机 IP
port：3306
database：energy_project2
username：root 或 datart
password：你的 MySQL 密码
```

### 12. Datart 创建可视化

```text
1. 创建 Source：连接 MySQL。
2. 创建 View：选择 t_voltage_current、t_temperature_trend、t_soc_temperature 等表。
3. 创建 Chart：根据字段配置柱状图、折线图、饼图。
4. 创建 Dashboard：把多个 Chart 拖入仪表板。
5. 发布或分享 Dashboard。
```

建议图表：

```text
t_voltage_current：每小时平均组电压/平均充电电流折线图
t_temperature_trend：最高/最低温度趋势折线图
t_soc_temperature：SOC 分段温度柱状图
t_charge_time_distribution：充电时间分布柱状图或饼图
```

## 九、本机自定义可视化页面

自定义可视化用于展示项目流程、分析图和预测功能。根据资料中的 `自定义可视化功能演示 （下）.mp4`，该部分页面运行在本机；但数据来源应来自 Hadoop/HDFS 的分析结果或机器学习结果。

本机目录：

```text
D:\实训\Energy\project2_energy_dashboard
```

### 1. 准备分布式分析结果

先在 Ubuntu/Hadoop 环境中完成对应功能计算，再把结果交给本机 Flask 使用。

分析类功能：

```text
充电时间与次数频率分析
每时电池平均 SOC
充电时间分布图分析
平均充电速率图分析
性能指标分类分析报告
```

推荐流程：

```bash
hdfs dfs -getmerge /Car/output/charge_frequency /tmp/charge_frequency.csv
hdfs dfs -getmerge /Car/output/hourly_soc /tmp/hourly_soc.csv
hdfs dfs -getmerge /Car/output/charge_time_distribution /tmp/charge_time_distribution.csv
hdfs dfs -getmerge /Car/output/average_charge_speed /tmp/average_charge_speed.csv
```

然后把这些结果文件复制到本机项目，例如：

```text
D:\实训\Energy\project2_energy_dashboard\outputs
```

预测类功能：

```text
预测剩余电量
预测充电时间
预测充电费用
预测充电平台选用
```

推荐流程：

```text
HDFS 中的 nvv2t_md.csv
-> 机器学习训练/预测
-> 模型文件或预测结果
-> Flask 页面表单调用模型或读取预测结果
```

### 2. 安装 Python 依赖

Windows 本机 PowerShell：

```bash
cd project2_energy_dashboard
python -m pip install -r requirements.txt
```

如果按任务书严格实现，可视化代码应使用：

```text
Flask
seaborn
matplotlib
```

当前 `requirements.txt` 只保留了最小演示依赖，后续严格实现时应补充：

```text
seaborn
matplotlib
pandas
```

### 3. 本机等价演示数据生成

```bash
python scripts/generate_outputs.py
```

生成：

```text
outputs/voltage_current.csv
outputs/temperature.csv
outputs/soc_temperature.csv
static/data/dashboard.json
```

说明：

```text
这一步是本机等价演示，用于没有 Hadoop 环境时快速生成展示数据。
如果已经从 Hadoop/HDFS 导出了结果，应优先使用分布式计算后的结果。
```

### 4. 启动服务

```bash
python app.py
```

访问：

```text
http://127.0.0.1:5056
```

接口：

```text
GET /api/dashboard
POST /api/predict
GET /health
```

### 5. 页面点击后的正确逻辑

根据实践任务书，各菜单的逻辑应理解为：

```text
点击菜单项
-> Flask 路由接收请求
-> 读取 Hadoop/MapReduce/机器学习产生的结果
-> 使用 seaborn/matplotlib 生成图表
-> 返回 HTML 页面
-> 浏览器显示可视化结果
```

例如“充电时间与次数频率分析功能”：

```text
点击“充电时间与次数频率分析”
-> Flask 进入对应路由
-> 读取充电时间与次数频率统计结果
-> seaborn/matplotlib 绘制频率图
-> 页面显示结果
```

## 十、答辩演示顺序

建议按下面顺序讲：

```text
1. 展示项目背景：新能源充电桩大数据分析。
2. 展示数据集：dsv13r1、dsv13r2、nvv2t、nvv2t_md。
3. 展示 HDFS：/Car 目录中有四个 CSV。
4. 展示 MapReduce：运行三个统计任务。
5. 展示 HDFS 输出：/Car/output/...
6. 展示 MySQL：energy_project2 结果表有数据。
7. 展示 Datart：连接 MySQL，展示 BI 仪表板。
8. 展示自定义可视化：在本机打开 `http://127.0.0.1:5056`，说明页面读取的是 Hadoop/HDFS 分析结果，Flask/seaborn/matplotlib 负责展示。
9. 展示预测功能：输入参数，调用 /api/predict 返回结果。
10. 总结：分布式计算 + BI 可视化 + 机器学习预测。
```

## 十一、操作检查清单

### 1. Ubuntu 基础环境

- [ ] Ubuntu 26.04 LTS 安装完成。
- [ ] 网络可访问，Windows 能 ping 通虚拟机 IP。
- [ ] SSH 服务已启动。
- [ ] 主机名已设置。
- [ ] `/etc/hosts` 已配置。
- [ ] SSH 免密登录正常。
- [ ] JDK 已安装，`java -version` 正常。
- [ ] Maven 已安装，`mvn -v` 正常。
- [ ] MySQL 已安装并可登录。

### 2. Hadoop/HDFS/YARN

- [ ] Hadoop 已解压到 `/opt/hadoop`。
- [ ] `JAVA_HOME`、`HADOOP_HOME`、`PATH` 已配置。
- [ ] `core-site.xml` 已配置。
- [ ] `hdfs-site.xml` 已配置。
- [ ] `mapred-site.xml` 已配置。
- [ ] `yarn-site.xml` 已配置。
- [ ] `workers` 已配置。
- [ ] `hdfs namenode -format` 已完成。
- [ ] `start-dfs.sh` 正常。
- [ ] `start-yarn.sh` 正常。
- [ ] `jps` 能看到 NameNode、DataNode、ResourceManager、NodeManager。
- [ ] HDFS Web 页面 `9870` 可访问。
- [ ] YARN Web 页面 `8088` 可访问。

### 3. 数据上传

- [ ] 四个 CSV 已上传到 Ubuntu 本地 `/home/hadoop/CarData`。
- [ ] HDFS `/Car` 目录已创建。
- [ ] `dsv13r1.csv` 已上传到 `/Car`。
- [ ] `dsv13r2.csv` 已上传到 `/Car`。
- [ ] `nvv2t.csv` 已上传到 `/Car`。
- [ ] `nvv2t_md.csv` 已上传到 `/Car`。
- [ ] `hdfs dfs -ls /Car` 能看到四个文件。

### 4. MapReduce

- [ ] Java MapReduce 项目已创建。
- [ ] `VoltageCurrentJob` 已实现。
- [ ] `TemperatureTrendJob` 已实现。
- [ ] `SocTemperatureJob` 已实现。
- [ ] 已打包为 `energy-mr.jar`。
- [ ] 三个任务均可运行。
- [ ] `/Car/output/voltage_current` 有输出。
- [ ] `/Car/output/temperature_trend` 有输出。
- [ ] `/Car/output/soc_temperature` 有输出。
- [ ] `hdfs dfs -cat` 查看输出正常。

### 5. MySQL

- [ ] `energy_project2` 数据库已创建。
- [ ] `schema.sql` 已执行。
- [ ] `t_voltage_current` 已创建。
- [ ] `t_temperature_trend` 已创建。
- [ ] `t_soc_temperature` 已创建。
- [ ] HDFS 输出已 `getmerge` 到 `/tmp`。
- [ ] MapReduce 结果已导入 MySQL。
- [ ] `SELECT COUNT(*)` 查询有数据。

### 6. Datart BI

- [ ] Datart 部署位置已确定：推荐部署在 `master` 虚拟机。
- [ ] Docker 已安装并启动。
- [ ] `hadoop` 用户执行 `docker ps` 不再报权限错误，或已确认后续命令使用 `sudo docker`。
- [ ] `/etc/docker/daemon.json` 已配置镜像加速器。
- [ ] `sudo systemctl restart docker` 已执行。
- [ ] `docker info` 能看到 `Registry Mirrors`。
- [ ] `docker pull datart/datart` 或 `docker pull datart/datart:1.0.0-beta.4` 成功。
- [ ] Datart 元数据库 `datart` 已创建。
- [ ] Datart 数据库用户已创建并授权。
- [ ] `/home/hadoop/datart/config/datart.conf` 已配置。
- [ ] `datart.address` 已改成 master IP，例如 `http://192.168.26.130:8080`。
- [ ] Datart 容器已启动。
- [ ] `docker ps` 能看到 `datart` 容器。
- [ ] `docker logs datart` 没有持续启动错误。
- [ ] master 的 `8080` 端口已监听。
- [ ] Windows 浏览器可以访问 `http://masterIP:8080`。
- [ ] Datart 能登录。
- [ ] Datart 中已新建 MySQL 数据源，连接 `energy_project2`。
- [ ] MySQL 数据源测试连接成功。
- [ ] 已创建 View。
- [ ] 已创建 Chart。
- [ ] 已创建 Dashboard，例如 `engerDashboard`。
- [ ] Dashboard 能显示 MapReduce 统计结果。
- [ ] 分享或发布功能可以展示。
- [ ] 已截图保存 Datart 平台页面、Dashboard 页面和分享页面。

### 7. 本机自定义可视化

- [ ] 本机已进入 `D:\实训\Energy\project2_energy_dashboard`。
- [ ] Hadoop/HDFS 分析结果已导出到本机，或已准备本机等价演示数据。
- [ ] Python 依赖已安装。
- [ ] 如严格按任务书实现，`seaborn`、`matplotlib`、`pandas` 已安装。
- [ ] `python scripts/generate_outputs.py` 运行成功。
- [ ] `outputs/*.csv` 已生成。
- [ ] `static/data/dashboard.json` 已生成。
- [ ] `python app.py` 启动成功。
- [ ] `http://127.0.0.1:5056` 可访问。
- [ ] `GET /api/dashboard` 返回数据。
- [ ] `POST /api/predict` 返回预测结果。

### 8. 提交材料

- [ ] 项目源代码。
- [ ] MapReduce 源代码或任务设计说明。
- [ ] MySQL 建表 SQL。
- [ ] HDFS 上传命令截图。
- [ ] MapReduce 运行截图。
- [ ] HDFS 输出截图。
- [ ] MySQL 查询截图。
- [ ] Datart BI 仪表板截图。
- [ ] 自定义可视化页面截图。
- [ ] 预测功能截图。
- [ ] 实践报告。
- [ ] PPT 答辩材料。

## 十二、常见问题

### 1. HDFS 上传失败

检查 Hadoop 是否启动：

```bash
jps
hdfs dfsadmin -report
```

### 2. 输出目录已存在

MapReduce 输出目录不能提前存在，先删除：

```bash
hdfs dfs -rm -r -f /Car/output/voltage_current
```

### 3. MySQL 导入失败

检查是否允许 `LOCAL INFILE`：

```sql
SHOW VARIABLES LIKE 'local_infile';
SET GLOBAL local_infile = 1;
```

客户端导入可加：

```bash
mysql --local-infile=1 -uroot -p
```

### 4. Datart 连不上 MySQL

检查：

```text
MySQL 是否监听 3306
防火墙是否放行 3306
用户是否允许远程登录
数据库名是否是 energy_project2
```

### 5. 自定义页面打不开

检查 Flask 服务：

```bash
curl http://127.0.0.1:5056/health
```

如果是本机运行，优先检查是否已经在 `project2_energy_dashboard` 目录执行：

```bash
python app.py
```

如果后续改成虚拟机运行，才需要检查防火墙：

```bash
sudo ufw allow 5056
sudo ufw allow 3007
sudo ufw allow 8080
```

## 十三、答辩口径

可以这样说明：

```text
本项目按照任务书要求，设计了两条展示链路。

第一条是分布式 BI 商业智能数据可视化链路：原始 CSV 数据上传到 HDFS 的 /Car 目录，通过 MapReduce 完成电压、电流、温度、SOC 等指标统计，统计结果输出到 HDFS，再导入 MySQL 结果表。Datart 连接 MySQL 作为 BI 数据源，创建图表和仪表板，实现分布式 BI 商业智能数据可视化。

第二条是自定义可视化链路：根据资料中的自定义可视化演示视频，该功能页面运行在本机 Windows 环境；但按实践任务书要求，它的数据来源仍然来自 Hadoop、HDFS、数据分析挖掘或机器学习结果。本机 Flask 负责接收页面点击请求，读取分布式计算结果，并使用 seaborn、matplotlib 生成可视化图表。当前代码中的 Python 脚本只是没有 Hadoop 环境时的本机等价演示方式。

两条链路的数据口径一致，区别在于第一条用 Datart 做 BI 平台展示，第二条用本机 Flask、seaborn、matplotlib 做自定义页面展示；二者前面的 Hadoop/HDFS/数据分析挖掘或机器学习数据来源不能省略。
```
