# 文档入口说明

项目二最终部署请先看：

- [两个页面部署操作总指南](two_project_deployment_guide.md)
- [课程资料问题与答辩回答汇总](course_questions_answers.md)

本文保留为项目整体流程说明。

# 项目二正确流程说明

本项目按照任务书和指导书要求，将完整链路组织为：

```text
数据准备 -> HDFS 上传 -> MapReduce 统计 -> MySQL 落库 -> BI 看板 -> Python 分析图 -> 机器学习预测 -> Flask 页面整合 -> 报告和答辩
```

前端页面按项目要求拆成两个独立运行入口：

- BI 商业智能数据可视化：直接使用完整 `datart-master` 项目完成，正式访问地址为 `http://虚拟机IP:8080`。它负责连接 MySQL、创建 View、Chart、Dashboard 和分享页，对应上视频中的 Datart 平台页面。
- 自定义可视化功能：本机 Flask 页面为 `http://127.0.0.1:5056/custom`，兼容入口 `http://127.0.0.1:5056/`，用于展示下视频中的分析图、预测功能和答辩流程。

视频抽帧和对应关系见：`docs/datart_video_process.md`。

最终操作核对清单见：`docs/final_flow_checklist.md`。

## 1. 数据准备

数据来自 `项目2资料/数据集`：

- `dsv13r1.csv`：无表头，适合 MapReduce 批处理。
- `dsv13r2.csv`：有表头，适合 Python 分析电池状态。
- `nvv2t.csv`：充电会话行为数据。
- `nvv2t_md.csv`：机器学习建模数据。

当前实现入口：`scripts/generate_outputs.py`。

## 2. HDFS 上传

指导书要求把四个 CSV 上传到 `/Car`：

```bash
hdfs dfs -mkdir -p /Car
hdfs dfs -put -f dsv13r1.csv /Car/dsv13r1.csv
hdfs dfs -put -f dsv13r2.csv /Car/dsv13r2.csv
hdfs dfs -put -f nvv2t.csv /Car/nvv2t.csv
hdfs dfs -put -f nvv2t_md.csv /Car/nvv2t_md.csv
hdfs dfs -ls /Car
```

当前 Windows 演示环境没有 Hadoop，因此使用本地 CSV 作为等价输入，并在文档中保留 HDFS 命令。

## 3. MapReduce 统计

已按任务书、指导书和演示流程整理为 8 个 MapReduce 统计任务：

- 每小时平均组电压和平均充电电流。
- 最高和最低温度趋势。
- 不同 SOC 状态下平均温度。
- 每日充电次数频率。
- 充电时间分布。
- 每时电池平均 SOC。
- 平均充电速率。
- 性能指标分类报告。

任务设计见：`mapreduce/task_design.md`。

HDFS 输出目录为：

- `/Car/output/voltage_current`
- `/Car/output/temperature_trend`
- `/Car/output/soc_temperature`
- `/Car/output/daily_charge_counts`
- `/Car/output/charge_time_distribution`
- `/Car/output/hourly_soc`
- `/Car/output/average_charge_speed`
- `/Car/output/performance_report`

## 4. MySQL 落库

结果表用于承接 MapReduce 输出并提供 BI 数据源。建表脚本见：

- `sql/schema.sql`

核心表包括：

- `t_voltage_current`
- `t_temperature_trend`
- `t_soc_temperature`
- `t_daily_charge_counts`
- `t_charge_time_distribution`
- `t_hourly_soc`
- `t_average_charge_speed`
- `t_performance_report`

## 5. BI 商业智能数据可视化

BI 商业智能数据可视化不需要在 `project2_energy_dashboard` 里自己重写页面，直接使用完整 `datart-master` 项目完成。正确链路为：

```text
MapReduce 输出结果
-> 导入 MySQL 的 energy_project2
-> 启动 datart-master 后端服务 8080
-> Datart 连接 energy_project2 数据源
-> Datart 创建 View、Chart、Dashboard
-> Datart 分享或发布 Dashboard
```

Datart 正式页面：

```text
http://虚拟机IP:8080
```

BI 页面包括：

- 充电时间与次数频率分析。
- 每时电池平均 SOC 和 SOC 热力图。
- 充电时间分布图分析。
- 平均充电速率图分析。
- 性能指标分类分析报告。

Datart 使用的项目结果表：

- `t_voltage_current`
- `t_temperature_trend`
- `t_soc_temperature`
- `t_daily_charge_counts`
- `t_charge_time_distribution`
- `t_hourly_soc`
- `t_average_charge_speed`
- `t_performance_report`

Datart 中建议按视频命名资源：

- 数据源或目录：`t_enger`
- 图表资源：`enger1` 到 `enger7`，如需单独展示性能报告可增加 `enger8`
- 仪表板：`engerDashboard`
- 分享页：Datart 自动生成的 `shareDashboard` 页面

建议 View 和 Chart 对应关系：

| View | 来源表 | 图表建议 |
| --- | --- | --- |
| `view_voltage_current` | `t_voltage_current` | 折线图：平均组电压、平均充电电流 |
| `view_temperature_trend` | `t_temperature_trend` | 折线图：最高温度、最低温度 |
| `view_soc_temperature` | `t_soc_temperature` | 柱状图：SOC 分段温度 |
| `view_daily_charge_counts` | `t_daily_charge_counts` | 柱状图或折线图：每日充电次数 |
| `view_charge_time_distribution` | `t_charge_time_distribution` | 柱状图或饼图：充电时间分布 |
| `view_hourly_soc` | `t_hourly_soc` | 折线图：每时平均 SOC |
| `view_average_charge_speed` | `t_average_charge_speed` | 折线图：平均充电速率 |
| `view_performance_report` | `t_performance_report` | 饼图或柱状图：性能指标分类 |

本项目中的 `/bi` 页面只作为本机参考/复刻演示，不作为正式 BI 实现提交。

## 6. 自定义可视化分析图

实践任务书要求自定义可视化功能使用 Hadoop、HDFS、数据分析挖掘或机器学习得到分析结果，再通过 Flask、seaborn、matplotlib 做页面可视化。它不是纯粹的“本机 CSV -> Python -> JSON”流程。

正确链路应为：

```text
CSV 上传 HDFS /Car
-> MapReduce/数据分析挖掘/机器学习
-> HDFS 输出或 MySQL 结果表
-> 本机 Flask 读取结果
-> seaborn/matplotlib 生成图表
-> 页面展示
```

当前 `scripts/generate_outputs.py` 使用 Python 标准库完成本机等价演示，并生成 JSON/CSV 输出，包括：

- 每日充电次数。
- 每月充电次数。
- 每小时平均 SOC。
- SOC 热力图。
- 平均充电速率。
- 充电时长分布。

## 7. 机器学习预测

使用 `nvv2t_md.csv` 训练 KNN 回归模型，预测目标为：

```text
chargeTimeHrs
```

使用特征：

```text
kwhTotal, charging_fees, startTime, endTime, weekday, platform, managerVehicle, facilityType
```

页面和接口展示：

- 预测充电时间。
- 预测剩余电量。
- 预测充电费用。
- 预测充电平台选用。

核心预测接口：

```text
POST /api/predict
```

## 8. Flask 页面整合

启动入口：

```bash
python app.py
```

访问地址：

```text
BI 商业智能数据可视化：http://虚拟机IP:8080
自定义可视化功能：http://127.0.0.1:5056/custom
自定义可视化兼容首页：http://127.0.0.1:5056/
```

接口：

- `GET /api/dashboard`
- `POST /api/predict`
- `GET /health`

当前代码安装 Flask 时使用 Flask；未安装 Flask 时自动使用 Python 标准库 HTTP 服务，保证演示可运行。

## 9. 提交对应关系

| 提交要求 | 当前文件 |
| --- | --- |
| 项目源代码 | `app.py`, `scripts/`, `static/` |
| 数据库建表 SQL | `sql/schema.sql` |
| HDFS 上传说明 | `README.md`, `docs/project_flow.md` |
| MapReduce 任务说明 | `mapreduce/task_design.md` |
| BI 商业智能数据可视化 | 完整 `datart-master` 平台，访问 `http://虚拟机IP:8080` |
| Datart BI 管理页 | `datart-master`, `docs/datart_video_process.md` |
| Flask 自定义可视化页面 | `http://127.0.0.1:5056/custom`，兼容入口 `http://127.0.0.1:5056/` |
| 模型训练和评估 | `scripts/generate_outputs.py`, `static/data/dashboard.json` |
