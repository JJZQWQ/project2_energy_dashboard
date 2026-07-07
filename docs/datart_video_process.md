# Datart 演示视频页面过程

本页记录 `项目2资料/项目功能演示/BI商业智能数据可视化 项目演示(上).mp4` 的关键过程，以及当前代码中的对应实现。

## 1. 资源目录与打开仪表板

视频先进入 Datart 可视化模块，左侧有模块图标栏，中间资源目录显示 `t_enger` 文件夹，内部包含 `enger1` 到 `enger7` 和 `engerDashboard`。当前实现对应：

- 页面入口：`/datart`
- 文件：`static/datart.html`, `static/datart.css`, `static/datart.js`
- 截图：`docs/datart_video_steps/01_resource_tree.jpg`

## 2. engerDashboard 仪表板内容

打开 `engerDashboard` 后，主区域显示白色看板画布，上方是东软教育横幅，下方为柱状图、环图、饼图、面积图等 BI 组件。当前实现使用 `GET /api/dashboard` 返回的真实 CSV 统计结果绘制图表。

- 当前页面：`/datart`
- 主要函数：`renderDashboard()`
- 截图：`docs/datart_video_steps/02_dashboard_canvas.jpg`

## 3. 分享链接弹窗

视频点击更多/分享后出现“分享链接列表”弹窗，包含短链接、类型、过期时间、复制链接、操作、删除、取消、确定等按钮。当前实现已做成可交互弹窗：

- 点击右上角 `⋮` 打开分享弹窗。
- 点击“添加链接”生成新分享链接。
- 点击“复制链接”显示“复制成功”提示。
- 点击“操作”打开分享页。
- 截图：`docs/datart_video_steps/03_share_modal.jpg`

## 4. 分享后的独立看板页

视频中分享链接打开后进入 `/shareDashboard/...` 页面，页面不再显示 Datart 资源目录，只显示仪表板内容和右上角更多按钮。当前实现对应：

```text
/shareDashboard/f682a7ed3b744fc5a8ee5307a28a6275?type=NONE
```

- 主要逻辑：`isSharePage()` 判断分享页路径。
- 截图：`docs/datart_video_steps/04_share_page.jpg`

## 5. 页面入口汇总

```text
http://127.0.0.1:5056/
http://127.0.0.1:5056/datart
http://127.0.0.1:5056/shareDashboard/f682a7ed3b744fc5a8ee5307a28a6275?type=NONE
```
