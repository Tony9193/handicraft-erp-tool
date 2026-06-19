(function() {
  'use strict';

  var API_BASE = document.documentElement.dataset.apiBase || '';
  var style = getComputedStyle(document.documentElement);
  var accent = style.getPropertyValue('--accent').trim();
  var accentLight = style.getPropertyValue('--accent-light').trim();
  var accent2 = style.getPropertyValue('--accent2').trim();
  var accent2Light = style.getPropertyValue('--accent2-light').trim();
  var success = style.getPropertyValue('--success').trim();
  var warning = style.getPropertyValue('--warning').trim();
  var danger = style.getPropertyValue('--danger').trim();
  var ink = style.getPropertyValue('--ink').trim();
  var muted = style.getPropertyValue('--muted').trim();
  var rule = style.getPropertyValue('--rule').trim();
  var bg2 = style.getPropertyValue('--surface-2').trim();

  var statusChart, weeklyChart, sourceChart, productChart, productDashboardChart, costAnalysisChart;

  function fetchJSON(url) {
    return fetch(url, { mode: 'cors' }).then(function(res) {
      return res.text().then(function(text) {
        if (!res.ok) {
          throw new Error('HTTP ' + res.status + ': ' + text);
        }
        try {
          return JSON.parse(text);
        } catch (e) {
          throw new Error('JSON 解析失败: ' + text);
        }
      });
    });
  }

  function initStatusChart(data) {
    var el = document.getElementById('chart-order-status');
    if (!el) return;
    if (statusChart) { statusChart.dispose(); }
    statusChart = echarts.init(el, null, { renderer: 'svg' });
    statusChart.setOption({
      animation: false,
      tooltip: { trigger: 'item', appendToBody: true, formatter: '{b}: {c} ({d}%)' },
      legend: { bottom: 0, left: 'center', itemWidth: 10, itemHeight: 10, textStyle: { color: muted, fontSize: 12 } },
      series: [{
        type: 'pie', radius: ['45%', '70%'], center: ['50%', '45%'], avoidLabelOverlap: true,
        itemStyle: { borderRadius: 8, borderColor: '#fff', borderWidth: 2 },
        label: { show: true, formatter: '{b}\n{c}', color: ink, fontSize: 12, fontWeight: 600 },
        labelLine: { lineStyle: { color: rule } },
        data: data,
        color: [accent2, success, warning, accent, danger]
      }]
    });
  }

  function initWeeklyChart(data) {
    var el = document.getElementById('chart-weekly-orders');
    if (!el) return;
    if (weeklyChart) { weeklyChart.dispose(); }
    weeklyChart = echarts.init(el, null, { renderer: 'svg' });
    weeklyChart.setOption({
      animation: false,
      tooltip: {
        trigger: 'axis', appendToBody: true, backgroundColor: '#fff', borderColor: rule,
        textStyle: { color: ink },
        axisPointer: { type: 'shadow', shadowStyle: { color: 'rgba(198, 123, 92, 0.08)' } }
      },
      legend: { top: 0, right: 0, textStyle: { color: muted, fontSize: 12 } },
      grid: { top: 30, right: 20, bottom: 30, left: 40, containLabel: true },
      xAxis: {
        type: 'category', data: data.days,
        axisLine: { lineStyle: { color: rule } }, axisTick: { show: false },
        axisLabel: { color: muted, fontSize: 12 }
      },
      yAxis: {
        type: 'value', minInterval: 1,
        splitLine: { lineStyle: { color: bg2, type: 'dashed' } },
        axisLabel: { color: muted, fontSize: 12 }
      },
      series: [
        {
          name: '新订单', type: 'bar', barWidth: '40%', data: data.new_orders,
          itemStyle: { color: accent, borderRadius: [6, 6, 0, 0] },
          emphasis: { itemStyle: { color: accentLight } }
        },
        {
          name: '已完成', type: 'line', smooth: true, data: data.completed,
          lineStyle: { color: accent2, width: 3 },
          itemStyle: { color: accent2, borderWidth: 2, borderColor: '#fff' },
          areaStyle: {
            color: {
              type: 'linear', x: 0, y: 0, x2: 0, y2: 1,
              colorStops: [
                { offset: 0, color: accent2Light + '40' },
                { offset: 1, color: accent2Light + '05' }
              ]
            }
          }
        }
      ]
    });
  }

  function initSourceChart(data) {
    var el = document.getElementById('chart-source-dist');
    if (!el) return;
    if (sourceChart) { sourceChart.dispose(); }
    sourceChart = echarts.init(el, null, { renderer: 'svg' });
    sourceChart.setOption({
      animation: false,
      tooltip: { trigger: 'item', appendToBody: true, formatter: '{b}: {c} ({d}%)' },
      legend: { bottom: 0, left: 'center', itemWidth: 10, itemHeight: 10, textStyle: { color: muted, fontSize: 12 } },
      series: [{
        type: 'pie', radius: ['40%', '65%'], center: ['50%', '45%'],
        itemStyle: { borderRadius: 6, borderColor: '#fff', borderWidth: 2 },
        label: { show: true, formatter: '{b}: {c}', color: ink, fontSize: 11 },
        labelLine: { lineStyle: { color: rule } },
        data: data,
        color: [accent, accent2, success, warning, danger, accentLight, accent2Light]
      }]
    });
  }

  function initProductChart(data) {
    var el = document.getElementById('chart-product-dist');
    if (!el) return;
    if (productChart) { productChart.dispose(); }
    productChart = echarts.init(el, null, { renderer: 'svg' });
    productChart.setOption({
      animation: false,
      tooltip: { trigger: 'item', appendToBody: true, formatter: '{b}: {c} ({d}%)' },
      legend: { bottom: 0, left: 'center', itemWidth: 10, itemHeight: 10, textStyle: { color: muted, fontSize: 12 } },
      series: [{
        type: 'pie', radius: ['40%', '65%'], center: ['50%', '45%'],
        itemStyle: { borderRadius: 6, borderColor: '#fff', borderWidth: 2 },
        label: { show: true, formatter: '{b}: {c}', color: ink, fontSize: 11 },
        labelLine: { lineStyle: { color: rule } },
        data: data,
        color: [accent2, accent, success, warning, danger, accentLight, accent2Light]
      }]
    });
  }

  function initProductDashboardChart(data) {
    var el = document.getElementById('pd-status-chart');
    if (!el) return;
    if (productDashboardChart) { productDashboardChart.dispose(); }
    productDashboardChart = echarts.init(el, null, { renderer: 'svg' });
    productDashboardChart.setOption({
      animation: false,
      tooltip: { trigger: 'item', appendToBody: true, formatter: '{b}: {c} ({d}%)' },
      legend: { bottom: 0, left: 'center', itemWidth: 10, itemHeight: 10, textStyle: { color: muted, fontSize: 12 } },
      series: [{
        type: 'pie', radius: ['45%', '70%'], center: ['50%', '45%'], avoidLabelOverlap: true,
        itemStyle: { borderRadius: 8, borderColor: '#fff', borderWidth: 2 },
        label: { show: true, formatter: '{b}\n{c}', color: ink, fontSize: 12, fontWeight: 600 },
        labelLine: { lineStyle: { color: rule } },
        data: data,
        color: [accent2, success, warning, accent, danger]
      }]
    });
  }

  // 兼容多种成本分析数据格式：
  //   { categories: [...], costs: [...], revenues: [...], profits: [...] }
  //   { categories: [...], series: [{ name, data }, ...] }
  //   [{ category, cost, revenue, profit }, ...]
  function initCostAnalysisChart(data) {
    var el = document.getElementById('chart-cost-analysis');
    if (!el) return;
    if (!data) return;

    var categories = [];
    var costData = [];
    var revenueData = [];
    var profitData = [];

    if (Array.isArray(data)) {
      // 数组形式：[{ category, cost, revenue, profit }, ...]
      data.forEach(function(item) {
        categories.push(item.category || item.name || item.product || '-');
        costData.push(item.cost || item.material_cost || 0);
        revenueData.push(item.revenue || item.price || item.selling_price || 0);
        profitData.push(item.profit || item.gross_profit || 0);
      });
    } else if (data.categories) {
      // 对象形式：{ categories, costs, revenues, profits }
      categories = data.categories.slice();
      costData = (data.costs || data.cost || []).slice();
      revenueData = (data.revenues || data.revenue || data.prices || []).slice();
      profitData = (data.profits || data.profit || []).slice();
    } else if (data.series && Array.isArray(data.series)) {
      // 对象形式：{ categories, series: [{ name, data }] }
      categories = (data.categories || []).slice();
      data.series.forEach(function(s) {
        var name = (s.name || '').toLowerCase();
        if (name.indexOf('cost') >= 0 || name.indexOf('成本') >= 0) costData = s.data.slice();
        else if (name.indexOf('revenue') >= 0 || name.indexOf('售价') >= 0 || name.indexOf('price') >= 0) revenueData = s.data.slice();
        else if (name.indexOf('profit') >= 0 || name.indexOf('毛利') >= 0) profitData = s.data.slice();
      });
    }

    if (costAnalysisChart) { costAnalysisChart.dispose(); }
    costAnalysisChart = echarts.init(el, null, { renderer: 'svg' });
    costAnalysisChart.setOption({
      animation: false,
      tooltip: {
        trigger: 'axis', appendToBody: true, backgroundColor: '#fff', borderColor: rule,
        textStyle: { color: ink },
        axisPointer: { type: 'shadow', shadowStyle: { color: 'rgba(198, 123, 92, 0.08)' } },
        valueFormatter: function(v) { return v; }
      },
      legend: { top: 0, right: 0, textStyle: { color: muted, fontSize: 12 } },
      grid: { top: 40, right: 20, bottom: 30, left: 50, containLabel: true },
      xAxis: {
        type: 'category', data: categories,
        axisLine: { lineStyle: { color: rule } }, axisTick: { show: false },
        axisLabel: { color: muted, fontSize: 12, interval: 0, rotate: categories.length > 6 ? 30 : 0 }
      },
      yAxis: {
        type: 'value',
        splitLine: { lineStyle: { color: bg2, type: 'dashed' } },
        axisLabel: { color: muted, fontSize: 12 }
      },
      series: [
        {
          name: '物料成本', type: 'bar', barGap: '10%', barCategoryGap: '40%', data: costData,
          itemStyle: { color: danger, borderRadius: [4, 4, 0, 0] },
          emphasis: { itemStyle: { color: danger } }
        },
        {
          name: '售价', type: 'bar', data: revenueData,
          itemStyle: { color: accent, borderRadius: [4, 4, 0, 0] },
          emphasis: { itemStyle: { color: accentLight } }
        },
        {
          name: '毛利', type: 'bar', data: profitData,
          itemStyle: { color: success, borderRadius: [4, 4, 0, 0] },
          emphasis: { itemStyle: { color: success } }
        }
      ]
    });
  }

  function loadCharts() {
    fetchJSON(API_BASE + '/dashboard/order-status').then(initStatusChart).catch(function(err) {
      console.error('加载订单状态分布失败:', err);
    });
    fetchJSON(API_BASE + '/dashboard/weekly-trend').then(initWeeklyChart).catch(function(err) {
      console.error('加载本周趋势失败:', err);
    });
  }

  window.addEventListener('resize', function() {
    if (statusChart) statusChart.resize();
    if (weeklyChart) weeklyChart.resize();
    if (sourceChart) sourceChart.resize();
    if (productChart) productChart.resize();
    if (productDashboardChart) productDashboardChart.resize();
    if (costAnalysisChart) costAnalysisChart.resize();
  });

  window.addEventListener('refresh-charts', loadCharts);

  window.addEventListener('refresh-reports', function(e) {
    var data = e.detail;
    if (data && data.source_distribution) initSourceChart(data.source_distribution);
    if (data && data.product_distribution) initProductChart(data.product_distribution);
  });

  window.addEventListener('refresh-product-dashboard', function(e) {
    var data = e.detail;
    if (data) initProductDashboardChart(data);
  });

  window.addEventListener('refresh-cost-analysis', function(e) {
    var data = e.detail;
    if (data) initCostAnalysisChart(data);
  });

  document.addEventListener('DOMContentLoaded', loadCharts);
})();
