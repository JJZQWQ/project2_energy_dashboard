# 文档入口说明

项目二最终部署请先看：

- [两个页面部署操作总指南](two_project_deployment_guide.md)
- [课程资料问题与答辩回答汇总](course_questions_answers.md)
- [小组分工与答辩问题准备](team_division_and_defense.md)

本文保留为四个机器学习预测功能的专项说明。

# 四个机器学习预测功能实现说明

## 1. 数据来源

当前预测模块使用项目资料中的真实 CSV 数据训练模型：

```text
项目2资料/数据集/nvv2t_md.csv
-> 预测充电时间
-> 预测充电费用
-> 预测充电平台

项目2资料/数据集/dsv13r2.csv
-> 预测剩余电量 SOC
```

说明：

- `nvv2t_md.csv` 是充电会话建模数据，包含 `kwhTotal`、`charging_fees`、`chargeTimeHrs`、`weekday`、`platform` 等字段。
- `dsv13r2.csv` 是带表头的电池状态数据，包含 `soc`、电压、电流、温度、可用能量等字段。
- Hadoop/HDFS/MapReduce 仍用于 BI 统计链路；Python 机器学习链路按资料要求使用适合建模的数据文件完成训练。

## 2. 训练流程

```text
CSV 数据
-> pandas 读取和清洗
-> 构造特征 X 和预测目标 y
-> 按任务选择随机森林或 LightGBM 训练模型
-> 保存到 models/*.pkl
-> Flask 接口加载模型并预测
```

训练命令：

```bash
cd project2_energy_dashboard
D:\anaconda3\python.exe -m pip install -r requirements.txt
D:\anaconda3\python.exe scripts\train_lightgbm_models.py
```

## 3. 生成的模型文件

```text
models/charge_time_lightgbm.pkl
models/fee_lightgbm.pkl
models/platform_lightgbm.pkl
models/battery_soc_random_forest.pkl
```

## 4. 模型与接口对应关系

| 功能 | 当前实现模型 | 接口 | 与开发手册推荐的关系 |
| --- | --- | --- | --- |
| 预测充电时间 | LightGBM Regressor | `POST /api/custom/predict/charge_time` | 手册推荐线性回归/随机森林；当前用 LightGBM，属于更强的回归模型 |
| 预测剩余电量 SOC | RandomForestRegressor | `POST /api/custom/predict/remaining_soc` | 与手册“随机森林回归”一致 |
| 预测充电费用 | LightGBM Regressor | `POST /api/custom/predict/fee` | 与手册推荐的 LightGBM 一致 |
| 预测充电平台 | LightGBM Classifier | `POST /api/custom/predict/platform` | 手册推荐随机森林分类；当前用 LightGBM 分类器 |

## 5. 当前训练结果

```text
charge_time: MAE 0.2735, MSE 0.1460, R2 0.8915
fee: MAE 0.0649, MSE 0.0265, R2 0.8879
platform: accuracy 0.8837
remaining_soc: 当前接口运行时使用 dsv13r2.csv 训练/加载 RandomForestRegressor
```

## 6. Flask 运行

```bash
cd project2_energy_dashboard
D:\anaconda3\python.exe app.py
```

访问：

```text
http://127.0.0.1:5056/custom
```

页面中的四个预测功能会调用上述 Flask 接口，后端加载 `models/*.pkl` 完成预测。
