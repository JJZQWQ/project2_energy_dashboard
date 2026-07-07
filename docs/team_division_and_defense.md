# 小组分工与答辩问题准备

本文档用于项目答辩时说明 6 人小组分工，并把老师可能追问的问题提前分配到对应负责人。实际提交时可把“成员一”等占位名称替换为真实姓名。

## 一、项目总体分工

| 成员 | 主要负责模块 | 具体工作 | 主要产出 |
| --- | --- | --- | --- |
| 成员一 | 项目统筹与文档答辩 | 负责整体功能拆解、技术路线说明、部署流程整理、答辩材料汇总 | `docs/project_flow.md`、`docs/two_project_deployment_guide.md`、答辩讲解 |
| 成员二 | 数据集与数据库 | 负责分析 4 个 CSV 数据集字段含义，设计 MySQL 结果表，维护数据导入和表结构 | `sql/schema.sql`、数据集说明、MySQL 表检查 |
| 成员三 | Hadoop 与 MapReduce | 负责 HDFS 数据上传、MapReduce 统计任务开发、16 个统计指标计算、结果直接写入 MySQL | `mapreduce/src/main/java/*.java`、`energy-mr.jar`、`run-mapreduce-to-mysql.sh` |
| 成员四 | Datart BI 看板 | 负责 Datart 部署、数据源连接、View、Chart、Dashboard 配置 | Datart 数据源、View、Chart、Dashboard |
| 成员五 | Flask 自定义可视化 | 负责 Flask 页面、图表接口、seaborn/matplotlib 图表渲染、页面样式优化 | `app.py`、`custom_analysis.py`、`static/*` |
| 成员六 | 机器学习预测 | 负责 pandas 数据清洗、特征构造、随机森林和 LightGBM 模型训练、预测接口调试 | `scripts/train_lightgbm_models.py`、`models/*.pkl`、预测页面 |

## 二、成员一：项目统筹与文档答辩

### 负责内容

- 梳理项目整体目标：新能源充电桩数据分析、可视化和预测。
- 说明两条主线：
  - BI 商业智能可视化：CSV -> HDFS -> MapReduce -> MySQL -> Datart。
  - 自定义可视化和预测：MySQL/CSV -> pandas -> Flask -> 图表和预测接口。
- 整理部署步骤、演示顺序和常见问题。

### 可能被问到的问题

**问题 1：这个项目主要解决什么业务问题？**

回答：项目主要解决充电桩运行状态分析、用户充电行为分析和预测分析三个问题。通过统计电压、电流、温度、SOC、充电次数、充电时长等指标，帮助观察设备状态和用户充电规律；通过机器学习预测剩余电量、充电时间、充电费用和用户平台。

**问题 2：为什么项目分成 Datart 和 Flask 两个页面？**

回答：Datart 适合做 BI 看板，主要展示结构化统计结果；Flask 更灵活，适合做自定义图表和机器学习预测接口。两者分别满足课程要求中的 BI 可视化和自定义可视化/预测功能。

**问题 3：项目最终数据流是什么？**

回答：原始 CSV 上传到 HDFS，MapReduce 从 HDFS 读取并统计，统计结果直接写入 MySQL，Datart 和 Flask 再读取 MySQL 结果表进行展示；预测模型部分使用 pandas 读取 CSV 清洗特征，训练随机森林或 LightGBM 模型，Flask 加载模型提供预测。

## 三、成员二：数据集与数据库

### 负责内容

- 分析 `dsv13r1.csv`、`dsv13r2.csv`、`nvv2t.csv`、`nvv2t_md.csv` 的用途。
- 设计 `energy_project2` 数据库中的统计结果表。
- 检查 MapReduce 直接落库后的表数据是否正常。

### 可能被问到的问题

**问题 1：四个数据集分别用在哪里？**

回答：`dsv13r1.csv` 主要用于 MapReduce 统计电池状态指标；`dsv13r2.csv` 有表头，适合 pandas 读取，用于剩余电量 SOC 预测；`nvv2t_md.csv` 用于充电会话行为统计和预测充电时间、费用、平台；`nvv2t.csv` 作为原始充电行为数据备用。

**问题 2：为什么要把 MapReduce 结果写入 MySQL？**

回答：MapReduce 适合批量统计，但输出结果不方便直接被 BI 工具和 Web 页面读取。MySQL 可以把统计结果结构化保存，Datart 和 Flask 都可以直接通过 SQL 查询这些结果表。

**问题 3：怎么判断数据库结果是正确导入的？**

回答：先执行 `SHOW TABLES;` 检查结果表是否存在，再对关键表执行 `SELECT COUNT(*) FROM 表名;` 检查是否有数据，最后抽查日期、小时、分组字段是否符合业务含义。

## 四、成员三：Hadoop 与 MapReduce

### 负责内容

- 启动 HDFS 和 YARN，上传 CSV 到 `/Car`。
- 开发 16 个 MapReduce 统计任务。
- 将 MapReduce 输出模式升级为直接写入 MySQL。
- 编译并运行 `energy-mr.jar`。

### 可能被问到的问题

**问题 1：MapReduce 在项目中做了什么？**

回答：MapReduce 负责对原始 CSV 做分布式批处理统计。Mapper 抽取业务字段并输出 key/value，Reducer 按 key 聚合，计算平均值、次数、比例、最大值、最小值、变化率等结果。

**问题 2：为什么要设计 key/value？**

回答：MapReduce 的核心就是按 key 分组、按 value 聚合。例如每日充电次数的 key 是日期，value 是 1；每小时 SOC 的 key 是小时，value 是 SOC 值；Reducer 对同一个 key 的 value 进行求和、计数或求平均。

**问题 3：现在还需要手动 `getmerge` 和 `LOAD DATA` 吗？**

回答：主流程不需要了。现在每个 Job 都支持 `--mysql` 参数，Reducer 结果会通过 JDBC 批量写入 MySQL 表。`getmerge` 和 `LOAD DATA` 只作为备用方案保留。

**问题 4：MapReduce 直接写 MySQL 时要注意什么？**

回答：需要在编译 jar 时把 MySQL Connector/J 打进去，还要保证 MySQL 用户允许 Hadoop 节点访问数据库。脚本运行时会先清空对应结果表，再写入最新统计结果，避免重复叠加。

## 五、成员四：Datart BI 看板

### 负责内容

- 使用 Docker 部署 Datart。
- 配置 Datart 元数据库和项目数据源。
- 基于 MySQL 结果表创建 View、Chart 和 Dashboard。
- 调整图表标题、字段、坐标轴和展示效果。

### 可能被问到的问题

**问题 1：Datart 的数据来源是什么？**

回答：Datart 读取的是 MySQL 的 `energy_project2` 数据库结果表，这些表由 MapReduce 统计后直接写入。

**问题 2：Datart、MySQL、MapReduce 三者关系是什么？**

回答：MapReduce 负责计算统计结果，MySQL 负责保存结构化结果，Datart 负责把 MySQL 结果表配置成 View 和图表，最后组成 BI Dashboard。

**问题 3：如果 Datart 图表没有数据怎么办？**

回答：先检查 MySQL 表是否有数据，再检查 Datart 数据源连接是否成功，接着检查 View 是否保存并运行成功，最后检查 Chart 中字段和聚合方式是否选择正确。

## 六、成员五：Flask 自定义可视化

### 负责内容

- 开发 Flask 自定义页面。
- 使用 seaborn/matplotlib 生成自定义图表。
- 读取 MySQL 结果表并返回图表图片。
- 优化页面布局、导航栏、图表标题和坐标轴显示。

### 可能被问到的问题

**问题 1：Flask 页面和 Datart 页面有什么区别？**

回答：Datart 是 BI 工具，适合配置式看板；Flask 是自定义 Web 应用，可以自由调用 Python 分析、绘图和机器学习模型。Datart 偏展示统计结果，Flask 同时展示自定义图表和预测功能。

**问题 2：seaborn 和 matplotlib 在项目中有什么作用？**

回答：它们用于生成 Flask 页面中的自定义图表。后端读取 MySQL 统计结果后，用 seaborn/matplotlib 绘制柱状图、折线图、饼图、热力图等，再返回给前端展示。

**问题 3：为什么有些图表来自 MySQL，有些预测来自 CSV？**

回答：统计图表主要展示 MapReduce 聚合后的结果，所以读取 MySQL；预测模型训练需要原始特征字段，所以使用 pandas 读取 CSV 构造训练数据。

## 七、成员六：机器学习预测

### 负责内容

- 使用 pandas 读取和清洗 CSV 数据。
- 构造训练特征和目标变量。
- 训练剩余 SOC、充电时间、充电费用、充电平台 4 个模型。
- 保存模型并接入 Flask 预测接口。

### 可能被问到的问题

**问题 1：项目中用到了 pandas 吗？**

回答：用到了。pandas 主要用于机器学习训练阶段的数据读取、缺失值处理、类型转换、星期和平台等类别特征编码，以及构造模型输入特征。

**问题 2：四个预测功能分别是什么模型？**

回答：预测剩余电量 SOC 使用随机森林回归；预测充电时间和充电费用使用 LightGBM 回归；预测充电平台使用 LightGBM 分类器。

**问题 3：回归和分类怎么区分？**

回答：预测连续数值是回归，例如 SOC、充电时间、充电费用；预测类别是分类，例如用户更可能使用哪个平台。

**问题 4：为什么改变输入参数后预测结果会变化？**

回答：因为接口会把页面输入参数组成特征向量传入训练好的模型。模型在训练时学习了这些特征和目标值之间的关系，例如充电电量、开始时间、结束时间、星期、平台、设备类型等都会影响预测结果。

## 八、公共答辩问题

### 1. 当前项目和开发手册有什么差异？

当前项目保留了开发手册要求的核心功能，并做了增强：MapReduce 统计任务扩展到 16 个，结果可以直接写入 MySQL；预测模型中 SOC 使用随机森林回归，其他预测任务使用 LightGBM；自定义页面增加了更多图表展示。

### 2. 为什么部分统计用 `dsv13r1.csv`，部分统计用 `nvv2t_md.csv`？

因为两个数据集业务含义不同。`dsv13r1.csv` 是电池状态数据，适合统计电压、电流、温度、SOC；`nvv2t_md.csv` 是充电会话数据，适合统计充电次数、充电时间、充电费用和平台行为。

### 3. 如果老师要求证明使用了分布式计算，怎么展示？

可以展示 HDFS `/Car` 下的原始 CSV，展示 YARN 上 MapReduce 任务运行记录，展示 MapReduce Java 代码中的 Mapper 和 Reducer，再展示 MySQL 结果表中的统计数据。

### 4. 如果老师问“直接写 MySQL 还算 MapReduce 吗”怎么回答？

算。输入、分片、Mapper、Shuffle、Reducer 都仍然由 Hadoop MapReduce 执行，只是最终输出从 HDFS 文件改成了 JDBC 写入 MySQL。计算过程仍然是分布式批处理。

### 5. 如果老师问“预测结果是不是写死的”怎么回答？

不是。预测结果由 Flask 接口加载训练好的模型实时计算，页面输入参数会被转换为模型特征，传入随机森林或 LightGBM 模型得到预测值。

### 6. 如果老师问“如何保证结果表不会重复插入”怎么回答？

直接写 MySQL 的脚本默认每个任务运行前会清空对应结果表，再写入最新统计结果。这样重复运行不会造成数据叠加。如果需要追加数据，可以使用 `--no-truncate` 参数。

## 九、建议答辩顺序

1. 成员一介绍项目背景、整体架构和两条技术链路。
2. 成员二介绍数据集字段、MySQL 表结构和数据来源。
3. 成员三演示 HDFS、YARN、MapReduce 任务和直接写 MySQL。
4. 成员四演示 Datart 数据源、View、Chart 和 Dashboard。
5. 成员五演示 Flask 自定义图表页面。
6. 成员六演示四个机器学习预测功能，并说明模型训练流程。

## 十、每人一句简短介绍

| 成员 | 答辩时可说的话 |
| --- | --- |
| 成员一 | 我主要负责项目整体架构、部署文档和答辩流程整理。 |
| 成员二 | 我主要负责数据集分析、数据库表设计和结果数据检查。 |
| 成员三 | 我主要负责 Hadoop、HDFS、MapReduce 统计任务和直接写入 MySQL。 |
| 成员四 | 我主要负责 Datart BI 看板，包括数据源、View、Chart 和 Dashboard。 |
| 成员五 | 我主要负责 Flask 自定义可视化页面和 seaborn/matplotlib 图表。 |
| 成员六 | 我主要负责 pandas 数据处理、机器学习模型训练和预测接口。 |
