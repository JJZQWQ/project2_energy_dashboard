# MapReduce 统计任务设计

本项目使用 `dsv13r1.csv` 和 `nvv2t_md.csv` 作为 MapReduce 输入文件。`dsv13r1.csv` 实际数据第一列是序号，第二列才是 `record_time`，因此 Java 代码按如下下标解析：`record_time` 为第 2 列，`soc` 为第 3 列，`pack_voltage` 为第 4 列，`charge_current` 为第 5 列，`max_cell_voltage` 为第 6 列，`min_cell_voltage` 为第 7 列，`max_temperature` 为第 8 列，`min_temperature` 为第 9 列，`available_energy` 为第 10 列，`available_capacity` 为第 11 列。代码同时兼容真正以 `record_time` 开头的无序号行。

## 任务一：每小时平均组电压和平均充电电流

- 业务问题：观察不同小时段电压和充电电流是否稳定。
- 输入文件：`/Car/dsv13r1.csv`
- Mapper key：`record_time` 截取到小时，例如 `2019-07-26 11:00`
- Mapper value：`pack_voltage, abs(charge_current)`
- Reducer 统计：分别累加电压和电流，并除以记录数。
- HDFS 输出：`/Car/output/voltage_current`
- MySQL 表：`t_voltage_current`
- BI 图表：双折线图。

## 任务二：最高和最低温度趋势

- 业务问题：观察充电过程中电池温度变化和安全风险。
- 输入文件：`/Car/dsv13r1.csv`
- Mapper key：`record_time` 截取到小时。
- Mapper value：`max_temperature, min_temperature`
- Reducer 统计：同一小时内取最高温度最大值、最低温度最小值。
- HDFS 输出：`/Car/output/temperature_trend`
- MySQL 表：`t_temperature_trend`
- BI 图表：双折线图。

## 任务三：不同 SOC 状态下平均温度

- 业务问题：比较不同剩余电量区间下电池温度差异。
- 输入文件：`/Car/dsv13r1.csv`
- Mapper key：SOC 分段，包含 `0-20%`、`20-40%`、`40-60%`、`60-80%`、`80-100%`。
- Mapper value：`max_temperature, min_temperature`
- Reducer 统计：分段求平均最高温度和平均最低温度。
- HDFS 输出：`/Car/output/soc_temperature`
- MySQL 表：`t_soc_temperature`
- BI 图表：分组柱状图。

## 任务四：每日充电次数频率

- 业务问题：统计每天发生多少次充电，用于充电时间与次数频率分析。
- 输入文件：`/Car/nvv2t_md.csv`
- Mapper key：`created` 截取日期，例如 `2014-11-18`
- Mapper value：`1`
- Reducer 统计：按日期累加充电次数。
- HDFS 输出：`/Car/output/daily_charge_counts`
- MySQL 表：`t_daily_charge_counts`
- 可视化图表：充电次数折线图或柱状图。

## 任务五：充电时间分布

- 业务问题：统计充电时长集中在哪些区间。
- 输入文件：`/Car/nvv2t_md.csv`
- Mapper key：`chargeTimeHrs` 分段，包含 `0-0.5h`、`0.5-1h`、`1-2h`、`2-4h`、`4-8h`、`8h+`。
- Mapper value：`1`
- Reducer 统计：统计每个区间数量和占比。
- HDFS 输出：`/Car/output/charge_time_distribution`
- MySQL 表：`t_charge_time_distribution`
- 可视化图表：充电时间分布柱状图或饼图。

## 任务六：每时电池平均 SOC

- 业务问题：观察一天中不同时段的平均剩余电量变化。
- 输入文件：`/Car/dsv13r1.csv`
- Mapper key：`record_time` 中的小时，取值 `00` 到 `23`
- Mapper value：`soc`
- Reducer 统计：按小时求平均 SOC 和记录数。
- HDFS 输出：`/Car/output/hourly_soc`
- 可视化图表：每时平均 SOC 折线图。

## 任务七：平均充电速率

- 业务问题：观察一天中不同时段的平均充电速度。
- 输入文件：`/Car/nvv2t_md.csv`
- Mapper key：`startTime` 开始充电小时，取值 `00` 到 `23`
- Mapper value：`kwhTotal / chargeTimeHrs`
- Reducer 统计：按开始小时求平均充电速率和记录数。
- HDFS 输出：`/Car/output/average_charge_speed`
- 可视化图表：平均充电速率折线图。

## 任务八：性能指标分类报告

- 业务问题：按温度、电压、电流阈值对车辆/电池状态做分类汇总。
- 输入文件：`/Car/dsv13r1.csv`
- Mapper key：`normal`、`low_soc_watch`、`temperature_risk`、`voltage_risk`、`current_risk`
- Mapper value：`1`
- Reducer 统计：按分类累加数量。
- HDFS 输出：`/Car/output/performance_report`
- 可视化图表：性能分类报告或饼图。

## 任务九：最高/最低单体电压

- 业务问题：补齐开发手册中“电池单体电压”统计，观察单体电压是否稳定。
- 输入文件：`/Car/dsv13r1.csv`
- Mapper key：`record_time` 截取到小时。
- Mapper value：`max_cell_voltage, min_cell_voltage`
- Reducer 统计：按小时求平均最高单体电压、平均最低单体电压和记录数。
- HDFS 输出：`/Car/output/cell_voltage`
- MySQL 表：`t_cell_voltage`

## 任务十：时点能量与容量

- 业务问题：补齐开发手册中“可用能量、可用容量”统计。
- 输入文件：`/Car/dsv13r1.csv`
- Mapper key：`record_time` 截取到小时。
- Mapper value：`available_energy, available_capacity`
- Reducer 统计：按小时汇总可用能量、可用容量和记录数。
- HDFS 输出：`/Car/output/energy_capacity`
- MySQL 表：`t_energy_capacity`

## 任务十一：充电电流平均值与最大值

- 业务问题：补齐开发手册中“充电电流值”统计。
- 输入文件：`/Car/dsv13r1.csv`
- Mapper key：`record_time` 截取到小时。
- Mapper value：`abs(charge_current)`
- Reducer 统计：按小时计算平均充电电流、最大充电电流和记录数。
- HDFS 输出：`/Car/output/charge_current_stats`
- MySQL 表：`t_charge_current_stats`

## 任务十二：组电压和充电电流变化量

- 业务问题：补齐开发手册中“组电压变化率”统计，用小时内首末记录近似变化趋势。
- 输入文件：`/Car/dsv13r1.csv`
- Mapper key：`record_time` 截取到小时。
- Mapper value：`record_time, pack_voltage, abs(charge_current)`
- Reducer 统计：找到同一小时内最早和最晚记录，计算组电压变化量和电流变化量。
- HDFS 输出：`/Car/output/voltage_current_change_rate`
- MySQL 表：`t_voltage_current_change_rate`

## 任务十三：SOC 分段温度均值与方差

- 业务问题：补齐开发手册中“电池状态平均值与方差”统计。
- 输入文件：`/Car/dsv13r1.csv`
- Mapper key：SOC 分段。
- Mapper value：`max_temperature, min_temperature`
- Reducer 统计：计算平均最高温度、平均最低温度、最高温度方差、最低温度方差和记录数。
- HDFS 输出：`/Car/output/soc_temperature_variance`
- MySQL 表：`t_soc_temperature_variance`

## 任务十四：SOC 充电速率

- 业务问题：补齐开发手册中“计算充电速度”按 SOC 变化率统计的口径。
- 输入文件：`/Car/dsv13r1.csv`
- Mapper key：`record_time` 中的小时，取值 `00` 到 `23`。
- Mapper value：`record_time, soc`，只保留原始 `charge_current < 0` 的充电事件。
- Reducer 统计：同一小时内用最早和最晚 SOC 计算平均 SOC/min 变化率。
- HDFS 输出：`/Car/output/soc_charge_rate`
- MySQL 表：`t_soc_charge_rate`

## 任务十五：每周充电次数

- 业务问题：补齐开发手册中“日周月充电次数”的周维度。
- 输入文件：`/Car/nvv2t_md.csv`
- Mapper key：`created` 转换为 `YYYY-Www`。
- Mapper value：`1`
- Reducer 统计：按周累加充电会话次数。
- HDFS 输出：`/Car/output/weekly_charge_counts`
- MySQL 表：`t_weekly_charge_counts`

## 任务十六：每月充电次数

- 业务问题：补齐开发手册中“日周月充电次数”的月维度。
- 输入文件：`/Car/nvv2t_md.csv`
- Mapper key：`created` 截取月份，例如 `2014-11`。
- Mapper value：`1`
- Reducer 统计：按月累加充电会话次数。
- HDFS 输出：`/Car/output/monthly_charge_counts`
- MySQL 表：`t_monthly_charge_counts`

## 本地等价验证

当前目录的 `scripts/generate_outputs.py` 用 Python 标准库实现了与部分 MapReduce 任务等价的批处理统计，并将结果输出到：

- `outputs/voltage_current.csv`
- `outputs/temperature.csv`
- `outputs/soc_temperature.csv`
- `outputs/cell_voltage.csv`
- `outputs/energy_capacity.csv`
- `outputs/charge_current_stats.csv`
- `outputs/voltage_current_change_rate.csv`
- `outputs/soc_temperature_variance.csv`
- `outputs/soc_charge_rate.csv`
- `outputs/weekly_charge_counts.csv`
- `outputs/monthly_charge_counts.csv`

在没有 Hadoop 环境的机器上，可先使用该脚本验证字段解析、聚合口径和 BI 展示数据是否正确。
