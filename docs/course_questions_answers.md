# 课程资料问题与答辩回答汇总

本文档用于回答以下资料中的问题：

```text
项目2资料/第1课时_项目认知与功能拆解.md
项目2资料/第2课时_模块实现指南与提交要求.md
项目2资料/新能源充电桩大数据项目.md
```

## 一、项目总体问题

### 1. 新能源充电桩大数据项目要解决什么业务问题？

本项目把充电桩、电池状态和充电行为 CSV 数据转换成可分析、可展示、可预测的系统。它解决三类问题：

1. 运行状态分析：电压、电流、温度、SOC 是否正常。
2. 充电行为分析：每天充电次数、充电时间分布、平均充电速率。
3. 预测分析：预测剩余电量、充电时间、充电费用和充电平台。

### 2. 项目最终分成几个页面？

分成两个页面：

| 页面 | 技术 | 说明 |
| --- | --- | --- |
| BI 商业智能数据可视化 | Datart | 展示 MySQL 结果表生成的 View、Chart、Dashboard |
| 自定义可视化功能 | Flask + Python | 展示 seaborn/matplotlib 图表和机器学习预测功能 |

### 3. 总体数据流是什么？

```text
CSV 原始数据
-> HDFS /Car
-> Java MapReduce 批处理
-> HDFS /Car/output/*
-> MySQL energy_project2
-> Datart BI 看板

CSV / MySQL 结果表
-> pandas 数据分析
-> seaborn/matplotlib 生成图表
-> 随机森林/LightGBM 训练预测模型
-> Flask 页面和接口展示
```

## 二、数据集问题

### 4. 四个 CSV 分别怎么用？

| 文件 | 使用方式 |
| --- | --- |
| `dsv13r1.csv` | 无表头，适合 MapReduce 批处理；当前生成电压、电流、温度、SOC 等统计结果 |
| `dsv13r2.csv` | 有表头，适合 pandas；当前用于剩余电量 SOC 预测 |
| `nvv2t.csv` | 充电会话行为数据，可作为后续行为分析备用 |
| `nvv2t_md.csv` | 建模字段更完整；当前用于预测充电时间、费用、平台，也用于充电时间分布、每日次数、平均速率统计 |

### 5. 为什么要上传到 HDFS？

HDFS 用于统一保存原始 CSV 和 MapReduce 输出结果。这样数据不只存在本机文件夹，而是进入分布式存储，MapReduce 可以从 HDFS 读取数据并把结果写回 HDFS。

### 6. HDFS 中目前有哪些关键目录？

```text
/Car
/Car/dsv13r1.csv
/Car/dsv13r2.csv
/Car/nvv2t.csv
/Car/nvv2t_md.csv
/Car/output/*
```

## 三、Hadoop 与 MapReduce 问题

### 7. MapReduce 在项目中负责什么？

MapReduce 负责批量统计。Mapper 把原始 CSV 行转换成 key/value，Reducer 按 key 聚合，输出业务指标。例如按小时统计平均 SOC，按日期统计充电次数，按充电时长区间统计占比。

### 8. 为什么 MapReduce 要设计 key/value？

因为 MapReduce 的核心是“按 key 分组、按 value 聚合”。例如：

| 任务 | key | value |
| --- | --- | --- |
| 每小时平均 SOC | 小时 | SOC 值 |
| 每日充电次数 | 日期 | 1 |
| 充电时间分布 | 时间区间 | 1 |
| 平均充电速率 | 开始小时 | 充电速率 |

Mapper 输出 key/value，Reducer 对同一个 key 下的 value 求和、计数、平均或比例。

### 9. 当前实现了哪些 MapReduce 统计任务？

当前实现了 8 个任务：

| HDFS 输出目录 | MySQL 表 | 业务含义 |
| --- | --- | --- |
| `/Car/output/voltage_current` | `t_voltage_current` | 平均组电压与平均充电电流 |
| `/Car/output/temperature_trend` | `t_temperature_trend` | 最高和最低温度趋势 |
| `/Car/output/soc_temperature` | `t_soc_temperature` | SOC 区间与平均温度 |
| `/Car/output/daily_charge_counts` | `t_daily_charge_counts` | 每日充电次数 |
| `/Car/output/charge_time_distribution` | `t_charge_time_distribution` | 充电时间分布和占比 |
| `/Car/output/hourly_soc` | `t_hourly_soc` | 每小时平均 SOC |
| `/Car/output/average_charge_speed` | `t_average_charge_speed` | 平均充电速率 |
| `/Car/output/performance_report` | `t_performance_report` | 性能指标分类报告 |

### 10. MapReduce 输出目录已存在怎么办？

Hadoop 默认不允许输出到已存在目录。重新运行前执行：

```bash
hdfs dfs -rm -r -f /Car/output/目录名
```

再提交对应 MapReduce 任务。

## 四、MySQL 与 Datart 问题

### 11. MySQL 在项目中负责什么？

MySQL 是 MapReduce 结果和 BI 看板之间的桥梁。MapReduce 输出的是 HDFS 文件，Datart 更适合读取结构化数据库，所以需要把统计结果导入 MySQL 结果表。

### 12. Datart 和 Flask 有什么区别？

| 对比项 | Datart BI 页面 | Flask 自定义页面 |
| --- | --- | --- |
| 主要目标 | 低代码 BI 看板 | 自定义 Python 分析和预测 |
| 数据来源 | MySQL 结果表 | MySQL 结果表、CSV、模型文件 |
| 图表方式 | Datart Chart/Dashboard | seaborn、matplotlib、前端页面 |
| 运行位置 | Ubuntu 虚拟机 Docker | Windows 本机 |
| 演示地址 | `http://192.168.26.130:8080` | `http://127.0.0.1:5056/custom` |

### 13. Datart 中应该创建哪些资源？

推荐顺序：

```text
数据源 energy_project2
-> View
-> Chart
-> Dashboard engerDashboard
-> 发布或播放
```

View 建议对应 8 张结果表：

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

### 14. BI 图表为空怎么办？

按顺序检查：

1. `hdfs dfs -ls /Car/output` 是否有输出。
2. MySQL `SHOW TABLES;` 是否有结果表。
3. MySQL `SELECT COUNT(*) FROM 表名;` 是否有数据。
4. Datart 数据源测试连接是否成功。
5. View 是否保存并运行成功。
6. Chart 是否选择了正确 View 和字段。

## 五、Python 分析与 Flask 问题

### 15. pandas 在项目中有什么用？

pandas 用于读取 CSV 或 MySQL 结果表，完成字段清洗、时间字段转换、特征构造和模型训练前的数据整理。例如 LightGBM 训练脚本会用 pandas 读取 `nvv2t_md.csv` 和 `dsv13r2.csv`。

### 16. seaborn、matplotlib 在项目中有什么用？

它们用于自定义可视化页面生成图表。Flask 的图表接口读取 MySQL 统计结果后，用 seaborn/matplotlib 生成 PNG 图片，再返回给前端展示。这样可以满足任务书中“使用 Flask、seaborn、matplotlib 技术实现数据可视化功能”的要求。

### 17. Flask 在项目中负责什么？

Flask 负责两件事：

1. 展示自定义可视化页面，例如充电时间分布、每小时 SOC、平均充电速率、性能报告。
2. 提供预测接口，加载 `models/*.pkl` 模型并返回预测结果。

## 六、机器学习预测问题

### 18. 当前实现了几个预测功能？

当前实现了 4 个：

| 预测功能 | 任务类型 | 模型 |
| --- | --- | --- |
| 预测剩余电量 SOC | 回归 | LightGBM Regressor |
| 预测充电时间 | 回归 | LightGBM Regressor |
| 预测充电费用 | 回归 | LightGBM Regressor |
| 预测充电平台 | 分类 | LightGBM Classifier |

### 19. 预测充电费用属于回归还是分类？

预测充电费用是回归任务，因为输出是连续数值。预测充电时间和剩余 SOC 也是回归任务。预测充电平台是分类任务，因为输出是平台类别。

### 20. 四个模型分别用什么数据？

| 模型 | 数据 |
| --- | --- |
| 充电时间、充电费用、充电平台 | `nvv2t_md.csv` |
| 剩余电量 SOC | `dsv13r2.csv` |

### 21. LightGBM 训练流程是什么？

```text
CSV 数据
-> pandas 读取和清洗
-> 构造特征 X 和目标 y
-> 划分训练集和测试集
-> LightGBM 训练
-> 评估 MAE/MSE/R2 或 Accuracy
-> 保存 models/*.pkl
-> Flask 加载模型预测
```

### 22. 当前模型文件有哪些？

```text
models/charge_time_lightgbm.pkl
models/fee_lightgbm.pkl
models/platform_lightgbm.pkl
models/battery_soc_random_forest.pkl
```

### 23. “使用 Hadoop、HDFS、机器学习实现预测功能”怎么理解？

可以这样答辩：

> Hadoop/HDFS 负责保存原始大数据，MapReduce 负责批量统计和特征结果沉淀；Python 机器学习模块读取项目数据或统计结果，使用 pandas 构造特征，并按任务使用随机森林或 LightGBM 训练预测模型；最后通过 Flask 页面和接口提供预测服务。

当前项目中，统计分析链路已经经过 HDFS 和 MapReduce，预测模型训练使用 pandas 读取项目 CSV 数据训练。如果严格要求“模型训练本身也分布式”，可以升级为 Spark MLlib 或 LightGBM on Spark。

## 七、提交与验收问题

### 24. 最终应该提交什么？

建议提交：

1. Hadoop 集群配置截图。
2. HDFS `/Car` 原始数据截图。
3. HDFS `/Car/output` 输出目录截图。
4. YARN MapReduce 任务截图。
5. MySQL 结果表和查询截图。
6. Datart 数据源、View、Chart、Dashboard 截图。
7. Flask 自定义页面截图。
8. 四个预测功能截图。
9. 项目代码。
10. 操作说明文档和答辩说明文档。

### 25. 答辩时如何概括项目？

可以用下面这段话：

> 本项目以新能源充电桩数据为基础，先把 CSV 上传到 HDFS，通过 Java MapReduce 完成分布式统计，输出结果写入 HDFS 并导入 MySQL。Datart 连接 MySQL 生成 BI 看板，完成商业智能数据可视化。另一个自定义页面使用 Flask 实现，读取 MySQL 统计结果，用 seaborn 和 matplotlib 生成图表，并加载随机森林/LightGBM 模型提供剩余电量、充电时间、费用和平台预测功能。

### 26. 如果老师问“你们的创新点是什么”怎么回答？

可以回答：

1. 不只做本地 CSV 图表，而是保留了 HDFS、MapReduce、MySQL、Datart 的完整大数据链路。
2. 同时提供 Datart BI 页面和 Flask 自定义页面，区分低代码 BI 与自定义分析。
3. 自定义页面集成了随机森林和 LightGBM 预测模型，覆盖回归和分类任务。
4. 文档中沉淀了部署步骤、常见问题和答辩口径，便于复现。

### 27. 如果老师问“当前实现和课程资料推荐方案有什么不同”怎么回答？

当前实现与课程资料整体一致，区别在于：

1. 课程资料说 Python 可以读取 CSV 或 HDFS 数据；当前预测训练读取本地项目 CSV，统计图表读取 MySQL 结果表。
2. 课程资料要求至少一个预测任务；当前实现了四个预测任务。
3. 课程资料推荐 BI 看板；当前使用完整 Datart Docker 平台完成。
4. 如果需要进一步严格分布式机器学习，可把 LightGBM 训练升级为 Spark MLlib 或 LightGBM on Spark。

## 八、最终一句话版

```text
HDFS 保存原始数据，MapReduce 计算统计指标，MySQL 保存结果表，Datart 做 BI 看板，pandas 做数据清洗和特征构造，seaborn/matplotlib 做自定义图表，随机森林和 LightGBM 做预测模型，Flask 把图表和预测接口展示出来。
```
