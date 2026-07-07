# 新能源充电桩大数据项目二实现

这是项目二的可运行实现，前端界面参考项目演示视频效果：深灰左侧导航、金色顶部横幅、白色报表展示区和图表/预测表单页面。项目使用真实 CSV 数据生成统计结果、BI 看板数据和充电时间预测结果。

项目现在分为两个独立运行入口：

- BI 商业智能数据可视化：正式 Datart 平台为 `http://虚拟机IP:8080`，Datart 前端开发页为 `http://虚拟机IP:3007`，本项目复刻演示入口为 `http://127.0.0.1:5056/bi`。
- 自定义可视化功能：`http://127.0.0.1:5056/custom`，兼容入口 `http://127.0.0.1:5056/`，按资料视频 `自定义可视化功能演示 （下）.mp4` 在本机运行。

## 已完成内容

- 8 个 MapReduce/本机等价统计任务：电压电流、温度趋势、SOC 分段温度、充电次数、充电时间分布、每时 SOC、平均充电速率、性能指标分类。
- 8 张 MySQL 结果表设计：见 `sql/schema.sql`。
- BI 可视化看板：电压电流、温度、SOC 分段温度、充电次数、充电时长分布等。
- 自定义可视化：已提供 Python 后端接口，按任务书对应充电次数频率、每时 SOC、充电时间分布、平均充电速率、性能指标分类报告。
- 机器学习/预测：提供预测剩余电量、预测充电时间、预测充电费用、预测充电平台选用 4 类 Python 后端接口。
- Datart 风格 BI 页面：资源树 `t_enger`、`enger1` 到 `enger7`、`engerDashboard`、分享链接列表和分享页。
- Web 展示与预测接口：`GET /api/dashboard`、`POST /api/predict`。

## 按任务书执行流程

本项目不是只做页面，而是按指导书推荐顺序组织代码和演示：

```text
1. 数据准备
2. HDFS 上传
3. MapReduce 统计
4. MySQL 落库
5. BI 看板
6. Python 分析图
7. 机器学习预测
8. Flask 页面整合
9. 报告和答辩准备
```

完整流程说明见 `docs/project_flow.md`。首页也已经加入“项目实施流程”和“最小可行版本验收点”，便于按视频演示效果讲解。

Ubuntu 虚拟机部署、HDFS/MapReduce/MySQL/Datart 操作步骤，以及本机自定义可视化运行清单见：

```text
docs/ubuntu_operation_guide_checklist.md
```

## 运行方式

先生成本机等价演示数据：

```bash
python scripts/generate_outputs.py
```

启动 Web：

```bash
python app.py
```

访问：

```text
BI 商业智能数据可视化：http://127.0.0.1:5056/bi
自定义可视化功能：http://127.0.0.1:5056/custom
自定义可视化兼容首页：http://127.0.0.1:5056/
Datart 正式平台：http://虚拟机IP:8080
Datart 前端开发页：http://虚拟机IP:3007
```

Datart 原生前端单独启动：

```bash
cd ../datart-master/frontend
npm run start:project2
```

自定义可视化单独启动：

```bash
cd ../project2_energy_dashboard
python app.py
```

当前分端口关系：

```text
BI 正式平台：虚拟机 8080
BI 前端开发：虚拟机 3007
本机项目页面：127.0.0.1:5056，其中 /bi 是 BI 复刻页，/custom 是自定义可视化页
```

当前代码安装 Flask 后会使用 Flask 启动；没有 Flask 时会自动使用 Python 标准库 HTTP 服务，基础页面和 JSON 接口仍可演示。Python 图表接口需要 `matplotlib` 和 `seaborn`。

说明：任务书中的自定义可视化功能不是完全由本机 CSV 直接完成。严格流程应是 Hadoop/HDFS 完成数据分析挖掘或机器学习，本机 Flask 页面读取这些结果，再用 seaborn/matplotlib 做可视化呈现。`scripts/generate_outputs.py` 是没有 Hadoop 环境时的本机等价演示。

## 预测接口示例

```bash
curl -X POST http://127.0.0.1:5056/api/predict \
  -H "Content-Type: application/json" \
  -d "{\"kwhTotal\":8.5,\"charging_fees\":0.8,\"startTime\":15,\"endTime\":17,\"weekday\":\"Tue\",\"platform\":\"android\",\"managerVehicle\":0,\"facilityType\":3}"
```

返回字段中 `prediction` 表示预测充电时长，单位为小时。

## 自定义可视化 Python 接口

分析类接口：

```text
GET /api/custom/frequency
GET /api/custom/hourly_soc
GET /api/custom/distribution
GET /api/custom/rate
GET /api/custom/performance
```

Python 生成图表：

```text
GET /api/custom/frequency/chart
GET /api/custom/hourly_soc/chart
GET /api/custom/distribution/chart
GET /api/custom/rate/chart
GET /api/custom/performance/chart
```

预测类接口：

```text
POST /api/custom/predict/remaining_soc
POST /api/custom/predict/charge_time
POST /api/custom/predict/fee
POST /api/custom/predict/platform
```

LightGBM 四个预测模型的训练和接口说明见：

```text
docs/lightgbm_prediction_flow.md
```

## 目录说明

- `app.py`：Web 服务入口，兼容 Flask 和标准库 fallback。
- `scripts/generate_outputs.py`：读取 CSV、生成统计结果、训练预测模型并输出 JSON/CSV。
- `static/`：前端页面、样式、图表逻辑和生成的数据文件。
- `static/datart.html`、`static/datart.css`、`static/datart.js`：Datart 风格 BI 管理页和分享页。
- `static/assets/energy-banner.jpg`：首页能源横幅图。
- `sql/schema.sql`：MySQL 结果表建表脚本。
- `mapreduce/task_design.md`：MapReduce key/value 和 Reducer 统计设计。
- `docs/project_flow.md`：任务书、指导书、视频演示效果与代码实现的对应关系。
- `docs/datart_video_process.md`：Datart 演示视频抽帧过程与页面对应关系。
- `outputs/`：脚本运行后生成的 CSV 统计结果。

## HDFS 上传命令

```bash
hdfs dfs -mkdir -p /Car
hdfs dfs -put -f ../项目2资料/数据集/dsv13r1.csv /Car/dsv13r1.csv
hdfs dfs -put -f ../项目2资料/数据集/dsv13r2.csv /Car/dsv13r2.csv
hdfs dfs -put -f ../项目2资料/数据集/nvv2t.csv /Car/nvv2t.csv
hdfs dfs -put -f ../项目2资料/数据集/nvv2t_md.csv /Car/nvv2t_md.csv
hdfs dfs -ls /Car
```
