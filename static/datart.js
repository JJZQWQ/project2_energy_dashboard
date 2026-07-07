const chartColors = {
  blue: "#2f92ee",
  pale: "#dcecff",
  red: "#f26f5e",
  pink: "#ffd9d9",
  purple: "#7b20dc",
  green: "#2fb95d",
  amber: "#c99118",
  gray: "#7a8491",
};

const resourceTitles = {
  engerDashboard: ["engerDashboard", "BI 商业智能数据可视化"],
  enger1: ["enger1", "平均组电压与充电电流"],
  enger2: ["enger2", "最高/最低温度趋势"],
  enger3: ["enger3", "充电时间分布图分析"],
  enger4: ["enger4", "SOC 分段温度分析"],
  enger5: ["enger5", "每日充电次数频率"],
  enger6: ["enger6", "平均充电速率图分析"],
  enger7: ["enger7", "充电平台使用频率"],
  ed: ["ed[未发布]", "待发布资源"],
};

const openResources = ["enger6", "enger5", "engerDashboard", "enger7", "ed"];
let dashboardData = null;
let activeResource = "engerDashboard";
let shareLinks = [
  {
    url: `${location.origin}/shareDashboard/f682a7ed3b744fc5a8ee5307a28a6275?type=NONE`,
    type: "无",
    expireAt: "2026-12-07 22:23:02",
  },
];

function isSharePage() {
  return location.pathname.startsWith("/shareDashboard/");
}

async function loadData() {
  const response = await fetch("/api/dashboard");
  if (!response.ok) throw new Error("dashboard data load failed");
  return response.json();
}

function fmt(value, digits = 2) {
  return Number(value || 0).toLocaleString("zh-CN", { maximumFractionDigits: digits });
}

function showToast(message) {
  const toast = document.getElementById("toast");
  toast.textContent = message;
  toast.hidden = false;
  window.clearTimeout(showToast.timer);
  showToast.timer = window.setTimeout(() => {
    toast.hidden = true;
  }, 1800);
}

function svgEl(name, attrs = {}) {
  const el = document.createElementNS("http://www.w3.org/2000/svg", name);
  Object.entries(attrs).forEach(([key, value]) => el.setAttribute(key, value));
  return el;
}

function clearChart(targetId) {
  const target = document.getElementById(targetId);
  if (!target) return null;
  target.innerHTML = "";
  const width = Math.max(target.clientWidth, 360);
  const height = Math.max(target.clientHeight, 260);
  const svg = svgEl("svg", { viewBox: `0 0 ${width} ${height}` });
  target.appendChild(svg);
  return { target, svg, width, height };
}

function addText(svg, text, x, y, attrs = {}) {
  const el = svgEl("text", {
    x,
    y,
    fill: attrs.fill || "#657181",
    "font-size": attrs.size || 12,
    "font-weight": attrs.weight || 400,
    "text-anchor": attrs.anchor || "middle",
  });
  el.textContent = text;
  svg.appendChild(el);
}

function drawAxes(svg, width, height, margin, ticks = 5) {
  for (let i = 0; i <= ticks; i += 1) {
    const y = margin.top + ((height - margin.top - margin.bottom) * i) / ticks;
    svg.appendChild(svgEl("line", { x1: margin.left, y1: y, x2: width - margin.right, y2: y, class: "grid-line" }));
  }
  svg.appendChild(svgEl("line", { x1: margin.left, y1: height - margin.bottom, x2: width - margin.right, y2: height - margin.bottom, class: "axis" }));
}

function chartTitle(title, note) {
  return `<div class="widget-title"><h2>${title}</h2><span>${note}</span></div>`;
}

function valueExtent(data, series) {
  const values = data.flatMap((row) => series.map((item) => Number(row[item.key])));
  const min = Math.min(...values);
  const max = Math.max(...values);
  if (min === max) return [min - 1, max + 1];
  const pad = (max - min) * 0.12;
  return [Math.min(0, min - pad), max + pad];
}

function lineChart(targetId, data, xKey, series) {
  const ctx = clearChart(targetId);
  if (!ctx || !data.length) return;
  const { svg, width, height } = ctx;
  const margin = { top: 26, right: 26, bottom: 42, left: 54 };
  drawAxes(svg, width, height, margin);
  const [minY, maxY] = valueExtent(data, series);
  const plotW = width - margin.left - margin.right;
  const plotH = height - margin.top - margin.bottom;
  const x = (i) => margin.left + (data.length === 1 ? plotW / 2 : (plotW * i) / (data.length - 1));
  const y = (value) => margin.top + plotH - ((Number(value) - minY) / (maxY - minY)) * plotH;
  const labelStep = Math.max(1, Math.ceil(data.length / 5));

  data.forEach((row, i) => {
    if (i % labelStep === 0 || i === data.length - 1) addText(svg, String(row[xKey]).slice(-5), x(i), height - 14);
  });

  series.forEach((item, seriesIndex) => {
    const points = data.map((row, i) => `${x(i)},${y(row[item.key])}`).join(" ");
    svg.appendChild(svgEl("polyline", { points, fill: "none", stroke: item.color, "stroke-width": 2.2, "stroke-linejoin": "round", "stroke-linecap": "round" }));
    data.forEach((row, i) => {
      if (i % Math.max(1, Math.ceil(data.length / 18)) === 0 || i === data.length - 1) {
        const dot = svgEl("circle", { cx: x(i), cy: y(row[item.key]), r: 2.6, fill: item.color });
        dot.appendChild(svgEl("title"));
        dot.querySelector("title").textContent = `${row[xKey]} ${item.label}: ${fmt(row[item.key])}`;
        svg.appendChild(dot);
      }
    });
    svg.appendChild(svgEl("rect", { x: width - 132, y: 18 + seriesIndex * 22, width: 16, height: 10, fill: item.color, rx: 2 }));
    addText(svg, item.label, width - 108, 27 + seriesIndex * 22, { anchor: "start", size: 11 });
  });
}

function groupedBarChart(targetId, data, xKey, positiveKey, negativeKey) {
  const ctx = clearChart(targetId);
  if (!ctx) return;
  const { svg, width, height } = ctx;
  const margin = { top: 28, right: 24, bottom: 42, left: 54 };
  drawAxes(svg, width, height, margin);
  const plotW = width - margin.left - margin.right;
  const plotH = height - margin.top - margin.bottom;
  const minY = Math.min(0, ...data.map((d) => Number(d[negativeKey])));
  const maxY = Math.max(...data.map((d) => Number(d[positiveKey])));
  const y = (value) => margin.top + plotH - ((value - minY) / (maxY - minY)) * plotH;
  const zeroY = y(0);
  const groupW = plotW / data.length;
  const barW = Math.max(18, groupW * 0.22);

  data.forEach((row, i) => {
    const center = margin.left + i * groupW + groupW / 2;
    const pos = Number(row[positiveKey]);
    const neg = Number(row[negativeKey]);
    svg.appendChild(svgEl("rect", { x: center - barW - 2, y: y(pos), width: barW, height: zeroY - y(pos), fill: chartColors.blue }));
    svg.appendChild(svgEl("rect", { x: center + 2, y: zeroY, width: barW, height: y(neg) - zeroY, fill: chartColors.pale }));
    addText(svg, fmt(pos, 1), center - barW / 2 - 2, y(pos) - 8, { size: 11 });
    addText(svg, fmt(Math.abs(neg), 1), center + barW / 2 + 2, y(neg) + 16, { size: 11 });
    addText(svg, String(row[xKey]).slice(-5), center, height - 14);
  });
  svg.appendChild(svgEl("rect", { x: width - 94, y: 18, width: 18, height: 14, fill: chartColors.blue, rx: 3 }));
  addText(svg, "pack_voltage", width - 68, 30, { anchor: "start", size: 11 });
  svg.appendChild(svgEl("rect", { x: width - 94, y: 42, width: 18, height: 14, fill: chartColors.pale, rx: 3 }));
  addText(svg, "charge_current", width - 68, 54, { anchor: "start", size: 11 });
}

function donutChart(targetId, data) {
  const ctx = clearChart(targetId);
  if (!ctx) return;
  const { svg, width, height } = ctx;
  const rows = data.slice(0, 5);
  const cx = width / 2;
  const cy = height / 2 + 6;
  const r = Math.min(width, height) * 0.28;
  const stroke = Math.max(24, r * 0.32);
  const total = rows.reduce((sum, row) => sum + row.count, 0) || 1;
  const circumference = 2 * Math.PI * r;
  let offset = 0;
  const colors = [chartColors.blue, chartColors.green, chartColors.red, chartColors.purple, chartColors.amber];

  rows.forEach((row, i) => {
    const value = row.count / total;
    const circle = svgEl("circle", {
      cx,
      cy,
      r,
      fill: "none",
      stroke: colors[i],
      "stroke-width": stroke,
      "stroke-dasharray": `${circumference * value} ${circumference}`,
      "stroke-dashoffset": -offset,
      transform: `rotate(-90 ${cx} ${cy})`,
    });
    circle.appendChild(svgEl("title"));
    circle.querySelector("title").textContent = `${row.segment}: ${row.count}`;
    svg.appendChild(circle);
    offset += circumference * value;
  });
  addText(svg, "SOC", cx, cy - 4, { size: 22, weight: 700, fill: "#253244" });
  addText(svg, "温度分段", cx, cy + 18, { size: 12 });

  rows.forEach((row, i) => {
    const y = 34 + i * 22;
    svg.appendChild(svgEl("rect", { x: width - 112, y, width: 16, height: 12, fill: colors[i], rx: 3 }));
    addText(svg, row.segment, width - 88, y + 11, { anchor: "start", size: 11 });
  });
}

function pieChart(targetId, data) {
  const ctx = clearChart(targetId);
  if (!ctx) return;
  const { svg, width, height } = ctx;
  const cx = width / 2 - 10;
  const cy = height / 2 + 12;
  const r = Math.min(width, height) * 0.28;
  const colors = [chartColors.blue, chartColors.pale, chartColors.red, chartColors.pink, chartColors.purple, chartColors.green];
  const values = data.slice(0, 6).map((d) => Math.max(1, d.count));
  const labels = data.slice(0, 6).map((d) => String(d.range || d.hour || d.platform));
  const total = values.reduce((a, b) => a + b, 0);
  let angle = -90;

  values.forEach((value, i) => {
    const slice = (value / total) * 360;
    const start = (angle * Math.PI) / 180;
    const end = ((angle + slice) * Math.PI) / 180;
    const large = slice > 180 ? 1 : 0;
    const x1 = cx + r * Math.cos(start);
    const y1 = cy + r * Math.sin(start);
    const x2 = cx + r * Math.cos(end);
    const y2 = cy + r * Math.sin(end);
    const path = `M ${cx} ${cy} L ${x1} ${y1} A ${r} ${r} 0 ${large} 1 ${x2} ${y2} Z`;
    svg.appendChild(svgEl("path", { d: path, fill: colors[i] }));
    angle += slice;
  });

  labels.forEach((label, i) => {
    const y = 34 + i * 22;
    svg.appendChild(svgEl("rect", { x: width - 112, y, width: 16, height: 12, fill: colors[i], rx: 3 }));
    addText(svg, label, width - 88, y + 11, { anchor: "start", size: 11 });
  });
}

function barChart(targetId, data, xKey, yKey, color) {
  const ctx = clearChart(targetId);
  if (!ctx) return;
  const { svg, width, height } = ctx;
  const margin = { top: 28, right: 22, bottom: 44, left: 54 };
  drawAxes(svg, width, height, margin);
  const plotW = width - margin.left - margin.right;
  const plotH = height - margin.top - margin.bottom;
  const maxY = Math.max(...data.map((d) => Number(d[yKey]))) || 1;
  const barW = Math.max(20, plotW / data.length / 2);
  data.forEach((row, i) => {
    const x = margin.left + (plotW * (i + 0.5)) / data.length - barW / 2;
    const h = (Number(row[yKey]) / maxY) * plotH;
    const y = margin.top + plotH - h;
    const bar = svgEl("rect", { x, y, width: barW, height: h, fill: color, rx: 2 });
    bar.appendChild(svgEl("title"));
    bar.querySelector("title").textContent = `${row[xKey]}: ${row[yKey]}`;
    svg.appendChild(bar);
    addText(svg, String(row[xKey]).slice(0, 8), x + barW / 2, height - 14, { size: 11 });
  });
}

function areaChart(targetId, data) {
  const ctx = clearChart(targetId);
  if (!ctx) return;
  const { svg, width, height } = ctx;
  const margin = { top: 28, right: 24, bottom: 42, left: 54 };
  drawAxes(svg, width, height, margin);
  const plotW = width - margin.left - margin.right;
  const plotH = height - margin.top - margin.bottom;
  const maxY = Math.max(...data.flatMap((d) => [d.max_temperature, d.min_temperature])) + 8;
  const minY = Math.min(0, ...data.flatMap((d) => [d.max_temperature, d.min_temperature])) || 0;
  const x = (i) => margin.left + (plotW * i) / Math.max(1, data.length - 1);
  const y = (v) => margin.top + plotH - ((v - minY) / (maxY - minY)) * plotH;
  const topLine = data.map((row, i) => `${x(i)},${y(row.max_temperature)}`).join(" ");
  const bottomLine = data.map((row, i) => `${x(i)},${y(row.min_temperature)}`).join(" ");
  const topArea = `M ${margin.left} ${height - margin.bottom} L ${topLine} L ${x(data.length - 1)} ${height - margin.bottom} Z`;
  const bottomArea = `M ${margin.left} ${height - margin.bottom} L ${bottomLine} L ${x(data.length - 1)} ${height - margin.bottom} Z`;
  svg.appendChild(svgEl("path", { d: topArea, fill: "rgba(47,146,238,.16)" }));
  svg.appendChild(svgEl("path", { d: bottomArea, fill: "rgba(47,146,238,.72)" }));
  svg.appendChild(svgEl("polyline", { points: topLine, fill: "none", stroke: chartColors.pale, "stroke-width": 2 }));
  svg.appendChild(svgEl("polyline", { points: bottomLine, fill: "none", stroke: chartColors.blue, "stroke-width": 2 }));
  data.forEach((row, i) => {
    addText(svg, row.hour.slice(-5), x(i), height - 14, { size: 11 });
  });
}

function dataTable(rows, columns) {
  return `
    <table class="data-table">
      <thead><tr>${columns.map((column) => `<th>${column.label}</th>`).join("")}</tr></thead>
      <tbody>
        ${rows.map((row) => `<tr>${columns.map((column) => `<td>${column.format ? column.format(row[column.key], row) : row[column.key]}</td>`).join("")}</tr>`).join("")}
      </tbody>
    </table>
  `;
}

function dashboardMarkup() {
  return `
    <div class="dashboard-grid">
      <section class="banner-widget">
        <div class="banner-inner">
          <div class="banner-brand">Neuedu 东软教育</div>
          <div class="banner-title">
            使用 Hadoop、HDFS、MapReduce 实现分布式 BI 商业智能数据可视化
            <span>New Energy Charging Data Analysis Dashboard</span>
          </div>
        </div>
      </section>
      <section class="chart-widget">${chartTitle("平均组电压与充电电流", "t_voltage_current")}<div id="barChart" class="chart-box"></div></section>
      <section class="chart-widget">${chartTitle("SOC 分段温度占比", "t_soc_temperature")}<div id="donutChart" class="chart-box"></div></section>
      <section class="chart-widget">${chartTitle("充电时间分布", "t_charge_time_distribution")}<div id="pieChart" class="chart-box"></div></section>
      <section class="chart-widget">${chartTitle("最高/最低温度趋势", "t_temperature_trend")}<div id="areaChart" class="chart-box"></div></section>
      <section class="chart-widget">${chartTitle("每日充电次数频率", "t_daily_charge_counts")}<div id="dailyChart" class="chart-box"></div></section>
      <section class="chart-widget">${chartTitle("平均充电速率", "t_average_charge_speed")}<div id="rateChart" class="chart-box"></div></section>
    </div>
  `;
}

function renderDashboard(targetId = "dashboardCanvas") {
  document.getElementById(targetId).innerHTML = dashboardMarkup();
  const voltage = dashboardData.battery.voltage_current.slice(0, 7).map((row) => ({
    ...row,
    min_value: -Math.abs(row.avg_charge_current),
  }));
  groupedBarChart("barChart", voltage, "hour", "avg_pack_voltage", "min_value");
  donutChart("donutChart", dashboardData.battery.soc_temperature);
  pieChart("pieChart", dashboardData.sessions.charge_time_distribution);
  areaChart("areaChart", dashboardData.battery.temperature.slice(0, 7));
  lineChart("dailyChart", dashboardData.sessions.daily_charge_counts.slice(0, 12), "date", [{ key: "count", label: "充电次数", color: chartColors.green }]);
  lineChart("rateChart", dashboardData.battery.charging_rate, "hour", [{ key: "avg_soc_rate", label: "SOC 增长率", color: chartColors.amber }]);
}

function renderSingleResource(resource) {
  const [, subtitle] = resourceTitles[resource] || [resource, resource];
  document.getElementById("dashboardCanvas").innerHTML = `
    <section class="single-chart">
      <h2>${subtitle}</h2>
      <p>资源目录 t_enger / ${resource}</p>
      <div class="single-grid">
        <div id="singleChart" class="chart-box"></div>
        <div id="singleTable"></div>
      </div>
    </section>
  `;

  if (resource === "enger1") {
    const rows = dashboardData.battery.voltage_current;
    lineChart("singleChart", rows, "hour", [
      { key: "avg_pack_voltage", label: "平均组电压", color: chartColors.blue },
      { key: "avg_charge_current", label: "平均充电电流", color: chartColors.green },
    ]);
    document.getElementById("singleTable").innerHTML = dataTable(rows.slice(0, 8), [
      { key: "hour", label: "小时" },
      { key: "avg_pack_voltage", label: "平均组电压", format: (v) => fmt(v) },
      { key: "avg_charge_current", label: "平均电流", format: (v) => fmt(v) },
    ]);
  } else if (resource === "enger2") {
    const rows = dashboardData.battery.temperature;
    areaChart("singleChart", rows.slice(0, 10));
    document.getElementById("singleTable").innerHTML = dataTable(rows.slice(0, 8), [
      { key: "hour", label: "小时" },
      { key: "max_temperature", label: "最高温度", format: (v) => `${fmt(v)}℃` },
      { key: "min_temperature", label: "最低温度", format: (v) => `${fmt(v)}℃` },
    ]);
  } else if (resource === "enger3") {
    const rows = dashboardData.sessions.charge_time_distribution;
    barChart("singleChart", rows, "range", "count", chartColors.green);
    document.getElementById("singleTable").innerHTML = dataTable(rows, [
      { key: "range", label: "区间" },
      { key: "count", label: "次数", format: (v) => fmt(v, 0) },
      { key: "ratio", label: "占比", format: (v) => `${fmt(v)}%` },
    ]);
  } else if (resource === "enger4") {
    const rows = dashboardData.battery.soc_temperature;
    donutChart("singleChart", rows);
    document.getElementById("singleTable").innerHTML = dataTable(rows, [
      { key: "segment", label: "SOC 分段" },
      { key: "avg_max_temperature", label: "平均最高温度", format: (v) => `${fmt(v)}℃` },
      { key: "avg_min_temperature", label: "平均最低温度", format: (v) => `${fmt(v)}℃` },
      { key: "count", label: "记录数", format: (v) => fmt(v, 0) },
    ]);
  } else if (resource === "enger5") {
    const rows = dashboardData.sessions.daily_charge_counts;
    lineChart("singleChart", rows.slice(0, 18), "date", [{ key: "count", label: "充电次数", color: chartColors.green }]);
    document.getElementById("singleTable").innerHTML = dataTable(rows.slice(0, 10), [
      { key: "date", label: "日期" },
      { key: "count", label: "次数", format: (v) => fmt(v, 0) },
    ]);
  } else if (resource === "enger6") {
    const rows = dashboardData.battery.charging_rate;
    lineChart("singleChart", rows, "hour", [{ key: "avg_soc_rate", label: "平均充电速率", color: chartColors.amber }]);
    document.getElementById("singleTable").innerHTML = dataTable(rows, [
      { key: "hour", label: "小时" },
      { key: "avg_soc_rate", label: "SOC 增长率", format: (v) => fmt(v) },
    ]);
  } else if (resource === "enger7") {
    const rows = dashboardData.sessions.platform_counts;
    barChart("singleChart", rows, "platform", "count", chartColors.blue);
    document.getElementById("singleTable").innerHTML = dataTable(rows, [
      { key: "platform", label: "平台" },
      { key: "count", label: "次数", format: (v) => fmt(v, 0) },
    ]);
  } else {
    document.getElementById("singleChart").innerHTML = "";
    document.getElementById("singleTable").innerHTML = "<p>该资源暂未发布。</p>";
  }
}

function updateTabs() {
  document.getElementById("tabStrip").innerHTML = openResources
    .map((name) => `<button class="open-tab ${name === activeResource ? "active" : ""}" data-resource="${name}">${resourceTitles[name]?.[0] || name}</button>`)
    .join("");
}

function setResource(resource) {
  activeResource = resource;
  updateTabs();
  document.querySelectorAll(".tree-item").forEach((item) => item.classList.toggle("active", item.dataset.resource === resource));
  const [title, subtitle] = resourceTitles[resource] || [resource, resource];
  document.getElementById("resourceTitle").textContent = title;
  document.getElementById("resourceSubtitle").textContent = subtitle;
  if (resource === "engerDashboard") renderDashboard();
  else renderSingleResource(resource);
}

function renderShareRows() {
  document.getElementById("shareRows").innerHTML = shareLinks
    .map((link, index) => `
      <div class="share-row">
        <div class="share-link">${link.url}</div>
        <div>${link.type}</div>
        <div>${link.expireAt}</div>
        <div class="share-row-actions">
          <button class="copy-btn" data-index="${index}">复制链接</button>
          <button class="row-action" data-index="${index}">打开</button>
          <button class="delete-btn" data-index="${index}">删除</button>
        </div>
      </div>
    `)
    .join("");
}

async function copyShareLink(index = 0) {
  const url = shareLinks[index]?.url || shareLinks[0].url;
  try {
    await navigator.clipboard.writeText(url);
  } catch (error) {
    const textarea = document.createElement("textarea");
    textarea.value = url;
    document.body.appendChild(textarea);
    textarea.select();
    document.execCommand("copy");
    textarea.remove();
  }
  showToast("复制成功");
}

function openShareModal() {
  renderShareRows();
  document.getElementById("shareModal").hidden = false;
}

function bindEvents() {
  document.querySelectorAll(".tree-item").forEach((item) => {
    item.addEventListener("click", () => setResource(item.dataset.resource));
  });
  document.getElementById("tabStrip").addEventListener("click", (event) => {
    const tab = event.target.closest(".open-tab");
    if (tab) setResource(tab.dataset.resource);
  });
  document.getElementById("publishBtn").addEventListener("click", () => showToast("发布成功"));
  document.getElementById("editBtn").addEventListener("click", () => showToast("已进入编辑模式"));
  document.getElementById("playBtn").addEventListener("click", () => window.open(shareLinks[0].url, "_blank"));
  document.getElementById("shareBtn").addEventListener("click", openShareModal);
  document.getElementById("addLinkBtn").addEventListener("click", () => {
    const id = (crypto.randomUUID ? crypto.randomUUID() : `${Date.now()}${Math.random()}`).replaceAll("-", "").replace(".", "");
    shareLinks.unshift({
      url: `${location.origin}/shareDashboard/${id}?type=NONE`,
      type: "无",
      expireAt: new Date(Date.now() + 86400000 * 7).toISOString().slice(0, 19).replace("T", " "),
    });
    renderShareRows();
  });
  document.getElementById("shareRows").addEventListener("click", (event) => {
    const button = event.target.closest("button");
    if (!button) return;
    const index = Number(button.dataset.index || 0);
    if (button.classList.contains("copy-btn")) copyShareLink(index);
    if (button.classList.contains("row-action")) window.open(shareLinks[index].url, "_blank");
    if (button.classList.contains("delete-btn")) {
      shareLinks.splice(index, 1);
      if (!shareLinks.length) {
        shareLinks.push({ url: `${location.origin}/shareDashboard/default?type=NONE`, type: "无", expireAt: "永久" });
      }
      renderShareRows();
    }
  });
  document.getElementById("cancelShare").addEventListener("click", () => {
    document.getElementById("shareModal").hidden = true;
  });
  document.getElementById("okShare").addEventListener("click", () => {
    document.getElementById("shareModal").hidden = true;
  });
}

async function boot() {
  dashboardData = await loadData();
  if (isSharePage()) {
    document.getElementById("datartApp").hidden = true;
    document.getElementById("shareView").hidden = false;
    renderDashboard("shareCanvas");
    document.getElementById("shareMore").addEventListener("click", () => showToast("Datart Share"));
    return;
  }
  updateTabs();
  bindEvents();
  setResource("engerDashboard");
}

boot().catch((error) => {
  document.body.innerHTML = `<pre style="padding:24px;color:#d33;">${error.message}</pre>`;
});
