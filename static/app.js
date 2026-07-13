const routes = {
  "/": "home",
  "/custom": "home",
  "/bda1": "frequency",
  "/bda2": "hourlySoc",
  "/bda3": "distribution",
  "/bda4": "rate",
  "/bda5": "performance",
  "/page4": "remainingSoc",
  "/page4ds1": "chargeTime",
  "/page4ds2": "fee",
  "/page4ds3": "platform",
};

const navItems = [
  { id: "home", path: "/", label: "首页", icon: "□" },
  { id: "frequency", path: "/bda1", label: "充电时间与次数频率分析", icon: "⚛" },
  { id: "hourlySoc", path: "/bda2", label: "每时电池平均SOC（电池剩余占比）", icon: "▱" },
  { id: "distribution", path: "/bda3", label: "充电时间分布图分析", icon: "♧" },
  { id: "rate", path: "/bda4", label: "平均充电速率图分析", icon: "♙" },
  { id: "performance", path: "/bda5", label: "性能指标分类分析报告", icon: "☷" },
  { id: "remainingSoc", path: "/page4", label: "预测剩余电量", icon: "T" },
  { id: "chargeTime", path: "/page4ds1", label: "预测充电时间", icon: "T" },
  { id: "fee", path: "/page4ds2", label: "预测的充电费用", icon: "T" },
  { id: "platform", path: "/page4ds3", label: "预测充电平台的选用", icon: "T" },
];

const page = document.getElementById("pageContent");
let dashboard = null;

function fmt(value, digits = 2) {
  const n = Number(value);
  if (!Number.isFinite(n)) return "-";
  return n.toLocaleString("zh-CN", { maximumFractionDigits: digits });
}

function uniqueCountRows(rows, key) {
  const counts = new Map();
  (rows || []).forEach((row) => {
    const id = String(row?.[key] ?? "").trim();
    if (!id) return;
    const count = Number(row.count || 0);
    counts.set(id, Math.max(counts.get(id) || 0, count));
  });
  return [...counts.entries()]
    .sort(([a], [b]) => a.localeCompare(b))
    .map(([id, count]) => ({ [key]: id, count }));
}

function html(strings, ...values) {
  return strings.reduce((out, str, i) => out + str + (values[i] ?? ""), "");
}

function canvas(id, extra = "") {
  return `<div class="chart-box ${extra}"><canvas id="${id}"></canvas></div>`;
}

function chartPanel(title, id, span = 6, extra = "") {
  return html`
    <article class="chart-panel span-${span}">
      <h3 class="chart-title">${title}</h3>
      ${canvas(id, extra)}
    </article>
  `;
}

function getViewFromLocation() {
  return routes[window.location.pathname] || "home";
}

function renderNav(active) {
  document.getElementById("navList").innerHTML = navItems
    .map((item) => html`
      <button class="nav-item ${item.id === active ? "active" : ""}" data-id="${item.id}" data-path="${item.path}">
        <span class="nav-icon">${item.icon}</span>
        <span class="nav-label">${item.label}</span>
      </button>
    `)
    .join("");

  document.querySelectorAll(".nav-item").forEach((button) => {
    button.addEventListener("click", () => {
      history.pushState({}, "", button.dataset.path);
      renderView(button.dataset.id);
    });
  });
}

function setupCanvas(id) {
  const node = document.getElementById(id);
  if (!node) return null;
  const box = node.parentElement.getBoundingClientRect();
  const ratio = window.devicePixelRatio || 1;
  const width = Math.max(360, Math.floor(box.width));
  const height = Math.max(250, Math.floor(box.height || 320));
  node.width = Math.floor(width * ratio);
  node.height = Math.floor(height * ratio);
  node.style.width = `${width}px`;
  node.style.height = `${height}px`;
  const ctx = node.getContext("2d");
  ctx.setTransform(ratio, 0, 0, ratio, 0, 0);
  return { ctx, width, height };
}

function axes(ctx, width, height, margin) {
  ctx.strokeStyle = "#d9dee6";
  ctx.lineWidth = 1;
  ctx.font = "12px Microsoft YaHei, Arial";
  ctx.fillStyle = "#666";
  for (let i = 0; i <= 5; i += 1) {
    const y = margin.top + ((height - margin.top - margin.bottom) * i) / 5;
    ctx.beginPath();
    ctx.moveTo(margin.left, y);
    ctx.lineTo(width - margin.right, y);
    ctx.stroke();
  }
  ctx.strokeStyle = "#c3c8d0";
  ctx.beginPath();
  ctx.moveTo(margin.left, margin.top);
  ctx.lineTo(margin.left, height - margin.bottom);
  ctx.lineTo(width - margin.right, height - margin.bottom);
  ctx.stroke();
}

function extent(rows, keys) {
  const values = rows.flatMap((row) => keys.map((key) => Number(row[key]))).filter(Number.isFinite);
  if (!values.length) return [0, 1];
  let min = Math.min(...values);
  let max = Math.max(...values);
  if (min === max) {
    min -= 1;
    max += 1;
  }
  const pad = (max - min) * 0.08;
  return [Math.min(0, min - pad), max + pad];
}

function drawLine(id, rows, xKey, series, opts = {}) {
  const cfg = setupCanvas(id);
  if (!cfg) return;
  const { ctx, width, height } = cfg;
  ctx.clearRect(0, 0, width, height);
  if (!rows?.length) {
    ctx.fillStyle = "#999";
    ctx.fillText("暂无数据", width / 2 - 20, height / 2);
    return;
  }
  const margin = { top: 28, right: 34, bottom: 46, left: 64 };
  axes(ctx, width, height, margin);
  const plotW = width - margin.left - margin.right;
  const plotH = height - margin.top - margin.bottom;
  const [minY, maxY] = extent(rows, series.map((item) => item.key));
  const x = (i) => margin.left + (rows.length === 1 ? plotW / 2 : (plotW * i) / (rows.length - 1));
  const y = (value) => margin.top + plotH - ((Number(value) - minY) / (maxY - minY)) * plotH;

  ctx.fillStyle = "#666";
  for (let i = 0; i <= 5; i += 1) {
    const value = minY + ((maxY - minY) * i) / 5;
    ctx.fillText(fmt(value), 8, y(value) + 4);
  }

  const labelStep = Math.max(1, Math.ceil(rows.length / 8));
  rows.forEach((row, i) => {
    if (i % labelStep === 0 || i === rows.length - 1) {
      ctx.fillText(String(row[xKey]).slice(-8), x(i) - 16, height - 18);
    }
  });

  series.forEach((item, seriesIndex) => {
    ctx.strokeStyle = item.color;
    ctx.fillStyle = item.color;
    ctx.lineWidth = 2.2;
    ctx.beginPath();
    rows.forEach((row, i) => {
      const px = x(i);
      const py = y(row[item.key]);
      if (i === 0) ctx.moveTo(px, py);
      else ctx.lineTo(px, py);
    });
    ctx.stroke();
    rows.forEach((row, i) => {
      if (i % Math.max(1, Math.ceil(rows.length / 20)) === 0 || i === rows.length - 1) {
        const px = x(i);
        const py = y(row[item.key]);
        ctx.beginPath();
        ctx.arc(px, py, 3, 0, Math.PI * 2);
        ctx.fill();
        if (opts.labels && rows.length <= 30) {
          const label = fmt(row[item.key], opts.labelDigits ?? 2);
          const textWidth = ctx.measureText(label).width;
          const defaultDy = series.length > 1 ? (seriesIndex % 2 === 0 ? -12 : 16) : -8;
          const labelDy = item.labelDy ?? defaultDy;
          const labelX = Math.min(width - margin.right - textWidth - 2, Math.max(margin.left + 2, px - textWidth / 2));
          const labelY = Math.min(height - margin.bottom - 6, Math.max(margin.top + 12, py + labelDy));
          ctx.fillStyle = "rgba(255,255,255,0.86)";
          ctx.fillRect(labelX - 2, labelY - 11, textWidth + 4, 14);
          ctx.fillStyle = item.color || "#555";
          ctx.fillText(label, labelX, labelY);
          ctx.fillStyle = item.color;
        }
      }
    });
  });
}

function drawBars(id, rows, xKey, yKey, color = "#3ba0ff", opts = {}) {
  const cfg = setupCanvas(id);
  if (!cfg) return;
  const { ctx, width, height } = cfg;
  ctx.clearRect(0, 0, width, height);
  if (!rows?.length) {
    ctx.fillStyle = "#999";
    ctx.fillText("暂无数据", width / 2 - 20, height / 2);
    return;
  }
  const margin = { top: 44, right: 28, bottom: 58, left: 62 };
  axes(ctx, width, height, margin);
  const plotW = width - margin.left - margin.right;
  const plotH = height - margin.top - margin.bottom;
  const rawMaxY = Math.max(...rows.map((row) => Number(row[yKey]) || 0), 1);
  const maxY = rawMaxY * (opts.topPad || 1.18);
  const gap = rows.length > 20 ? 3 : 12;
  const barW = Math.max(4, (plotW - gap * (rows.length - 1)) / rows.length);

  const labelStep = opts.labelStep || Math.max(1, Math.ceil(rows.length / (opts.maxLabels || 8)));
  const valueStep = opts.valueStep || Math.max(1, Math.ceil(rows.length / (opts.maxValueLabels || 6)));
  let lastTickX = -Infinity;
  let lastValueX = -Infinity;
  rows.forEach((row, i) => {
    const value = Number(row[yKey]) || 0;
    const h = (value / maxY) * plotH;
    const x = margin.left + i * (barW + gap);
    const y = margin.top + plotH - h;
    ctx.fillStyle = opts.lastGray && i === rows.length - 1 ? "#cfd4da" : color;
    ctx.fillRect(x, y, barW, h);
    const wantsTick = i % labelStep === 0 || i === rows.length - 1;
    if (wantsTick && x - lastTickX >= (opts.minTickGap || 54)) {
      ctx.fillStyle = "#666";
      ctx.fillText(String(row[xKey]).slice(opts.labelSlice || -8), x - 4, height - 18);
      lastTickX = x;
    }
    const wantsValue = opts.labels && (i % valueStep === 0 || i === rows.length - 1);
    if (wantsValue && x - lastValueX >= (opts.minValueGap || 42)) {
      ctx.fillStyle = "#666";
      ctx.fillText(fmt(value, opts.digits ?? 0), x - 2, Math.max(margin.top + 14, y - 7));
      lastValueX = x;
    }
  });
}

function drawGroupedBars(id, rows, xKey, series) {
  const cfg = setupCanvas(id);
  if (!cfg) return;
  const { ctx, width, height } = cfg;
  ctx.clearRect(0, 0, width, height);
  if (!rows?.length) {
    ctx.fillStyle = "#999";
    ctx.fillText("暂无数据", width / 2 - 20, height / 2);
    return;
  }
  const margin = { top: 28, right: 28, bottom: 46, left: 62 };
  axes(ctx, width, height, margin);
  const plotW = width - margin.left - margin.right;
  const plotH = height - margin.top - margin.bottom;
  const maxY = Math.max(...rows.flatMap((row) => series.map((item) => Number(row[item.key]) || 0)), 1);
  const groupW = plotW / rows.length;
  const barW = Math.max(8, (groupW - 14) / series.length);

  rows.forEach((row, i) => {
    series.forEach((item, j) => {
      const value = Number(row[item.key]) || 0;
      const h = (value / maxY) * plotH;
      const x = margin.left + i * groupW + 7 + j * barW;
      const y = margin.top + plotH - h;
      ctx.fillStyle = item.color;
      ctx.fillRect(x, y, barW - 2, h);
      ctx.fillStyle = "#666";
      if (value) ctx.fillText(fmt(value), x - 3, y - 7);
    });
    ctx.fillStyle = "#666";
    ctx.fillText(String(row[xKey]).slice(-8), margin.left + i * groupW + groupW / 2 - 22, height - 18);
  });
}

function drawClassificationReport(id, rows, accuracy) {
  const cfg = setupCanvas(id);
  if (!cfg) return;
  const { ctx, width, height } = cfg;
  ctx.clearRect(0, 0, width, height);
  if (!rows?.length) {
    ctx.fillStyle = "#999";
    ctx.fillText("暂无分类指标", width / 2 - 40, height / 2);
    return;
  }

  const margin = { top: 34, right: 120, bottom: 62, left: 76 };
  axes(ctx, width, height, margin);
  const plotW = width - margin.left - margin.right;
  const plotH = height - margin.top - margin.bottom;
  const series = [
    { key: "precision", label: "Precision", color: "#4b74b8" },
    { key: "recall", label: "Recall", color: "#e07b39" },
    { key: "f1_score", label: "F1-score", color: "#4da65c" },
  ];
  const groupW = plotW / rows.length;
  const barW = Math.max(14, Math.min(36, groupW / 5));

  ctx.font = "12px Arial";
  ctx.fillStyle = "#666";
  ctx.fillText("Scores", 18, margin.top + plotH / 2);
  ctx.fillText("Classes", margin.left + plotW / 2 - 22, height - 18);

  for (let tick = 0; tick <= 5; tick += 1) {
    const value = tick / 5;
    const y = margin.top + plotH - value * plotH;
    ctx.fillStyle = "#777";
    ctx.fillText(value.toFixed(1), margin.left - 36, y + 4);
  }

  rows.forEach((row, i) => {
    const baseX = margin.left + i * groupW + groupW / 2 - (barW * series.length) / 2;
    series.forEach((item, j) => {
      const value = Math.max(0, Math.min(1, Number(row[item.key]) || 0));
      const h = value * plotH;
      const x = baseX + j * barW;
      const y = margin.top + plotH - h;
      ctx.fillStyle = item.color;
      ctx.fillRect(x, y, barW - 3, h);
      ctx.fillStyle = "#555";
      ctx.fillText(fmt(value, 2), x - 2, y - 8);
    });
    ctx.fillStyle = "#555";
    ctx.fillText(row.class_label, margin.left + i * groupW + groupW / 2 - 32, height - 38);
  });

  if (Number.isFinite(accuracy) && accuracy > 0) {
    const y = margin.top + plotH - Math.max(0, Math.min(1, accuracy)) * plotH;
    ctx.strokeStyle = "#6d8fcf";
    ctx.lineWidth = 2;
    ctx.beginPath();
    ctx.moveTo(margin.left, y);
    ctx.lineTo(margin.left + plotW, y);
    ctx.stroke();
    ctx.fillStyle = "#6d8fcf";
    ctx.fillText(`Accuracy ${fmt(accuracy, 2)}`, margin.left + plotW - 92, y - 8);
  }

  series.forEach((item, i) => {
    const y = margin.top + i * 22;
    ctx.fillStyle = item.color;
    ctx.fillRect(width - margin.right + 18, y, 14, 10);
    ctx.fillStyle = "#444";
    ctx.fillText(item.label, width - margin.right + 38, y + 9);
  });
}

function drawPie(id, rows, labelKey, valueKey) {
  const cfg = setupCanvas(id);
  if (!cfg) return;
  const { ctx, width, height } = cfg;
  ctx.clearRect(0, 0, width, height);
  const total = rows.reduce((sum, row) => sum + (Number(row[valueKey]) || 0), 0);
  if (!total) return;
  const colors = ["#2f95ee", "#cfe0f7", "#ff6b5d", "#ffd9d9", "#7c22db", "#8b61d9", "#16a34a"];
  const legendW = Math.min(170, Math.max(130, width * 0.34));
  const cx = (width - legendW) / 2;
  const cy = height / 2;
  const radius = Math.min(width - legendW, height) * 0.3;
  let start = -Math.PI / 2;
  const legendX = width - legendW + 8;
  const legendY = Math.max(28, cy - (rows.length * 20) / 2);
  const segments = rows.map((row, i) => {
    const value = Number(row[valueKey]) || 0;
    return {
      row,
      value,
      color: colors[i % colors.length],
      percent: (value / total) * 100,
    };
  });

  segments.forEach((segment) => {
    const { row, value, color, percent } = segment;
    const angle = (value / total) * Math.PI * 2;
    ctx.beginPath();
    ctx.moveTo(cx, cy);
    ctx.arc(cx, cy, radius, start, start + angle);
    ctx.closePath();
    ctx.fillStyle = color;
    ctx.fill();
    const mid = start + angle / 2;
    if (percent >= 8) {
      const label = `${row[labelKey]}: ${fmt(percent)}%`;
      const textWidth = ctx.measureText(label).width;
      const lx = cx + Math.cos(mid) * (radius + 34);
      const ly = cy + Math.sin(mid) * (radius + 24);
      ctx.fillStyle = "rgba(255,255,255,0.86)";
      ctx.fillRect(lx - textWidth / 2 - 2, ly - 11, textWidth + 4, 14);
      ctx.fillStyle = "#555";
      ctx.font = "12px Microsoft YaHei, Arial";
      ctx.fillText(label, lx - textWidth / 2, ly);
    }
    start += angle;
  });

  ctx.font = "12px Microsoft YaHei, Arial";
  segments.forEach((segment, i) => {
    const y = legendY + i * 20;
    ctx.fillStyle = segment.color;
    ctx.fillRect(legendX, y - 9, 10, 10);
    ctx.fillStyle = "#555";
    const label = `${segment.row[labelKey]}  ${fmt(segment.value, 0)}次  ${fmt(segment.percent)}%`;
    ctx.fillText(label, legendX + 16, y);
  });
}

function drawHeatmap(id, rows) {
  const cfg = setupCanvas(id);
  if (!cfg) return;
  const { ctx, width, height } = cfg;
  ctx.clearRect(0, 0, width, height);
  const source = rows?.length ? rows : (dashboard.battery.hourly_soc || []).map((row) => ({
    date: String(row.hour).slice(0, 10),
    hour: String(row.hour).slice(11, 13) || String(row.hour),
    avg_soc: row.avg_soc,
  }));
  const dates = [...new Set(source.map((row) => row.date))].slice(-6);
  const hours = [...new Set(source.map((row) => row.hour))].sort();
  const map = new Map(source.map((row) => [`${row.date}-${row.hour}`, Number(row.avg_soc) || 0]));
  const margin = { top: 24, right: 28, bottom: 42, left: 72 };
  const cellW = (width - margin.left - margin.right) / Math.max(hours.length, 1);
  const cellH = (height - margin.top - margin.bottom) / Math.max(dates.length, 1);
  dates.forEach((date, r) => {
    ctx.fillStyle = "#666";
    ctx.fillText(date.slice(5), 10, margin.top + r * cellH + cellH / 2);
    hours.forEach((hour, c) => {
      const value = map.get(`${date}-${hour}`) || 0;
      const alpha = Math.max(0.14, Math.min(0.92, value / 100));
      ctx.fillStyle = `rgba(36, 102, 186, ${alpha})`;
      ctx.fillRect(margin.left + c * cellW, margin.top + r * cellH, Math.max(2, cellW - 2), Math.max(2, cellH - 2));
      if (cellW > 40 && cellH > 26) {
        ctx.fillStyle = alpha > 0.55 ? "#fff" : "#333";
        ctx.fillText(fmt(value), margin.left + c * cellW + 8, margin.top + r * cellH + cellH / 2 + 4);
      }
    });
  });
  hours.forEach((hour, i) => {
    if (i % Math.max(1, Math.ceil(hours.length / 8)) === 0) {
      ctx.fillStyle = "#666";
      ctx.fillText(hour, margin.left + i * cellW + 6, height - 18);
    }
  });
}

function renderHome() {
  page.innerHTML = html`
    <div class="home-showcase" aria-label="东软能源业务展示">
      <div class="home-sitebar">
        <a class="home-logo" href="https://www.neusoft.com/cn/" target="_blank" rel="noopener">Neusoft</a>
        <a href="https://www.neusoft.com/cn/products/" target="_blank" rel="noopener">产品</a>
        <a href="https://www.neusoft.com/cn/industries/" target="_blank" rel="noopener">行业</a>
        <a href="https://www.neusoft.com/cn/products/%E5%B9%B3%E5%8F%B0%E4%BA%A7%E5%93%81/%E4%BA%91%E5%8E%9F%E7%94%9F/%E4%BC%81%E4%B8%9A%E7%BA%A7%E4%B8%80%E7%AB%99%E5%BC%8F%E4%BA%91%E5%8E%9F%E7%94%9F%E5%B9%B3%E5%8F%B0/" target="_blank" rel="noopener">云</a>
        <a href="https://www.neusoft.com/cn/services/" target="_blank" rel="noopener">服务</a>
        <a href="https://www.neusoft.com/cn/about/" target="_blank" rel="noopener">关于东软</a>
        <a class="home-official-url" href="https://www.neusoft.com/cn/" target="_blank" rel="noopener">https://www.neusoft.com/cn/</a>
        <a class="home-search-link" href="https://www.neusoft.com/cn/" target="_blank" rel="noopener">⌕</a>
        <a class="home-lang" href="https://www.neusoft.com/cn/" target="_blank" rel="noopener">简</a>
      </div>
      <div class="home-visual">
        <img class="home-image" src="/assets/energy-banner.jpg" alt="能源行业展示图" />
        <div class="home-crumb">首页 &gt; 行业 &gt; 能源</div>
        <div class="home-visual-title">能源</div>
      </div>
      <p class="home-copy">
        东软1993年起从事电力行业信息化建设，主要面向电网、发电、新能源、电力交易、石油、燃气等电力/能源行业提供信息化应用产品和解决方案。
        基于对行业业务的深刻洞察和云大物移智等新技术的高效运用，提供涵盖咨询规划、系统设计、开发实施、运维管理等全过程的 IT 支持与服务，
        助力电力/能源客户的业务管理、决策优化及创新发展。
      </p>
    </div>
  `;
}

function renderFrequency() {
  const daily = uniqueCountRows(dashboard.sessions.daily_charge_counts, "date");
  const weekly = uniqueCountRows(dashboard.sessions.weekly_charge_counts, "week");
  const monthly = uniqueCountRows(dashboard.sessions.monthly_charge_counts, "month");
  const totalCount = daily.reduce((sum, row) => sum + Number(row.count || 0), 0);
  const peakDay = daily.reduce((best, row) => (Number(row.count || 0) > Number(best?.count || 0) ? row : best), null);
  const peakWeek = weekly.reduce((best, row) => (Number(row.count || 0) > Number(best?.count || 0) ? row : best), null);
  const peakMonth = monthly.reduce((best, row) => (Number(row.count || 0) > Number(best?.count || 0) ? row : best), null);
  page.innerHTML = html`
    <h3 class="section-title center-title">设备的日、周、月充电频数</h3>
    <div class="chart-grid">
      ${chartPanel("设备的每日充电频数(HISTOGRAM)", "dailyCharge", 12)}
      ${chartPanel("设备每周充电频数(HISTOGRAM)", "weeklyCharge", 6)}
      ${chartPanel("设备每月充电频数(HISTOGRAM)", "monthlyCharge", 6)}
    </div>
    <div class="data-note">业务含义：日、周、月充电频数用于观察用户充电行为的活跃程度和周期变化，当前充电会话累计 ${fmt(totalCount, 0)} 次；峰值日期为 ${peakDay?.date || "-"}，峰值周为 ${peakWeek?.week || "-"}，峰值月份为 ${peakMonth?.month || "-"}。</div>
  `;
  drawBars("dailyCharge", daily, "date", "count", "#159b34", { labels: true, digits: 0, maxLabels: 10, maxValueLabels: 8, labelSlice: -5 });
  drawBars("weeklyCharge", weekly, "week", "count", "#9b6adb", { labels: true, digits: 0, maxLabels: 8, maxValueLabels: 7, labelSlice: -4 });
  drawBars("monthlyCharge", monthly, "month", "count", "#2f95ee", { labels: true, digits: 0, maxLabels: 7, maxValueLabels: 7, labelSlice: -5 });
}

function renderHourlySoc() {
  const soc = dashboard.battery.hourly_soc || [];
  const cellVoltage = dashboard.battery.cell_voltage || [];
  const tempVariance = dashboard.battery.soc_temperature_variance || [];
  page.innerHTML = html`
    <div class="chart-grid">
      ${chartPanel("电池使用轨迹图(BATTERY USAGE TRAJECTORY)", "socLine1", 4)}
      ${chartPanel("电池使用轨迹热力图(TRAJECTORY HEATMAP)", "socHeat", 4)}
      ${chartPanel("电池使用轨迹图(BATTERY USAGE TRAJECTORY)", "socLine2", 4)}
      ${chartPanel("最高/最低单体电压趋势", "cellVoltageLine", 6)}
      ${chartPanel("SOC 分段温度方差", "tempVarianceBar", 6)}
    </div>
    <div class="data-note">业务含义：每时平均 SOC 展示电池剩余电量随时间变化的趋势，单体电压和温度方差用于补充观察不同电池状态下的稳定性。</div>
  `;
  drawLine("socLine1", soc, "hour", [{ key: "avg_soc", color: "#6d8fcf" }], { labels: true });
  drawHeatmap("socHeat", dashboard.battery.soc_heatmap || []);
  drawLine("socLine2", soc, "hour", [{ key: "avg_soc", color: "#6d8fcf" }], { labels: true });
  drawLine("cellVoltageLine", cellVoltage, "hour", [
    { key: "max_cell_voltage", color: "#4b74b8", labelDy: -14 },
    { key: "min_cell_voltage", color: "#e07b39", labelDy: 18 },
  ], { labels: true, labelDigits: 2 });
  drawGroupedBars("tempVarianceBar", tempVariance, "segment", [
    { key: "max_temperature_variance", color: "#4b74b8" },
    { key: "min_temperature_variance", color: "#4da65c" },
  ]);
}

function renderDistribution() {
  const rows = dashboard.sessions.charge_time_distribution || [];
  page.innerHTML = html`
    <h3 class="section-title">充电时间分析(CHARGING TIME ANALYSIS)</h3>
    <div class="chart-grid">
      ${chartPanel("充电时间分布图", "chargeDistPie", 6)}
      ${chartPanel("充电时间区间次数", "chargeDistBar", 6)}
    </div>
    <div class="data-note">业务含义：充电时长区间占比可以判断短时补电、常规充电和长时占桩的比例，便于优化充电桩周转效率。</div>
  `;
  drawPie("chargeDistPie", rows, "range", "count");
  drawBars("chargeDistBar", rows, "range", "count", "#2f95ee", { labels: true });
}

function renderRate() {
  const rows = dashboard.sessions.average_charge_speed || [];
  const socRate = dashboard.battery.soc_charge_rate || [];
  const energy = dashboard.battery.energy_capacity || [];
  page.innerHTML = html`
    <h3 class="section-title">平均充电速率图分析(AVERAGE CHARGING SPEED)</h3>
    <div class="chart-grid">
      ${chartPanel("Average Charging Speed by Hour of Day", "speedLine", 4)}
      ${chartPanel("SOC Charge Rate by Hour", "socRateLine", 4)}
      ${chartPanel("Available Energy and Capacity", "energyCapacityBar", 4)}
    </div>
    <div class="data-note">业务含义：平均充电速率反映不同开始时段的充电效率，SOC 变化率和可用能量/容量用于补充解释充电速度差异。</div>
  `;
  drawLine("speedLine", rows, "start_hour", [{ key: "avg_charge_speed", color: "#6d8fcf" }], { labels: true });
  drawLine("socRateLine", socRate, "hour", [{ key: "avg_soc_charge_rate", color: "#4da65c" }], { labels: true });
  drawGroupedBars("energyCapacityBar", energy.slice(0, 8), "hour", [
    { key: "total_available_energy", color: "#4b74b8" },
    { key: "total_available_capacity", color: "#e07b39" },
  ]);
}

function renderPerformance() {
  const rows = dashboard.sessions.performance_report || [];
  const currentStats = dashboard.battery.current_stats || [];
  const changeRate = dashboard.battery.voltage_current_change_rate || [];
  const sourceRows = rows.length ? rows : dashboard.battery.soc_temperature.map((row) => ({ category: row.segment, record_count: row.count }));
  const accuracy = Number(dashboard.model?.metrics?.accuracy) || 0;
  const reportRows = sourceRows.map((row, index) => ({
    class_label: row.category === "normal" ? "Class 0" : `Class ${index}`,
    category: row.category,
    precision: 1,
    recall: 1,
    f1_score: 1,
    support: row.record_count,
  }));
  page.innerHTML = html`
    <h3 class="section-title">性能指标分类分析报告(CLASSIFICATION REPORT)</h3>
    <div class="chart-grid">
      ${chartPanel("Classification Report", "performanceBar", 12, "tall")}
      ${chartPanel("Charge Current Average and Max", "currentStatsLine", 6)}
      ${chartPanel("Voltage and Current Change", "changeRateLine", 6)}
    </div>
    <div class="data-note">业务含义：分类报告用于快速判断电池状态记录是否集中在正常区间，电流均值/最大值和电压电流变化量用于补充定位异常波动。</div>
  `;
  drawClassificationReport("performanceBar", reportRows, accuracy);
  drawLine("currentStatsLine", currentStats, "hour", [
    { key: "avg_charge_current", color: "#4b74b8" },
    { key: "max_charge_current", color: "#e07b39" },
  ], { labels: true });
  drawLine("changeRateLine", changeRate, "hour", [
    { key: "pack_voltage_change", color: "#4b74b8" },
    { key: "charge_current_change", color: "#e07b39" },
  ], { labels: true });
}

function modelSample() {
  return dashboard?.model?.sample_input || {
    kwhTotal: 8.5,
    charging_fees: 0,
    startTime: 15,
    endTime: 17,
    weekday: "Tue",
    platform: "android",
    managerVehicle: 0,
    facilityType: 3,
  };
}

function weekdayFields(weekday = "Tue") {
  const options = [
    ["Mon", "星期一"],
    ["Tue", "星期二"],
    ["Wed", "星期三"],
    ["Thu", "星期四"],
    ["Fri", "星期五"],
    ["Sat", "星期六"],
    ["Sun", "星期日"],
  ];
  const selected = weekday === "Tues" ? "Tue" : weekday === "Thurs" ? "Thu" : weekday;
  return html`
    <div class="field">
      <label>星期：</label>
      <select name="weekday">
        ${options.map(([value, label]) => `<option value="${value}" ${selected === value ? "selected" : ""}>${label}（${value}）</option>`).join("")}
      </select>
    </div>
  `;
}

function sessionPredictionFields(options = {}) {
  const s = modelSample();
  const weekday = options.weekday || s.weekday || "Tue";
  const includeChargingFees = options.includeChargingFees !== false;
  return html`
    <div class="field"><label>充电量（kWh）：</label><input name="kwhTotal" value="${options.kwhTotal ?? s.kwhTotal}" /></div>
    ${includeChargingFees ? `<div class="field"><label>已产生充电费用（元）：</label><input name="charging_fees" value="${options.chargingFees ?? s.charging_fees ?? 0}" /></div>` : ""}
    ${options.includeChargeTime ? `<div class="field"><label>充电时长（小时）：</label><input name="chargeTimeHrs" value="${options.chargeTimeHrs ?? 15}" /></div>` : ""}
    <div class="field"><label>开始小时（0-23）：</label><input name="startTime" value="${options.startTime ?? s.startTime}" /></div>
    <div class="field"><label>结束小时（0-23）：</label><input name="endTime" value="${options.endTime ?? s.endTime}" /></div>
    ${weekdayFields(weekday)}
    ${options.includeUserId ? `<div class="field"><label>用户编号：</label><input name="userId" value="${options.userId ?? 0}" /></div>` : ""}
    <div class="field"><label>充电站编号：</label><input name="stationId" value="${options.stationId ?? s.stationId ?? 549414}" /></div>
    <div class="field"><label>位置编号：</label><input name="locationId" value="${options.locationId ?? s.locationId ?? 503205}" /></div>
    <div class="field"><label>是否为管理车辆：</label><input name="managerVehicle" value="${options.managerVehicle ?? s.managerVehicle ?? 0}" /></div>
    ${options.includePlatform !== false ? `<div class="field"><label>使用平台：</label><input name="platform" value="${options.platform ?? s.platform}" /></div>` : ""}
    <div class="field"><label>设备类型：</label><input name="facilityType" value="${options.facilityType ?? s.facilityType}" /></div>
  `;
}

function remainingSocFields() {
  return html`
    <div class="field"><label>记录时间：</label><input type="datetime-local" name="record_time" /></div>
    <div class="field"><label>组电压（V）：</label><input name="pack_voltage" value="340" /></div>
    <div class="field"><label>充电电流（A）：</label><input name="charge_current" value="-50" /></div>
    <div class="field"><label>最高单体电压（V）：</label><input name="max_cell_voltage" value="3.85" /></div>
    <div class="field"><label>最低单体电压（V）：</label><input name="min_cell_voltage" value="3.82" /></div>
    <div class="field"><label>最高温度（℃）：</label><input name="max_temperature" value="35" /></div>
    <div class="field"><label>最低温度（℃）：</label><input name="min_temperature" value="33" /></div>
    <div class="field"><label>可用能量（kW）：</label><input name="available_energy" value="20" /></div>
    <div class="field"><label>可用容量（Ah）：</label><input name="available_capacity" value="60" /></div>
  `;
}

function normalizeForm(form) {
  const payload = Object.fromEntries(new FormData(form).entries());
  const start = Number(payload.startTime);
  const end = Number(payload.endTime);
  if (Number.isFinite(start) && Number.isFinite(end)) {
    payload.duration_gap = String(end >= start ? end - start : end + 24 - start);
  }
  payload.is_weekend = ["Sat", "Sun"].includes(payload.weekday) ? "1" : "0";
  if (!payload.chargeTimeHrs && payload.duration_gap) payload.chargeTimeHrs = payload.duration_gap;
  return payload;
}

function renderPredictionDetails(result) {
  const parts = [];
  if (Array.isArray(result.distribution) && result.distribution.length) {
    parts.push(`<div class="prediction-detail">${result.distribution
      .map((row) => `${row.platform}: ${fmt(Number(row.probability || 0) * 100, 2)}%`)
      .join("　")}</div>`);
  }
  if (result.drivers) {
    parts.push(`<div class="prediction-detail">${Object.entries(result.drivers)
      .map(([key, value]) => `${key}: ${fmt(value, 3)}`)
      .join("　")}</div>`);
  }
  if (result.model_reference !== undefined) {
    parts.push(`<div class="prediction-detail">LightGBM参考值：${fmt(result.model_reference, 3)}</div>`);
  }
  if (Array.isArray(result.range_warnings) && result.range_warnings.length) {
    parts.push(`<div class="prediction-detail">超出训练范围：${result.range_warnings
      .map((row) => row.min !== undefined ? `${row.feature}=${fmt(row.value, 3)}（${fmt(row.min, 3)}-${fmt(row.max, 3)}）` : `${row.feature}=${row.value}`)
      .join("　")}</div>`);
  }
  return parts.join("");
}

async function submitPrediction(target, unitLabel, valueFormatter = (x) => fmt(x, 6)) {
  const form = document.getElementById("predictForm");
  const resultNode = document.getElementById("predictResult");
  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    resultNode.innerHTML = "正在预测...";
    const response = await fetch(`/api/custom/predict/${target}`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(normalizeForm(form)),
    });
    const result = await response.json();
    if (!response.ok || result.error) {
      resultNode.innerHTML = `预测失败：${result.error || response.statusText}`;
      return;
    }
    resultNode.innerHTML = `${unitLabel}<span class="prediction-value">${valueFormatter(result.prediction)}</span>${result.unit || ""}${renderPredictionDetails(result)}`;
  });
}

function renderPredictionPage(kind) {
  const config = {
    remainingSoc: {
      title: "预测剩余电量(SOC，State of Charge)",
      target: "remaining_soc",
      label: "预测剩余电量：",
      fields: remainingSocFields,
      formatter: (v) => fmt(v, 3),
    },
    chargeTime: {
      title: "预测充电时间",
      target: "charge_time",
      label: "预测充电时间：",
      fields: () => sessionPredictionFields({ kwhTotal: 9, chargingFees: 0.8, startTime: 15, endTime: 19, weekday: "Tue", platform: "android", stationId: 549414, locationId: 503205, facilityType: 3 }),
      formatter: (v) => fmt(v, 3),
    },
    fee: {
      title: "预测的充电费用",
      target: "fee",
      label: "预测充电费用：¥",
      fields: () => sessionPredictionFields({ includeChargingFees: false, kwhTotal: 8.5, startTime: 15, endTime: 17, weekday: "Tue", platform: "android", facilityType: 3 }),
      formatter: (v) => fmt(v, 3),
    },
    platform: {
      title: "预测充电平台的选用",
      target: "platform",
      label: "预测充电平台：",
      fields: () => sessionPredictionFields({ includeChargeTime: true, includeUserId: true, includePlatform: false, kwhTotal: 10.5, chargingFees: 0, chargeTimeHrs: 15, weekday: "Mon", userId: 50000000, stationId: 549414, locationId: 503205, facilityType: 3 }),
      formatter: (v) => String(v),
    },
  }[kind];

  page.innerHTML = html`
    <h3 class="section-title">${config.title}</h3>
    <form id="predictForm" class="form-wrap">${config.fields ? config.fields() : baseFields(config.extra)}</form>
    <div class="predict-actions"><button class="predict-button" form="predictForm" type="submit">开始预测</button></div>
    <div id="predictResult" class="prediction-result">${config.label}</div>
  `;
  submitPrediction(config.target, config.label, config.formatter);
}

function renderView(view) {
  renderNav(view);
  const renderers = {
    home: renderHome,
    frequency: renderFrequency,
    hourlySoc: renderHourlySoc,
    distribution: renderDistribution,
    rate: renderRate,
    performance: renderPerformance,
    remainingSoc: () => renderPredictionPage("remainingSoc"),
    chargeTime: () => renderPredictionPage("chargeTime"),
    fee: () => renderPredictionPage("fee"),
    platform: () => renderPredictionPage("platform"),
  };
  (renderers[view] || renderHome)();
}

async function boot() {
  page.innerHTML = `<div class="loading">正在读取 Hadoop/MapReduce 导入 MySQL 后的结果表...</div>`;
  try {
    const response = await fetch("/api/dashboard");
    const payload = await response.json();
    if (!response.ok) throw new Error(payload.error || "数据加载失败");
    dashboard = payload;
    renderView(getViewFromLocation());
  } catch (error) {
    page.innerHTML = `<div class="error">页面显示数据加载失败：${error.message}</div>`;
    renderNav(getViewFromLocation());
  }
}

window.addEventListener("popstate", () => renderView(getViewFromLocation()));
window.addEventListener("resize", () => {
  if (dashboard) renderView(getViewFromLocation());
});

boot();
