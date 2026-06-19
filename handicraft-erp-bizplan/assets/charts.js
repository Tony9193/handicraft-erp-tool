// assets/charts.js
(function() {
  var style = getComputedStyle(document.documentElement);
  var accent = style.getPropertyValue('--accent').trim();
  var accent2 = style.getPropertyValue('--accent2').trim();
  var ink = style.getPropertyValue('--ink').trim();
  var muted = style.getPropertyValue('--muted').trim();
  var rule = style.getPropertyValue('--rule').trim();
  var bg2 = style.getPropertyValue('--bg2').trim();

  // --- Chart 1: Market Size Trend ---
  var chartMarket = echarts.init(document.getElementById('chart-market-size'), null, { renderer: 'svg' });
  chartMarket.setOption({
    animation: false,
    tooltip: {
      trigger: 'axis',
      appendToBody: true,
      formatter: function(params) {
        return params[0].name + '<br/>市场规模：<strong>' + params[0].value + ' 亿元</strong>';
      }
    },
    grid: { left: '3%', right: '4%', bottom: '3%', top: '8%', containLabel: true },
    xAxis: {
      type: 'category',
      data: ['2019', '2020', '2021', '2022', '2023', '2024', '2025E', '2026E'],
      axisLine: { lineStyle: { color: rule } },
      axisTick: { show: false },
      axisLabel: { color: muted, fontSize: 12 }
    },
    yAxis: {
      type: 'value',
      name: '亿元',
      nameTextStyle: { color: muted, fontSize: 12 },
      axisLine: { show: false },
      axisTick: { show: false },
      splitLine: { lineStyle: { color: rule, type: 'dashed' } },
      axisLabel: { color: muted, fontSize: 12 }
    },
    series: [{
      type: 'bar',
      data: [1820, 1950, 2280, 2580, 3020, 3540, 4050, 4600],
      itemStyle: {
        color: function(params) {
          return params.dataIndex >= 6 ? accent2 : accent;
        },
        borderRadius: [4, 4, 0, 0]
      },
      barWidth: '50%',
      label: {
        show: true,
        position: 'top',
        color: ink,
        fontSize: 11,
        fontWeight: 600,
        formatter: '{c}'
      }
    }]
  });
  window.addEventListener('resize', function() { chartMarket.resize(); });

  // --- Chart 2: Revenue Forecast ---
  var chartRevenue = echarts.init(document.getElementById('chart-revenue'), null, { renderer: 'svg' });
  chartRevenue.setOption({
    animation: false,
    tooltip: {
      trigger: 'axis',
      appendToBody: true
    },
    legend: {
      data: ['订阅收入', '增值服务收入', '总成本'],
      bottom: 0,
      textStyle: { color: muted, fontSize: 12 }
    },
    grid: { left: '3%', right: '4%', bottom: '12%', top: '8%', containLabel: true },
    xAxis: {
      type: 'category',
      data: ['第一年', '第二年', '第三年'],
      axisLine: { lineStyle: { color: rule } },
      axisTick: { show: false },
      axisLabel: { color: ink, fontSize: 13, fontWeight: 600 }
    },
    yAxis: {
      type: 'value',
      name: '万元',
      nameTextStyle: { color: muted, fontSize: 12 },
      axisLine: { show: false },
      axisTick: { show: false },
      splitLine: { lineStyle: { color: rule, type: 'dashed' } },
      axisLabel: { color: muted, fontSize: 12 }
    },
    series: [
      {
        name: '订阅收入',
        type: 'bar',
        data: [12.6, 72, 243],
        itemStyle: { color: accent, borderRadius: [4, 4, 0, 0] },
        barGap: '20%',
        label: { show: true, position: 'top', color: ink, fontSize: 11, fontWeight: 600 }
      },
      {
        name: '增值服务收入',
        type: 'bar',
        data: [2, 15, 50],
        itemStyle: { color: accent2, borderRadius: [4, 4, 0, 0] },
        label: { show: true, position: 'top', color: ink, fontSize: 11, fontWeight: 600 }
      },
      {
        name: '总成本',
        type: 'line',
        data: [44.4, 72, 113],
        lineStyle: { color: muted, width: 2, type: 'dashed' },
        symbol: 'circle',
        symbolSize: 8,
        itemStyle: { color: muted, borderColor: '#fff', borderWidth: 2 },
        label: { show: true, position: 'top', color: muted, fontSize: 11, fontWeight: 600 }
      }
    ]
  });
  window.addEventListener('resize', function() { chartRevenue.resize(); });

  // --- Chart 3: Development Roadmap (Gantt-like horizontal bar) ---
  var chartRoadmap = echarts.init(document.getElementById('chart-roadmap'), null, { renderer: 'svg' });
  chartRoadmap.setOption({
    animation: false,
    tooltip: {
      trigger: 'item',
      appendToBody: true,
      formatter: function(params) {
        return params.name + '<br/>周期：第 ' + params.value[1] + ' - ' + params.value[2] + ' 个月';
      }
    },
    grid: { left: '20%', right: '5%', bottom: '3%', top: '3%', containLabel: false },
    xAxis: {
      type: 'value',
      min: 0,
      max: 10,
      interval: 1,
      name: '月份',
      nameTextStyle: { color: muted, fontSize: 12 },
      axisLine: { lineStyle: { color: rule } },
      axisTick: { show: false },
      splitLine: { lineStyle: { color: rule, type: 'dashed' } },
      axisLabel: { color: muted, fontSize: 12, formatter: '第{value}月' }
    },
    yAxis: {
      type: 'category',
      data: ['Phase 4\n商业化+规模化', 'Phase 3\n扩展+打磨', 'Phase 2\n平台对接+提醒', 'Phase 1\nMVP核心搭建'],
      axisLine: { lineStyle: { color: rule } },
      axisTick: { show: false },
      axisLabel: { color: ink, fontSize: 12, fontWeight: 600, lineHeight: 18 }
    },
    series: [{
      type: 'bar',
      data: [
        { name: 'Phase 1: MVP核心搭建', value: [0, 1, 4] },
        { name: 'Phase 2: 平台对接+提醒', value: [1, 4, 6] },
        { name: 'Phase 3: 扩展+打磨', value: [2, 6, 8] },
        { name: 'Phase 4: 商业化+规模化', value: [3, 8, 10] }
      ],
      encode: { x: [1, 2], y: 0 },
      itemStyle: {
        color: function(params) {
          var colors = [accent, accent2, accent + 'BB', accent2 + 'BB'];
          return colors[params.dataIndex];
        },
        borderRadius: [4, 4, 4, 4]
      },
      barWidth: '50%',
      label: {
        show: true,
        position: 'inside',
        color: '#fff',
        fontSize: 10,
        fontWeight: 600,
        formatter: function(params) {
          var v = params.value;
          return '第' + v[1] + '-' + v[2] + '月';
        }
      }
    }]
  });
  window.addEventListener('resize', function() { chartRoadmap.resize(); });

})();