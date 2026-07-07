# 文档入口说明

项目二最终部署请先看：

- [两个页面部署操作总指南](two_project_deployment_guide.md)
- [课程资料问题与答辩回答汇总](course_questions_answers.md)

本文保留为答辩前快速核对清单。

# 项目二最终流程清单

本文档用于答辩前快速核对。项目最终分成两个页面、两条展示链路。

## 1. 两个页面入口

### BI 商业智能数据可视化

正式使用完整 Datart 平台，不在 `project2_energy_dashboard` 中重写。

```text
访问地址：http://masterIP:8080
当前示例：http://192.168.26.130:8080
平台：datart-master / Datart Docker
页面形态：Datart 数据源、View、Chart、Dashboard、分享页
```

### 自定义可视化功能

运行在 Windows 本机。

```text
访问地址：http://127.0.0.1:5056/custom
兼容首页：http://127.0.0.1:5056/
平台：project2_energy_dashboard / Flask
页面形态：自定义前端图表、分析结果、预测功能
```

## 2. BI 商业智能数据可视化流程

```text
项目2资料/数据集/*.csv
-> 上传到 master：/home/hadoop/CarData
-> 上传到 HDFS：/Car
-> MapReduce 分布式统计
-> HDFS 输出：/Car/output/*
-> getmerge 到 master：/tmp/*.csv
-> 导入 MySQL：energy_project2
-> Datart 连接 MySQL
-> 创建 View
-> 创建 Chart
-> 创建 engerDashboard
-> 发布或分享 Dashboard
```

## 3. 8 个 MapReduce 输出

```text
/Car/output/voltage_current
/Car/output/temperature_trend
/Car/output/soc_temperature
/Car/output/daily_charge_counts
/Car/output/charge_time_distribution
/Car/output/hourly_soc
/Car/output/average_charge_speed
/Car/output/performance_report
```

## 4. 8 张 MySQL 结果表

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

## 5. Datart View 和 Chart 对应

| Chart | View | 建议图表 | 主要字段 |
| --- | --- | --- | --- |
| `enger1` | `view_voltage_current` | 折线图 | `record_hour`, `avg_pack_voltage`, `avg_charge_current` |
| `enger2` | `view_temperature_trend` | 折线图 | `record_hour`, `max_temperature`, `min_temperature` |
| `enger3` | `view_soc_temperature` | 柱状图 | `soc_segment`, `avg_max_temperature`, `avg_min_temperature` |
| `enger4` | `view_daily_charge_counts` | 柱状图或折线图 | `charge_date`, `charge_count` |
| `enger5` | `view_charge_time_distribution` | 柱状图或饼图 | `charge_time_range`, `charge_count`, `ratio_percent` |
| `enger6` | `view_hourly_soc` | 折线图 | `record_hour`, `avg_soc` |
| `enger7` | `view_average_charge_speed` | 折线图 | `start_hour`, `avg_charge_speed` |
| 可选 `enger8` | `view_performance_report` | 饼图或柱状图 | `category`, `record_count` |

## 6. Datart 数据源配置

Datart 容器使用 `--network host` 时：

```text
类型：JDBC
数据库类型：MYSQL
连接地址：jdbc:mysql://127.0.0.1:3306/energy_project2?useUnicode=true&characterEncoding=utf8&serverTimezone=Asia/Shanghai&useSSL=false&allowPublicKeyRetrieval=true
用户：energy
密码：123456
驱动类：com.mysql.cj.jdbc.Driver
```

`allowPublicKeyRetrieval=true` 用于解决 MySQL 8 常见错误：

```text
Public Key Retrieval is not allowed
```

## 7. 自定义可视化功能流程

```text
Hadoop/HDFS/MapReduce/机器学习分析结果
-> 本机 project2_energy_dashboard
-> Flask 路由
-> Python 分析接口 /api/custom/*
-> seaborn/matplotlib 生成图表 /api/custom/*/chart
-> 自定义可视化页面
-> 预测接口 /api/custom/predict/*
```

说明：

```text
scripts/generate_outputs.py 只是没有 Hadoop 环境时的本机等价演示。
正式说明时应表述为：本机 Flask 页面读取分布式计算或机器学习结果并完成可视化展示。
```

任务书功能与 Python 接口对应：

| 功能 | Python 接口 |
| --- | --- |
| 充电时间与次数频率分析 | `GET /api/custom/frequency` |
| 每时电池平均 SOC | `GET /api/custom/hourly_soc` |
| 充电时间分布图分析 | `GET /api/custom/distribution` |
| 平均充电速率图分析 | `GET /api/custom/rate` |
| 性能指标分类分析报告 | `GET /api/custom/performance` |
| 统计预测剩余电量 | `POST /api/custom/predict/remaining_soc` |
| 预测充电时间 | `POST /api/custom/predict/charge_time` |
| 预测的充电费用 | `POST /api/custom/predict/fee` |
| 预测充电平台 | `POST /api/custom/predict/platform` |

## 8. 答辩截图清单

- HDFS `/Car` 下 4 个 CSV。
- HDFS `/Car/output` 下 8 个输出目录。
- YARN `8088` 中 MapReduce 任务成功记录。
- MySQL `energy_project2` 中 8 张结果表和 `SELECT COUNT(*)`。
- Datart `8080` 数据源测试成功。
- Datart 8 个 View。
- Datart Chart 列表。
- `engerDashboard` 仪表板页面。
- Dashboard 发布或分享页面。
- Windows 本机 `5056/custom` 自定义可视化页面。
