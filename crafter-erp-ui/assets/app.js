(function() {
  'use strict';

  // ════════════════════════════════════════════════════════════════════
  // 基础设施层 (Task 13)
  // ════════════════════════════════════════════════════════════════════

  var API_BASE = document.documentElement.dataset.apiBase || 'http://localhost:8000/api';

  var STATUS_LABELS = {
    pending: '待开始',
    in_progress: '制作中',
    completed: '已完成',
    shipped: '已发货',
    cancelled: '已取消'
  };

  var STEP_STATUS_LABELS = {
    pending: '待开始',
    in_progress: '进行中',
    completed: '已完成',
    skipped: '已跳过'
  };

  var productsCache = [];
  var currentAdjustMaterialId = null;
  var selectedCsvFile = null;
  var ordersPage = 1;
  var ordersPageSize = 20;
  var ordersSearchTimer = null;
  var selectedOrderIds = [];
  var currentEditProductId = null;
  var notificationPollTimer = null;

  // ── HTTP 工具 ──
  function fetchJSON(url, options) {
    options = options || {};
    options.mode = 'cors';
    if (options.body && typeof options.body === 'object' && !(options.body instanceof FormData)) {
      options.headers = options.headers || {};
      options.headers['Content-Type'] = 'application/json';
      options.body = JSON.stringify(options.body);
    }
    return fetch(url, options).then(function(res) {
      return res.text().then(function(text) {
        if (!res.ok) {
          var errMsg = 'HTTP ' + res.status;
          try {
            var errData = JSON.parse(text);
            if (errData.detail) errMsg = formatError(errData.detail);
            else if (errData.message) errMsg = formatError(errData.message);
            else errMsg = formatError(errData);
          } catch (e) {
            if (text) errMsg = text.substring(0, 200);
          }
          throw new Error(errMsg);
        }
        try {
          return JSON.parse(text);
        } catch (e) {
          throw new Error('JSON 解析失败，原始内容: ' + text.substring(0, 200));
        }
      });
    }).catch(function(err) {
      var msg = formatError(err);
      if (msg === 'Failed to fetch') msg = '无法连接后端服务，请确认已运行 start-erp.bat';
      throw new Error(msg);
    });
  }

  function postJSON(url, body) {
    return fetchJSON(url, { method: 'POST', body: body });
  }

  function putJSON(url, body) {
    return fetchJSON(url, { method: 'PUT', body: body });
  }

  function deleteJSON(url) {
    return fetchJSON(url, { method: 'DELETE' });
  }

  // ── 通用工具 ──
  function escapeHtml(text) {
    if (text === null || text === undefined) return '';
    return String(text)
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;');
  }

  function formatError(err) {
    if (err === null || err === undefined) return '未知错误';
    if (typeof err === 'string') return err;
    if (err instanceof Error) return err.message || '未知错误';
    if (typeof err === 'object') {
      if (err.message && typeof err.message === 'string') return err.message;
      if (err.detail && typeof err.detail === 'string') return err.detail;
      if (err.detail && typeof err.detail === 'object') return formatError(err.detail);
      try { return JSON.stringify(err); } catch (e) { return String(err); }
    }
    return String(err);
  }

  function formatDate(iso) {
    if (!iso) return '-';
    var d = new Date(iso);
    if (isNaN(d.getTime())) return iso;
    return d.getFullYear() + '-' +
      String(d.getMonth() + 1).padStart(2, '0') + '-' +
      String(d.getDate()).padStart(2, '0') + ' ' +
      String(d.getHours()).padStart(2, '0') + ':' +
      String(d.getMinutes()).padStart(2, '0');
  }

  function formatDateShort(iso) {
    if (!iso) return '-';
    var d = new Date(iso);
    if (isNaN(d.getTime())) return iso;
    return d.getFullYear() + '-' +
      String(d.getMonth() + 1).padStart(2, '0') + '-' +
      String(d.getDate()).padStart(2, '0');
  }

  function generateOrderNumber() {
    var now = new Date();
    var pad = function(n) { return String(n).padStart(2, '0'); };
    return 'ORD-' + now.getFullYear() + pad(now.getMonth() + 1) + pad(now.getDate()) + '-' +
      pad(now.getHours()) + pad(now.getMinutes()) + pad(now.getSeconds());
  }

  function getStatusBadgeClass(status) {
    return 'badge-' + status;
  }

  function pad2(n) { return String(n).padStart(2, '0'); }

  // 规范化列表数据：兼容数组和分页对象格式
  function normalizeList(data) {
    if (Array.isArray(data)) return data;
    if (data && Array.isArray(data.items)) return data.items;
    if (data && Array.isArray(data.data)) return data.data;
    return [];
  }

  // 防抖
  function debounce(fn, delay) {
    var timer = null;
    return function() {
      var ctx = this;
      var args = arguments;
      if (timer) clearTimeout(timer);
      timer = setTimeout(function() { fn.apply(ctx, args); }, delay);
    };
  }

  // 显示加载中
  window.showLoading = function(container) {
    if (!container) return;
    container.innerHTML = '<div style="text-align:center;padding:2rem;color:var(--muted);">加载中...</div>';
  };

  // 隐藏加载中
  window.hideLoading = function(container) {
    if (!container) return;
    container.innerHTML = '';
  };

  // 判断订单是否逾期
  function isOrderOverdue(order) {
    if (!order.due_date) return false;
    if (order.status === 'completed' || order.status === 'shipped' || order.status === 'cancelled') return false;
    return new Date(order.due_date) < new Date();
  }

  // 下载 CSV
  function downloadCSV(content, filename) {
    var blob = new Blob(['\ufeff' + content], { type: 'text/csv;charset=utf-8;' });
    var url = URL.createObjectURL(blob);
    var link = document.createElement('a');
    link.href = url;
    link.download = filename;
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
    URL.revokeObjectURL(url);
  }

  // ── Toast ──
  window.showToast = function(message, type) {
    var toast = document.createElement('div');
    toast.style.cssText = 'position:fixed;top:20px;right:20px;z-index:10000;padding:12px 20px;border-radius:10px;background:' +
      (type === 'error' ? 'var(--danger)' : (type === 'success' ? 'var(--success)' : 'var(--accent)')) +
      ';color:white;font-weight:700;box-shadow:0 4px 16px rgba(0,0,0,0.15);transition:opacity 0.3s;';
    toast.textContent = message;
    document.body.appendChild(toast);
    setTimeout(function() {
      toast.style.opacity = '0';
      setTimeout(function() { toast.remove(); }, 300);
    }, 2500);
  };

  // ════════════════════════════════════════════════════════════════════
  // 视图切换 (Task 14)
  // ════════════════════════════════════════════════════════════════════

  function switchView(viewName) {
    document.querySelectorAll('.view').forEach(function(v) { v.classList.remove('active'); });
    var target = document.getElementById('view-' + viewName);
    if (target) target.classList.add('active');

    document.querySelectorAll('.nav-item').forEach(function(item) {
      if (item.dataset.view === viewName) item.classList.add('active');
      else item.classList.remove('active');
    });

    if (viewName === 'dashboard') refreshDashboard();
    else if (viewName === 'orders') loadOrdersView();
    else if (viewName === 'steps') loadAllSteps();
    else if (viewName === 'materials') loadAllMaterials();
    else if (viewName === 'products') loadAllProducts();
    else if (viewName === 'product-dashboard') loadProductDashboard();
    else if (viewName === 'kanban') loadKanban();
    else if (viewName === 'reports') loadReports();
    else if (viewName === 'settings') loadSettings();
  }

  // ════════════════════════════════════════════════════════════════════
  // 弹窗
  // ════════════════════════════════════════════════════════════════════

  function openModal(id) {
    var modal = document.getElementById(id);
    if (modal) {
      if (id === 'modal-import') resetCsvImportModal();
      modal.classList.add('active');
    }
  }

  function closeModal(id) {
    var modal = document.getElementById(id);
    if (modal) {
      modal.classList.remove('active');
      if (id === 'modal-import') resetCsvImportModal();
    }
  }

  function bindModals() {
    var btnCreate = document.getElementById('btn-create');
    if (btnCreate) btnCreate.addEventListener('click', function() {
      populateProductSelect('create-product');
      openModal('modal-create');
    });

    var btnCreateFromOrders = document.getElementById('btn-create-from-orders');
    if (btnCreateFromOrders) btnCreateFromOrders.addEventListener('click', function() {
      populateProductSelect('create-product');
      openModal('modal-create');
    });

    var btnImport = document.getElementById('btn-import');
    if (btnImport) btnImport.addEventListener('click', function() {
      openModal('modal-import');
    });

    var btnCreateMaterial = document.getElementById('btn-create-material');
    if (btnCreateMaterial) btnCreateMaterial.addEventListener('click', function() {
      openModal('modal-material-create');
    });

    var btnCreateProductTemplate = document.getElementById('btn-create-product-template');
    if (btnCreateProductTemplate) btnCreateProductTemplate.addEventListener('click', function() {
      openModal('modal-product-create');
    });

    var btnCreateProduct = document.getElementById('btn-create-product');
    if (btnCreateProduct) btnCreateProduct.addEventListener('click', function() {
      openModal('modal-product-create');
    });

    document.querySelectorAll('[data-close-modal]').forEach(function(btn) {
      btn.addEventListener('click', function() {
        var modal = btn.closest('.modal-overlay');
        if (modal) modal.classList.remove('active');
      });
    });

    document.querySelectorAll('.modal-overlay').forEach(function(overlay) {
      overlay.addEventListener('click', function(e) {
        if (e.target === overlay) overlay.classList.remove('active');
      });
    });
  }

  // ════════════════════════════════════════════════════════════════════
  // 品类缓存
  // ════════════════════════════════════════════════════════════════════

  function loadProducts() {
    return fetchJSON(API_BASE + '/products').then(function(data) {
      var products = normalizeList(data);
      productsCache = products;
      return products;
    }).catch(function(err) {
      console.error('加载品类失败:', err);
      productsCache = [];
      return [];
    });
  }

  function populateProductSelect(selectId) {
    var select = document.getElementById(selectId);
    if (!select) return;
    function fill(products) {
      select.innerHTML = '<option value="">请选择品类</option>' +
        products.map(function(p) {
          return '<option value="' + p.id + '">' + escapeHtml(p.name) + '</option>';
        }).join('');
    }
    if (productsCache.length > 0) fill(productsCache);
    else loadProducts().then(fill).catch(function() {
      select.innerHTML = '<option value="">加载失败</option>';
    });
  }

  function populateProductFilter(selectId) {
    var select = document.getElementById(selectId);
    if (!select) return;
    function fill(products) {
      select.innerHTML = '<option value="">全部品类</option>' +
        products.map(function(p) {
          return '<option value="' + p.id + '">' + escapeHtml(p.name) + '</option>';
        }).join('');
    }
    if (productsCache.length > 0) fill(productsCache);
    else loadProducts().then(fill).catch(function() {
      select.innerHTML = '<option value="">全部品类</option>';
    });
  }

  // ════════════════════════════════════════════════════════════════════
  // CRUD 表单 (Task 21)
  // ════════════════════════════════════════════════════════════════════

  function bindForms() {
    // 创建订单
    var createForm = document.getElementById('form-create-order');
    if (createForm) createForm.addEventListener('submit', function(e) {
      e.preventDefault();
      var formData = new FormData(createForm);
      var data = {
        product_id: parseInt(formData.get('product_id'), 10),
        order_number: formData.get('order_number') || generateOrderNumber(),
        customer_name: formData.get('customer_name'),
        customer_contact: formData.get('customer_contact') || null,
        quantity: parseInt(formData.get('quantity'), 10) || 1,
        source: formData.get('source') || '手动录入',
        notes: formData.get('notes') || null
      };
      if (!data.product_id) { window.showToast('请选择手工艺品品类', 'error'); return; }
      if (!data.customer_name) { window.showToast('请填写客户姓名', 'error'); return; }

      postJSON(API_BASE + '/orders', data).then(function(result) {
        window.showToast('订单创建成功：' + result.order_number, 'success');
        createForm.reset();
        closeModal('modal-create');
        refreshDashboard();
        if (document.getElementById('view-orders').classList.contains('active')) loadOrdersView();
      }).catch(function(err) { window.showToast('创建失败：' + formatError(err), 'error'); });
    });

    // 创建品类
    var productCreateForm = document.getElementById('form-product-create');
    if (productCreateForm) productCreateForm.addEventListener('submit', function(e) {
      e.preventDefault();
      var formData = new FormData(productCreateForm);
      var stepsRaw = formData.get('steps') || '';
      var steps = stepsRaw.split(',').map(function(s) { return s.trim(); }).filter(function(s) { return s.length > 0; });
      var data = {
        name: formData.get('name'),
        description: formData.get('description') || null,
        default_steps: steps
      };
      if (!data.name) { window.showToast('请填写品类名称', 'error'); return; }

      postJSON(API_BASE + '/products', data).then(function(result) {
        window.showToast('品类创建成功', 'success');
        productCreateForm.reset();
        closeModal('modal-product-create');
        loadProducts();
        if (document.getElementById('view-products').classList.contains('active')) loadAllProducts();
        if (document.getElementById('view-settings').classList.contains('active')) loadSettings();
      }).catch(function(err) { window.showToast('创建失败：' + formatError(err), 'error'); });
    });

    // 编辑品类
    var productEditForm = document.getElementById('form-product-edit');
    if (productEditForm) productEditForm.addEventListener('submit', function(e) {
      e.preventDefault();
      var formData = new FormData(productEditForm);
      var productId = formData.get('id');
      var stepsRaw = formData.get('steps') || '';
      var steps = stepsRaw.split(',').map(function(s) { return s.trim(); }).filter(function(s) { return s.length > 0; });
      var data = {
        name: formData.get('name'),
        description: formData.get('description') || null,
        default_steps: steps
      };
      if (!data.name) { window.showToast('请填写品类名称', 'error'); return; }
      if (!productId) { window.showToast('缺少品类ID', 'error'); return; }

      putJSON(API_BASE + '/products/' + productId, data).then(function() {
        window.showToast('品类更新成功', 'success');
        closeModal('modal-product-edit');
        loadProducts();
        if (document.getElementById('view-products').classList.contains('active')) loadAllProducts();
        if (document.getElementById('view-settings').classList.contains('active')) loadSettings();
      }).catch(function(err) { window.showToast('更新失败：' + formatError(err), 'error'); });
    });

    // 创建物料
    var materialCreateForm = document.getElementById('form-material-create');
    if (materialCreateForm) materialCreateForm.addEventListener('submit', function(e) {
      e.preventDefault();
      var formData = new FormData(materialCreateForm);
      var data = {
        name: formData.get('name'),
        unit: formData.get('unit') || '个',
        stock: parseFloat(formData.get('stock')) || 0,
        low_stock_threshold: parseFloat(formData.get('low_stock_threshold')) || 10,
        unit_price: parseFloat(formData.get('unit_price')) || null
      };
      if (!data.name) { window.showToast('请填写物料名称', 'error'); return; }

      postJSON(API_BASE + '/materials', data).then(function() {
        window.showToast('物料创建成功', 'success');
        materialCreateForm.reset();
        closeModal('modal-material-create');
        loadAllMaterials();
        loadMaterials();
      }).catch(function(err) { window.showToast('创建失败：' + formatError(err), 'error'); });
    });

    // 物料库存调整确认
    var btnConfirmAdjust = document.getElementById('btn-confirm-adjust');
    if (btnConfirmAdjust) btnConfirmAdjust.addEventListener('click', function() {
      var deltaInput = document.getElementById('adjust-delta');
      var delta = parseFloat(deltaInput ? deltaInput.value : NaN);
      if (isNaN(delta) || delta === 0) { window.showToast('请输入非零调整数量', 'error'); return; }
      if (!currentAdjustMaterialId) { window.showToast('未选择物料', 'error'); return; }

      postJSON(API_BASE + '/materials/' + currentAdjustMaterialId + '/stock', { delta: delta }).then(function(result) {
        window.showToast('库存调整成功，当前库存：' + result.stock, 'success');
        closeModal('modal-material-adjust');
        loadAllMaterials();
        loadMaterials();
        loadStats();
      }).catch(function(err) { window.showToast('调整失败：' + formatError(err), 'error'); });
    });
  }

  // ════════════════════════════════════════════════════════════════════
  // CSV 批量导入
  // ════════════════════════════════════════════════════════════════════

  function resetCsvImportModal() {
    selectedCsvFile = null;
    var dropZone = document.getElementById('csv-drop-zone');
    if (dropZone) dropZone.classList.remove('dragover');
    var fileNameEl = document.getElementById('csv-file-name');
    if (fileNameEl) fileNameEl.textContent = '';
    var fileInput = document.getElementById('csv-file-input');
    if (fileInput) fileInput.value = '';
    var resultEl = document.getElementById('csv-import-result');
    if (resultEl) {
      resultEl.style.display = 'none';
      resultEl.className = 'csv-import-result';
      resultEl.innerHTML = '';
    }
    var startBtn = document.getElementById('btn-start-csv-import');
    if (startBtn) {
      startBtn.disabled = true;
      startBtn.textContent = '开始导入';
    }
  }

  function setSelectedCsvFile(file) {
    if (!file) return;
    selectedCsvFile = file;
    var fileNameEl = document.getElementById('csv-file-name');
    if (fileNameEl) fileNameEl.textContent = file.name;
    var startBtn = document.getElementById('btn-start-csv-import');
    if (startBtn) startBtn.disabled = false;
    var resultEl = document.getElementById('csv-import-result');
    if (resultEl) {
      resultEl.style.display = 'none';
      resultEl.innerHTML = '';
    }
  }

  function bindCsvImport() {
    var dropZone = document.getElementById('csv-drop-zone');
    var fileInput = document.getElementById('csv-file-input');
    var startBtn = document.getElementById('btn-start-csv-import');
    var templateBtn = document.getElementById('btn-download-csv-template');

    if (dropZone) {
      dropZone.addEventListener('click', function() {
        if (fileInput) fileInput.click();
      });
      dropZone.addEventListener('dragover', function(e) {
        e.preventDefault();
        e.stopPropagation();
        dropZone.classList.add('dragover');
      });
      dropZone.addEventListener('dragleave', function(e) {
        e.preventDefault();
        e.stopPropagation();
        dropZone.classList.remove('dragover');
      });
      dropZone.addEventListener('drop', function(e) {
        e.preventDefault();
        e.stopPropagation();
        dropZone.classList.remove('dragover');
        var files = e.dataTransfer.files;
        if (files && files.length > 0) setSelectedCsvFile(files[0]);
      });
    }

    if (fileInput) {
      fileInput.addEventListener('click', function(e) {
        e.stopPropagation();
      });
      fileInput.addEventListener('change', function(e) {
        var files = e.target.files;
        if (files && files.length > 0) setSelectedCsvFile(files[0]);
      });
    }

    if (startBtn) {
      startBtn.addEventListener('click', function() {
        startCsvImport();
      });
    }

    if (templateBtn) {
      templateBtn.addEventListener('click', function(e) {
        e.preventDefault();
        downloadCsvTemplate();
      });
    }
  }

  function startCsvImport() {
    if (!selectedCsvFile) {
      window.showToast('请先选择 CSV 文件', 'error');
      return;
    }
    var resultEl = document.getElementById('csv-import-result');
    var startBtn = document.getElementById('btn-start-csv-import');
    if (startBtn) {
      startBtn.disabled = true;
      startBtn.textContent = '导入中...';
    }
    if (resultEl) {
      resultEl.style.display = 'block';
      resultEl.className = 'csv-import-result';
      resultEl.innerHTML = '<div class="loading-spinner">正在导入，请稍候...</div>';
    }

    var formData = new FormData();
    formData.append('file', selectedCsvFile);

    fetch(API_BASE + '/orders/import-csv', { method: 'POST', body: formData, mode: 'cors' })
      .then(function(res) {
        return res.text().then(function(text) {
          if (!res.ok) {
            var errMsg = 'HTTP ' + res.status;
            try {
              var errData = JSON.parse(text);
              if (errData.detail) errMsg = errData.detail;
            } catch (ex) {
              if (text) errMsg = text.substring(0, 200);
            }
            throw new Error(errMsg);
          }
          try {
            return JSON.parse(text);
          } catch (ex) {
            return { success_count: 0, failed_count: 0, message: text };
          }
        });
      })
      .then(function(data) {
        renderCsvImportResult(data);
        var failures = data.failures || data.errors || data.failed_details || [];
        if (!Array.isArray(failures)) failures = [];
        if (failures.length === 0) {
          window.showToast('CSV 导入成功：' + (data.success_count || data.success || 0) + ' 条', 'success');
          setTimeout(function() {
            closeModal('modal-import');
            loadOrdersView();
          }, 1200);
        } else {
          if (startBtn) {
            startBtn.disabled = false;
            startBtn.textContent = '重新导入';
          }
        }
      })
      .catch(function(err) {
        var displayMsg = err.message || '';
        if (displayMsg === 'Failed to fetch') {
          displayMsg = '无法连接后端服务，请确认已运行 start-erp.bat 且后端正常启动';
        }
        if (resultEl) {
          resultEl.style.display = 'block';
          resultEl.className = 'csv-import-result error';
          resultEl.innerHTML = '<div class="csv-result-title">导入失败</div><div>' + escapeHtml(displayMsg) + '</div>';
        }
        if (startBtn) {
          startBtn.disabled = false;
          startBtn.textContent = '开始导入';
        }
        window.showToast('CSV 导入失败：' + displayMsg, 'error');
      });
  }

  function renderCsvImportResult(data) {
    var resultEl = document.getElementById('csv-import-result');
    if (!resultEl) return;
    var successCount = data.success_count || data.success || 0;
    var failedCount = data.failed_count || data.failed || 0;
    var failures = data.failures || data.errors || data.failed_details || [];
    if (!Array.isArray(failures)) failures = [];
    var warnings = data.warnings || data.stock_warnings || [];
    if (!Array.isArray(warnings)) warnings = [];
    var hasFailures = failures.length > 0;
    resultEl.style.display = 'block';
    resultEl.className = 'csv-import-result' + (hasFailures ? ' error' : ' success');

    var html = '<div class="csv-result-title">' + (hasFailures ? '导入完成（部分失败）' : '导入成功') + '</div>' +
      '<div class="csv-result-counts">成功：' + successCount + ' 条　失败：' + failedCount + ' 条</div>';

    if (warnings.length > 0) {
      html += '<div style="margin-bottom:0.5rem;font-weight:700;color:var(--warning);">库存预警</div><ul class="csv-warning-list">';
      warnings.forEach(function(w) {
        html += '<li>' + escapeHtml(typeof w === 'string' ? w : (w.message || w.text || JSON.stringify(w))) + '</li>';
      });
      html += '</ul>';
    }

    if (failures.length > 0) {
      html += '<div style="margin-bottom:0.5rem;font-weight:700;">失败明细</div>' +
        '<div class="table-wrap"><table class="csv-fail-table"><thead><tr><th>行号</th><th>原因</th></tr></thead><tbody>';
      failures.forEach(function(f) {
        var rowNum = f.row_number || f.row || f.line || '-';
        var reason = f.reason || f.error || f.message || '-';
        html += '<tr><td>' + escapeHtml(String(rowNum)) + '</td><td>' + escapeHtml(String(reason)) + '</td></tr>';
      });
      html += '</tbody></table></div>';
    }

    resultEl.innerHTML = html;
  }

  function downloadCsvTemplate() {
    var columns = ['order_number', 'product_name', 'customer_name', 'customer_contact', 'quantity', 'source', 'due_date', 'selling_price', 'notes'];
    var header = columns.join(',');
    var example = 'ORD-20260619-001,陶杯,张三,13800138000,1,淘宝,2026-06-25,99.00,加急';
    var content = header + '\n' + example + '\n';
    downloadCSV(content, 'orders-import-template.csv');
    window.showToast('模板下载已开始', 'success');
  }

  // ════════════════════════════════════════════════════════════════════
  // 仪表盘视图 (Task 15, 25.1)
  // ════════════════════════════════════════════════════════════════════

  function loadStats() {
    fetchJSON(API_BASE + '/dashboard/stats').then(function(data) {
      var el;
      if (el = document.getElementById('stat-total')) el.textContent = data.total_orders;
      if (el = document.getElementById('stat-in-progress')) el.textContent = data.in_progress;
      if (el = document.getElementById('stat-completed')) el.textContent = data.completed;
      if (el = document.getElementById('stat-low-stock')) el.textContent = data.low_stock;
    }).catch(function(err) { console.error('加载统计数据失败:', err); });
  }

  // 逾期订单数 (Task 25.1)
  function loadOverdue() {
    fetchJSON(API_BASE + '/dashboard/overdue').then(function(data) {
      var el = document.getElementById('stat-overdue');
      if (el) {
        var count = 0;
        if (typeof data === 'number') count = data;
        else if (data && typeof data.count === 'number') count = data.count;
        else if (data && typeof data.total === 'number') count = data.total;
        else if (Array.isArray(data)) count = data.length;
        else if (data && Array.isArray(data.items)) count = data.items.length;
        el.textContent = count;
      }
    }).catch(function(err) { console.error('加载逾期数据失败:', err); });
  }

  function refreshDashboard() {
    loadStats();
    loadOverdue();
    loadPendingSteps();
    loadMaterials();
    loadOrders();
    window.dispatchEvent(new Event('refresh-charts'));
  }

  // ── 待处理步骤 ──
  function renderStepItem(s, index) {
    var actionText = s.step_status === 'in_progress' ? '确认完成' : '开始制作';
    return (
      '<div class="step-item" data-order-id="' + s.order_id + '">' +
        '<div class="step-num">' + (index + 1) + '</div>' +
        '<div class="step-content">' +
          '<div class="step-title">' + escapeHtml(s.order_number) + ' · ' + escapeHtml(s.step_name) + '</div>' +
          '<div class="step-meta">' + escapeHtml(s.product_name) + ' · ' + escapeHtml(s.customer_name) + '</div>' +
        '</div>' +
        '<button class="step-action" data-order-id="' + s.order_id + '">' + actionText + '</button>' +
      '</div>'
    );
  }

  function bindStepActions(container) {
    container.querySelectorAll('.step-action').forEach(function(btn) {
      btn.addEventListener('click', function() {
        advanceStep(parseInt(btn.dataset.orderId, 10));
      });
    });
  }

  function loadPendingSteps() {
    fetchJSON(API_BASE + '/steps/pending').then(function(data) {
      var steps = normalizeList(data);
      var container = document.getElementById('pending-steps');
      if (!container) return;
      if (steps.length === 0) {
        container.innerHTML = '<div class="step-item"><div class="step-content"><div class="step-title">暂无待处理步骤</div><div class="step-meta">所有订单均已完成或暂无订单</div></div></div>';
        return;
      }
      container.innerHTML = steps.map(function(s, i) { return renderStepItem(s, i); }).join('');
      bindStepActions(container);
    }).catch(function(err) {
      console.error('加载待处理步骤失败:', err);
      var container = document.getElementById('pending-steps');
      if (container) container.innerHTML = '<div class="step-item"><div class="step-content"><div class="step-title">加载失败</div></div></div>';
    });
  }

  function loadAllSteps() {
    fetchJSON(API_BASE + '/steps/pending').then(function(data) {
      var steps = normalizeList(data);
      var container = document.getElementById('steps-all-list');
      if (!container) return;
      if (steps.length === 0) {
        container.innerHTML = '<div class="step-item"><div class="step-content"><div class="step-title">暂无待处理步骤</div></div></div>';
        return;
      }
      container.innerHTML = steps.map(function(s, i) { return renderStepItem(s, i); }).join('');
      bindStepActions(container);
    }).catch(function(err) {
      console.error('加载步骤失败:', err);
      var container = document.getElementById('steps-all-list');
      if (container) container.innerHTML = '<div class="step-item"><div class="step-content"><div class="step-title">加载失败</div></div></div>';
    });
  }

  // ── 物料库存（仪表盘卡片）──
  function loadMaterials() {
    fetchJSON(API_BASE + '/materials').then(function(data) {
      var materials = normalizeList(data);
      var container = document.getElementById('material-list');
      if (!container) return;
      if (materials.length === 0) {
        container.innerHTML = '<div class="material-item"><div class="material-top"><span class="material-name">暂无物料</span></div></div>';
        return;
      }
      container.innerHTML = materials.map(function(m) {
        var maxRef = Math.max(m.low_stock_threshold * 4, m.stock || 1);
        var ratio = Math.min(100, Math.max(0, (m.stock / maxRef) * 100));
        var statusClass = m.stock <= m.low_stock_threshold ? 'danger' : (m.stock <= m.low_stock_threshold * 2 ? 'warning' : 'ok');
        return (
          '<div class="material-item">' +
            '<div class="material-top">' +
              '<span class="material-name">' + escapeHtml(m.name) + '</span>' +
              '<span class="material-value">' + m.stock + ' / ' + m.low_stock_threshold + ' ' + escapeHtml(m.unit) + '</span>' +
            '</div>' +
            '<div class="material-bar"><div class="material-fill ' + statusClass + '" style="width:' + ratio + '%"></div></div>' +
          '</div>'
        );
      }).join('');
    }).catch(function(err) { console.error('加载物料库存失败:', err); });
  }

  // ── 最近订单（仪表盘表格）──
  function loadOrders() {
    fetchJSON(API_BASE + '/orders?limit=10').then(function(data) {
      var orders = normalizeList(data);
      var tbody = document.querySelector('#order-table tbody');
      if (!tbody) return;
      if (orders.length === 0) {
        tbody.innerHTML = '<tr><td colspan="8" style="text-align:center;color:var(--muted);">暂无订单</td></tr>';
        return;
      }
      tbody.innerHTML = orders.map(function(o) {
        var stepText = o.current_step ? (o.current_step_index + '/' + o.total_steps + ' ' + escapeHtml(o.current_step)) : '-';
        return (
          '<tr>' +
            '<td class="mono">' + escapeHtml(o.order_number) + '</td>' +
            '<td>' + escapeHtml(o.product_name) + '</td>' +
            '<td>' + escapeHtml(o.customer_name) + '</td>' +
            '<td>' + o.quantity + '</td>' +
            '<td>' + escapeHtml(o.source) + '</td>' +
            '<td>' + stepText + '</td>' +
            '<td><span class="badge ' + getStatusBadgeClass(o.status) + '">' + (STATUS_LABELS[o.status] || o.status) + '</span></td>' +
            '<td>' + renderOrderActions(o) + '</td>' +
          '</tr>'
        );
      }).join('');
      bindOrderActions(tbody);
    }).catch(function(err) { console.error('加载订单列表失败:', err); });
  }

  // ════════════════════════════════════════════════════════════════════
  // 物料视图
  // ════════════════════════════════════════════════════════════════════

  function loadAllMaterials() {
    fetchJSON(API_BASE + '/materials').then(function(data) {
      var materials = normalizeList(data);
      var tbody = document.querySelector('#materials-all-table tbody');
      if (!tbody) return;
      if (materials.length === 0) {
        tbody.innerHTML = '<tr><td colspan="7" style="text-align:center;color:var(--muted);">暂无物料</td></tr>';
        return;
      }
      tbody.innerHTML = materials.map(function(m) {
        var statusClass = m.stock <= m.low_stock_threshold ? 'danger' : (m.stock <= m.low_stock_threshold * 2 ? 'warning' : 'success');
        var statusText = m.stock <= m.low_stock_threshold ? '库存不足' : (m.stock <= m.low_stock_threshold * 2 ? '库存偏低' : '充足');
        return (
          '<tr>' +
            '<td class="mono">' + m.id + '</td>' +
            '<td>' + escapeHtml(m.name) + '</td>' +
            '<td>' + m.stock + '</td>' +
            '<td>' + escapeHtml(m.unit) + '</td>' +
            '<td>' + m.low_stock_threshold + '</td>' +
            '<td><span class="badge ' + getStatusBadgeClass(statusClass === 'danger' ? 'cancelled' : (statusClass === 'warning' ? 'pending' : 'completed')) + '">' + statusText + '</span></td>' +
            '<td><button class="action-btn primary" data-adjust-material="' + m.id + '" data-name="' + escapeHtml(m.name) + '" data-stock="' + m.stock + '" data-unit="' + escapeHtml(m.unit) + '">调整库存</button></td>' +
          '</tr>'
        );
      }).join('');

      tbody.querySelectorAll('[data-adjust-material]').forEach(function(btn) {
        btn.addEventListener('click', function() {
          currentAdjustMaterialId = parseInt(btn.dataset.adjustMaterial, 10);
          var nameEl = document.getElementById('adjust-material-name');
          var stockEl = document.getElementById('adjust-current-stock');
          var deltaEl = document.getElementById('adjust-delta');
          if (nameEl) nameEl.value = btn.dataset.name;
          if (stockEl) stockEl.value = btn.dataset.stock + ' ' + btn.dataset.unit;
          if (deltaEl) deltaEl.value = '0';
          openModal('modal-material-adjust');
        });
      });
    }).catch(function(err) { console.error('加载物料列表失败:', err); });
  }

  // ════════════════════════════════════════════════════════════════════
  // 订单管理视图 (Task 16, 25.2, 26.2/26.3)
  // ════════════════════════════════════════════════════════════════════

  function renderOrderActions(order) {
    var actions = '';
    actions += '<button class="action-btn" data-view-order="' + order.id + '">详情</button>';
    if (order.status === 'completed') {
      actions += '<button class="action-btn success" data-ship-order="' + order.id + '">发货</button>';
    }
    if (order.status !== 'cancelled' && order.status !== 'shipped') {
      actions += '<button class="action-btn danger" data-cancel-order="' + order.id + '">取消</button>';
    }
    actions += '<button class="action-btn danger" data-delete-order="' + order.id + '">删除</button>';
    return actions;
  }

  function bindOrderActions(container) {
    container.querySelectorAll('[data-view-order]').forEach(function(btn) {
      btn.addEventListener('click', function() { showOrderDetail(parseInt(btn.dataset.viewOrder, 10)); });
    });
    container.querySelectorAll('[data-ship-order]').forEach(function(btn) {
      btn.addEventListener('click', function() { updateOrderStatus(parseInt(btn.dataset.shipOrder, 10), 'shipped'); });
    });
    container.querySelectorAll('[data-cancel-order]').forEach(function(btn) {
      btn.addEventListener('click', function() { updateOrderStatus(parseInt(btn.dataset.cancelOrder, 10), 'cancelled'); });
    });
    container.querySelectorAll('[data-delete-order]').forEach(function(btn) {
      btn.addEventListener('click', function() { deleteOrder(parseInt(btn.dataset.deleteOrder, 10)); });
    });
  }

  function loadOrdersView() {
    var searchInput = document.getElementById('orders-search');
    var statusFilter = document.getElementById('orders-status-filter');
    var productFilter = document.getElementById('orders-product-filter');

    // 填充品类筛选
    populateProductFilter('orders-product-filter');

    var search = searchInput ? searchInput.value.trim() : '';
    var status = statusFilter ? statusFilter.value : '';
    var productId = productFilter ? productFilter.value : '';

    var params = 'page=' + ordersPage + '&page_size=' + ordersPageSize;
    if (search) params += '&search=' + encodeURIComponent(search);
    if (status) params += '&status=' + encodeURIComponent(status);
    if (productId) params += '&product_id=' + encodeURIComponent(productId);

    var tbody = document.querySelector('#orders-all-table tbody');
    if (tbody) tbody.innerHTML = '<tr><td colspan="11" style="text-align:center;color:var(--muted);">加载中...</td></tr>';

    fetchJSON(API_BASE + '/orders?' + params).then(function(data) {
      var orders = normalizeList(data);
      var total = (data && typeof data.total === 'number') ? data.total : orders.length;
      var totalPages = (data && typeof data.total_pages === 'number') ? data.total_pages : Math.ceil(total / ordersPageSize);

      if (!tbody) return;
      if (orders.length === 0) {
        tbody.innerHTML = '<tr><td colspan="11" style="text-align:center;color:var(--muted);">暂无订单</td></tr>';
        updateOrdersPagination(0, 0, 0);
        updateBatchButtons();
        return;
      }

      tbody.innerHTML = orders.map(function(o) {
        var progressHtml = '';
        if (o.total_steps > 0) {
          var progress = o.progress || 0;
          progressHtml = '<div class="progress-bar"><div class="progress-fill" style="width:' + progress + '%"></div></div><span class="progress-text">' + progress + '%</span>';
        } else {
          progressHtml = '<span class="progress-text">-</span>';
        }
        var rowStyle = isOrderOverdue(o) ? ' style="background:rgba(196,91,84,0.08);"' : '';
        return (
          '<tr' + rowStyle + '>' +
            '<td><input type="checkbox" class="order-checkbox" data-order-id="' + o.id + '"' + (selectedOrderIds.indexOf(o.id) >= 0 ? ' checked' : '') + ' /></td>' +
            '<td class="mono">' + o.id + '</td>' +
            '<td class="mono">' + escapeHtml(o.order_number) + '</td>' +
            '<td>' + escapeHtml(o.product_name) + '</td>' +
            '<td>' + escapeHtml(o.customer_name) + '</td>' +
            '<td>' + o.quantity + '</td>' +
            '<td>' + escapeHtml(o.source) + '</td>' +
            '<td>' + progressHtml + '</td>' +
            '<td><span class="badge ' + getStatusBadgeClass(o.status) + '">' + (STATUS_LABELS[o.status] || o.status) + '</span></td>' +
            '<td>' + formatDate(o.created_at) + '</td>' +
            '<td>' + renderOrderActions(o) + '</td>' +
          '</tr>'
        );
      }).join('');

      bindOrderActions(tbody);
      bindOrderCheckboxes(tbody);
      updateOrdersPagination(ordersPage, totalPages, total);
      updateBatchButtons();
      updateSelectAllCheckbox(orders);
    }).catch(function(err) {
      console.error('加载订单失败:', err);
      if (tbody) tbody.innerHTML = '<tr><td colspan="11" style="text-align:center;color:var(--danger);">加载失败</td></tr>';
      window.showToast('加载订单失败：' + formatError(err), 'error');
    });
  }

  function bindOrderCheckboxes(container) {
    container.querySelectorAll('.order-checkbox').forEach(function(cb) {
      cb.addEventListener('change', function() {
        var orderId = parseInt(cb.dataset.orderId, 10);
        var idx = selectedOrderIds.indexOf(orderId);
        if (cb.checked && idx < 0) selectedOrderIds.push(orderId);
        else if (!cb.checked && idx >= 0) selectedOrderIds.splice(idx, 1);
        updateBatchButtons();
      });
    });
  }

  function updateSelectAllCheckbox(orders) {
    var selectAll = document.getElementById('orders-select-all');
    if (!selectAll) return;
    if (orders.length === 0) { selectAll.checked = false; return; }
    var allSelected = true;
    for (var i = 0; i < orders.length; i++) {
      if (selectedOrderIds.indexOf(orders[i].id) < 0) { allSelected = false; break; }
    }
    selectAll.checked = allSelected;
  }

  function updateBatchButtons() {
    var btnShip = document.getElementById('btn-batch-ship');
    var btnCancel = document.getElementById('btn-batch-cancel');
    var hasSelection = selectedOrderIds.length > 0;
    if (btnShip) btnShip.disabled = !hasSelection;
    if (btnCancel) btnCancel.disabled = !hasSelection;
  }

  function updateOrdersPagination(page, totalPages, total) {
    var info = document.getElementById('orders-page-info');
    var prevBtn = document.getElementById('orders-prev-page');
    var nextBtn = document.getElementById('orders-next-page');
    if (info) {
      if (total === 0) info.textContent = '共 0 条';
      else info.textContent = '第 ' + page + ' / ' + totalPages + ' 页，共 ' + total + ' 条';
    }
    if (prevBtn) prevBtn.disabled = (page <= 1);
    if (nextBtn) nextBtn.disabled = (page >= totalPages);
  }

  function batchUpdateStatus(status) {
    if (selectedOrderIds.length === 0) { window.showToast('请先选择订单', 'error'); return; }
    var confirmText = status === 'shipped' ? '确认将选中的 ' + selectedOrderIds.length + ' 个订单标记为已发货？' : '确认取消选中的 ' + selectedOrderIds.length + ' 个订单？';
    if (!window.confirm(confirmText)) return;

    postJSON(API_BASE + '/orders/batch-status', { order_ids: selectedOrderIds, status: status }).then(function(result) {
      window.showToast(status === 'shipped' ? '批量发货成功' : '批量取消成功', 'success');
      selectedOrderIds = [];
      loadOrdersView();
      refreshDashboard();
    }).catch(function(err) { window.showToast('批量操作失败：' + formatError(err), 'error'); });
  }

  function bindOrdersFilters() {
    var searchInput = document.getElementById('orders-search');
    if (searchInput) {
      var debouncedSearch = debounce(function() {
        ordersPage = 1;
        loadOrdersView();
      }, 300);
      searchInput.addEventListener('input', debouncedSearch);
    }

    var statusFilter = document.getElementById('orders-status-filter');
    if (statusFilter) {
      statusFilter.addEventListener('change', function() {
        ordersPage = 1;
        selectedOrderIds = [];
        loadOrdersView();
      });
    }

    var productFilter = document.getElementById('orders-product-filter');
    if (productFilter) {
      productFilter.addEventListener('change', function() {
        ordersPage = 1;
        selectedOrderIds = [];
        loadOrdersView();
      });
    }

    var selectAll = document.getElementById('orders-select-all');
    if (selectAll) {
      selectAll.addEventListener('change', function() {
        var checked = selectAll.checked;
        document.querySelectorAll('.order-checkbox').forEach(function(cb) {
          cb.checked = checked;
          var orderId = parseInt(cb.dataset.orderId, 10);
          var idx = selectedOrderIds.indexOf(orderId);
          if (checked && idx < 0) selectedOrderIds.push(orderId);
          else if (!checked && idx >= 0) selectedOrderIds.splice(idx, 1);
        });
        updateBatchButtons();
      });
    }

    var prevBtn = document.getElementById('orders-prev-page');
    if (prevBtn) {
      prevBtn.addEventListener('click', function() {
        if (ordersPage > 1) { ordersPage--; selectedOrderIds = []; loadOrdersView(); }
      });
    }

    var nextBtn = document.getElementById('orders-next-page');
    if (nextBtn) {
      nextBtn.addEventListener('click', function() {
        ordersPage++;
        selectedOrderIds = [];
        loadOrdersView();
      });
    }

    var btnBatchShip = document.getElementById('btn-batch-ship');
    if (btnBatchShip) btnBatchShip.addEventListener('click', function() { batchUpdateStatus('shipped'); });

    var btnBatchCancel = document.getElementById('btn-batch-cancel');
    if (btnBatchCancel) btnBatchCancel.addEventListener('click', function() { batchUpdateStatus('cancelled'); });
  }

  // ════════════════════════════════════════════════════════════════════
  // 订单详情与操作 (Task 22)
  // ════════════════════════════════════════════════════════════════════

  function showOrderDetail(orderId) {
    var body = document.getElementById('order-detail-body');
    if (body) body.innerHTML = '<p style="text-align:center;color:var(--muted);">加载中...</p>';
    openModal('modal-order-detail');

    fetchJSON(API_BASE + '/orders/' + orderId).then(function(detail) {
      var html = '';

      // 基本信息
      html += '<div class="detail-grid">';
      html += '<div class="detail-item"><div class="detail-label">订单号</div><div class="detail-value mono">' + escapeHtml(detail.order_number) + '</div></div>';
      html += '<div class="detail-item"><div class="detail-label">品类</div><div class="detail-value">' + escapeHtml(detail.product_name) + '</div></div>';
      html += '<div class="detail-item"><div class="detail-label">客户姓名</div><div class="detail-value">' + escapeHtml(detail.customer_name) + '</div></div>';
      html += '<div class="detail-item"><div class="detail-label">联系方式</div><div class="detail-value">' + escapeHtml(detail.customer_contact || '-') + '</div></div>';
      html += '<div class="detail-item"><div class="detail-label">数量</div><div class="detail-value">' + detail.quantity + '</div></div>';
      html += '<div class="detail-item"><div class="detail-label">来源</div><div class="detail-value">' + escapeHtml(detail.source) + '</div></div>';
      html += '<div class="detail-item"><div class="detail-label">状态</div><div class="detail-value"><span class="badge ' + getStatusBadgeClass(detail.status) + '">' + (STATUS_LABELS[detail.status] || detail.status) + '</span></div></div>';
      html += '<div class="detail-item"><div class="detail-label">创建时间</div><div class="detail-value">' + formatDate(detail.created_at) + '</div></div>';
      if (detail.due_date) {
        html += '<div class="detail-item"><div class="detail-label">截止日期</div><div class="detail-value"' + (isOrderOverdue(detail) ? ' style="color:var(--danger);font-weight:700;"' : '') + '>' + formatDateShort(detail.due_date) + (isOrderOverdue(detail) ? ' (逾期)' : '') + '</div></div>';
      }
      if (detail.notes) {
        html += '<div class="detail-item" style="grid-column:1/3;"><div class="detail-label">备注</div><div class="detail-value">' + escapeHtml(detail.notes) + '</div></div>';
      }
      html += '</div>';

      // 步骤时间线
      if (detail.steps && detail.steps.length > 0) {
        html += '<div class="detail-section-title">制作步骤</div>';
        html += '<div class="step-timeline">';
        detail.steps.forEach(function(s) {
          var dotClass = s.status === 'completed' ? 'completed' : (s.status === 'in_progress' ? 'current' : 'pending');
          var itemClass = s.status === 'completed' ? 'completed' : (s.status === 'in_progress' ? 'current' : '');
          var dotIcon = s.status === 'completed' ? '✓' : (s.status === 'in_progress' ? '●' : s.step_index);
          var timeText = '';
          if (s.completed_at) timeText = '完成: ' + formatDate(s.completed_at);
          else if (s.started_at) timeText = '开始: ' + formatDate(s.started_at);
          html += (
            '<div class="timeline-item ' + itemClass + '">' +
              '<div class="timeline-dot ' + dotClass + '">' + dotIcon + '</div>' +
              '<div class="timeline-name">' + escapeHtml(s.name) + '</div>' +
              '<div class="timeline-time">' + timeText + '</div>' +
            '</div>'
          );
        });
        html += '</div>';
      }

      // 物料清单
      if (detail.materials && detail.materials.length > 0) {
        html += '<div class="detail-section-title">物料清单</div>';
        html += '<div class="table-wrap"><table><thead><tr><th>物料</th><th>所需量</th><th>单位</th><th>已分配</th></tr></thead><tbody>';
        detail.materials.forEach(function(m) {
          html += (
            '<tr>' +
              '<td>' + escapeHtml(m.material_name) + '</td>' +
              '<td>' + m.quantity_needed + '</td>' +
              '<td>' + escapeHtml(m.unit) + '</td>' +
              '<td>' + (m.is_allocated ? '<span class="badge badge-completed">已分配</span>' : '<span class="badge badge-pending">未分配</span>') + '</td>' +
            '</tr>'
          );
        });
        html += '</tbody></table></div>';
      }

      if (body) body.innerHTML = html;
    }).catch(function(err) {
      if (body) body.innerHTML = '<p style="text-align:center;color:var(--danger);">加载失败：' + escapeHtml(err.message) + '</p>';
    });
  }

  function updateOrderStatus(orderId, status) {
    var confirmText = status === 'shipped' ? '确认将此订单标记为已发货？' : '确认取消此订单？';
    if (!window.confirm(confirmText)) return;

    putJSON(API_BASE + '/orders/' + orderId + '/status', { status: status }).then(function() {
      window.showToast(status === 'shipped' ? '已标记为已发货' : '订单已取消', 'success');
      refreshDashboard();
      if (document.getElementById('view-orders').classList.contains('active')) loadOrdersView();
      if (document.getElementById('view-kanban').classList.contains('active')) loadKanban();
    }).catch(function(err) { window.showToast('操作失败：' + formatError(err), 'error'); });
  }

  function deleteOrder(orderId) {
    if (!window.confirm('确认删除此订单？此操作不可撤销。')) return;
    deleteJSON(API_BASE + '/orders/' + orderId).then(function() {
      window.showToast('订单已删除', 'success');
      refreshDashboard();
      if (document.getElementById('view-orders').classList.contains('active')) loadOrdersView();
      if (document.getElementById('view-kanban').classList.contains('active')) loadKanban();
    }).catch(function(err) { window.showToast('删除失败：' + formatError(err), 'error'); });
  }

  // ════════════════════════════════════════════════════════════════════
  // 品类模板视图
  // ════════════════════════════════════════════════════════════════════

  function loadAllProducts() {
    fetchJSON(API_BASE + '/products').then(function(data) {
      var products = normalizeList(data);
      var tbody = document.querySelector('#products-all-table tbody');
      if (!tbody) return;
      if (products.length === 0) {
        tbody.innerHTML = '<tr><td colspan="4" style="text-align:center;color:var(--muted);">暂无品类</td></tr>';
        return;
      }
      tbody.innerHTML = products.map(function(p) {
        var steps = (p.default_steps || []).join(' → ');
        return (
          '<tr>' +
            '<td class="mono">' + p.id + '</td>' +
            '<td>' + escapeHtml(p.name) + '</td>' +
            '<td>' + escapeHtml(steps || '-') + '</td>' +
            '<td>' + escapeHtml(p.description || '-') + '</td>' +
          '</tr>'
        );
      }).join('');
    }).catch(function(err) { console.error('加载品类失败:', err); });
  }

  // ════════════════════════════════════════════════════════════════════
  // 推进步骤
  // ════════════════════════════════════════════════════════════════════

  window.advanceStep = function(orderId) {
    postJSON(API_BASE + '/steps/' + orderId + '/advance').then(function(result) {
      window.showToast(result.message || '步骤已推进', 'success');
      loadPendingSteps();
      loadAllSteps();
      loadStats();
      loadOrders();
      if (document.getElementById('view-orders').classList.contains('active')) loadOrdersView();
      window.dispatchEvent(new Event('refresh-charts'));
    }).catch(function(err) { window.showToast('推进失败: ' + formatError(err), 'error'); });
  };

  // ════════════════════════════════════════════════════════════════════
  // 品类仪表盘视图 (Task 17, 27)
  // ════════════════════════════════════════════════════════════════════

  function loadProductDashboard() {
    var select = document.getElementById('pd-product-select');
    if (!select) return;

    function fillSelect(products) {
      select.innerHTML = '<option value="">请选择品类</option>' +
        products.map(function(p) {
          return '<option value="' + p.id + '">' + escapeHtml(p.name) + '</option>';
        }).join('');
      if (products.length > 0) {
        select.value = products[0].id;
        loadProductDashboardData(products[0].id);
      }
    }

    if (productsCache.length > 0) fillSelect(productsCache);
    else loadProducts().then(fillSelect).catch(function() {
      select.innerHTML = '<option value="">加载失败</option>';
    });
  }

  function loadProductDashboardData(productId) {
    if (!productId) return;

    // 统计卡片显示加载中
    var statIds = ['pd-total', 'pd-in-progress', 'pd-completed', 'pd-cancelled', 'pd-rate'];
    statIds.forEach(function(id) {
      var el = document.getElementById(id);
      if (el) el.textContent = '-';
    });

    var flowchartEl = document.getElementById('pd-flowchart');
    if (flowchartEl) flowchartEl.innerHTML = '<p style="text-align:center;color:var(--muted);padding:2rem;">加载中...</p>';

    fetchJSON(API_BASE + '/product-dashboard/' + productId).then(function(data) {
      // 填充统计卡片
      var el;
      if (el = document.getElementById('pd-total')) el.textContent = data.total || data.total_orders || 0;
      if (el = document.getElementById('pd-in-progress')) el.textContent = data.in_progress || 0;
      if (el = document.getElementById('pd-completed')) el.textContent = data.completed || 0;
      if (el = document.getElementById('pd-cancelled')) el.textContent = data.cancelled || 0;
      if (el = document.getElementById('pd-rate')) {
        var rate = data.completion_rate || data.rate || 0;
        el.textContent = '完成率 ' + rate + '%';
      }

      // 渲染 Mermaid 流程图
      var steps = data.steps || data.flow_steps || data.step_stats || [];
      renderMermaidFlowchart(steps);

      // 触发状态分布饼图
      var statusDist = data.status_distribution || data.status_stats || [];
      if (statusDist.length > 0 || data.status_distribution) {
        window.dispatchEvent(new CustomEvent('refresh-product-dashboard', { detail: statusDist }));
      }

      // 渲染物料消耗表格
      var materialTbody = document.querySelector('#pd-material-table tbody');
      var materials = data.materials || data.material_consumption || [];
      if (materialTbody) {
        if (materials.length === 0) {
          materialTbody.innerHTML = '<tr><td colspan="4" style="text-align:center;color:var(--muted);">暂无物料数据</td></tr>';
        } else {
          materialTbody.innerHTML = materials.map(function(m) {
            var consumed = m.consumed || m.consumed_quantity || m.used || 0;
            var totalNeeded = m.total_needed || m.required || m.quantity_needed || 0;
            return (
              '<tr>' +
                '<td>' + escapeHtml(m.name || m.material_name) + '</td>' +
                '<td>' + consumed + '</td>' +
                '<td>' + totalNeeded + '</td>' +
                '<td>' + escapeHtml(m.unit || '') + '</td>' +
              '</tr>'
            );
          }).join('');
        }
      }

      // 渲染最近订单表格
      var ordersTbody = document.querySelector('#pd-orders-table tbody');
      var orders = normalizeList(data.orders || data.recent_orders || []);
      if (ordersTbody) {
        if (orders.length === 0) {
          ordersTbody.innerHTML = '<tr><td colspan="5" style="text-align:center;color:var(--muted);">暂无订单</td></tr>';
        } else {
          ordersTbody.innerHTML = orders.map(function(o) {
            return (
              '<tr>' +
                '<td class="mono">' + escapeHtml(o.order_number) + '</td>' +
                '<td>' + escapeHtml(o.customer_name) + '</td>' +
                '<td>' + o.quantity + '</td>' +
                '<td><span class="badge ' + getStatusBadgeClass(o.status) + '">' + (STATUS_LABELS[o.status] || o.status) + '</span></td>' +
                '<td>' + formatDate(o.created_at) + '</td>' +
              '</tr>'
            );
          }).join('');
        }
      }
    }).catch(function(err) {
      console.error('加载品类仪表盘失败:', err);
      if (flowchartEl) flowchartEl.innerHTML = '<p style="text-align:center;color:var(--danger);">加载失败</p>';
      window.showToast('加载品类仪表盘失败：' + formatError(err), 'error');
    });
  }

  // 渲染 Mermaid 流程图
  function renderMermaidFlowchart(steps) {
    var container = document.getElementById('pd-flowchart');
    if (!container) return;
    container.innerHTML = '';

    if (typeof mermaid === 'undefined') {
      container.innerHTML = '<p style="text-align:center;color:var(--muted);padding:2rem;">Mermaid 未加载</p>';
      return;
    }

    if (!steps || steps.length === 0) {
      container.innerHTML = '<p style="text-align:center;color:var(--muted);padding:2rem;">暂无步骤数据</p>';
      return;
    }

    // 构建 Mermaid 图定义
    var graphDefinition = 'graph LR\n';
    var nodeIds = [];
    var nodeClasses = [];

    for (var i = 0; i < steps.length; i++) {
      var s = steps[i];
      var nodeId = 'S' + i;
      nodeIds.push(nodeId);

      // 获取步骤名称和进度
      var stepName = s.name || s.step_name || ('步骤' + (i + 1));
      var completed = s.completed_count || s.completed || s.done || 0;
      var total = s.total_count || s.total || s.count || 0;
      var status = s.status || s.step_status || '';

      // 判断状态
      var className = 'todo';
      if (status === 'completed' || (total > 0 && completed >= total)) {
        className = 'done';
      } else if (status === 'in_progress' || (completed > 0 && completed < total)) {
        className = 'doing';
      }

      nodeClasses.push({ id: nodeId, className: className });

      // 转义步骤名中的特殊字符
      var safeName = String(stepName).replace(/[\[\]"]/g, ' ');
      graphDefinition += nodeId + '["' + safeName + ' ' + completed + '/' + total + '"]:::' + className + '\n';
    }

    // 添加连接线
    for (var j = 0; j < nodeIds.length - 1; j++) {
      graphDefinition += nodeIds[j] + ' --> ' + nodeIds[j + 1] + '\n';
    }

    // 定义样式
    graphDefinition += 'classDef done fill:#6B9E75,color:#fff\n';
    graphDefinition += 'classDef doing fill:#D4A056,color:#fff\n';
    graphDefinition += 'classDef todo fill:#E8E0D8,color:#8E8E93\n';

    try {
      var renderId = 'pdGraph' + Date.now();
      var rendered = false;

      // 尝试回调形式 (mermaid v8/v9)
      var result = mermaid.render(renderId, graphDefinition, function(svgCode) {
        rendered = true;
        container.innerHTML = svgCode;
      });

      // 如果是 Promise (mermaid v10+)
      if (!rendered && result && typeof result.then === 'function') {
        result.then(function(res) {
          if (!rendered) {
            container.innerHTML = res.svg;
          }
        }).catch(function(err) {
          container.innerHTML = '<p style="text-align:center;color:var(--danger);padding:2rem;">流程图渲染失败</p>';
          console.error('Mermaid 渲染失败:', err);
        });
      }
    } catch (e) {
      container.innerHTML = '<p style="text-align:center;color:var(--danger);padding:2rem;">流程图渲染失败</p>';
      console.error('Mermaid 渲染异常:', e);
    }
  }

  function bindProductDashboard() {
    var select = document.getElementById('pd-product-select');
    if (select) {
      select.addEventListener('change', function() {
        var productId = parseInt(select.value, 10);
        if (productId) loadProductDashboardData(productId);
      });
    }

    var btnRefresh = document.getElementById('btn-refresh-pd');
    if (btnRefresh) {
      btnRefresh.addEventListener('click', function() {
        loadProductDashboard();
        window.showToast('已刷新', 'success');
      });
    }
  }

  // ════════════════════════════════════════════════════════════════════
  // 看板视图 (Task 18, 28)
  // ════════════════════════════════════════════════════════════════════

  function loadKanban() {
    var columns = ['pending', 'in_progress', 'completed', 'shipped', 'cancelled'];
    columns.forEach(function(status) {
      var container = document.getElementById('kanban-' + status);
      if (container) container.innerHTML = '<div style="text-align:center;color:var(--muted);padding:1rem;">加载中...</div>';
      var countEl = document.getElementById('kb-' + status + '-count');
      if (countEl) countEl.textContent = '0';
    });

    fetchJSON(API_BASE + '/orders?page_size=100').then(function(data) {
      var orders = normalizeList(data);

      // 按状态分组
      var grouped = { pending: [], in_progress: [], completed: [], shipped: [], cancelled: [] };
      orders.forEach(function(o) {
        if (grouped[o.status]) grouped[o.status].push(o);
      });

      // 每列排序：逾期优先，然后按截止日期升序
      columns.forEach(function(status) {
        var colOrders = grouped[status];
        colOrders.sort(function(a, b) {
          var aOverdue = isOrderOverdue(a);
          var bOverdue = isOrderOverdue(b);
          if (aOverdue && !bOverdue) return -1;
          if (!aOverdue && bOverdue) return 1;
          if (a.due_date && b.due_date) return new Date(a.due_date) - new Date(b.due_date);
          if (a.due_date) return -1;
          if (b.due_date) return 1;
          return 0;
        });

        var container = document.getElementById('kanban-' + status);
        var countEl = document.getElementById('kb-' + status + '-count');
        if (countEl) countEl.textContent = colOrders.length;

        if (!container) return;
        if (colOrders.length === 0) {
          container.innerHTML = '<div style="text-align:center;color:var(--muted);padding:1rem;font-size:0.85rem;">暂无订单</div>';
          return;
        }
        container.innerHTML = colOrders.map(function(o) { return renderKanbanCard(o); }).join('');
      });

      // 绑定卡片点击事件
      document.querySelectorAll('.kanban-card').forEach(function(card) {
        card.addEventListener('click', function() {
          var orderId = parseInt(card.dataset.orderId, 10);
          if (orderId) showOrderDetail(orderId);
        });
      });
    }).catch(function(err) {
      console.error('加载看板失败:', err);
      var errMsg = formatError(err);
      columns.forEach(function(status) {
        var container = document.getElementById('kanban-' + status);
        if (container) container.innerHTML = '<div style="text-align:center;color:var(--danger);padding:1rem;">加载失败</div>';
      });
      window.showToast('加载看板失败：' + errMsg, 'error');
    });
  }

  function renderKanbanCard(order) {
    var progress = order.progress || 0;
    var progressHtml = '';
    if (order.total_steps > 0) {
      progressHtml = '<div class="progress-bar"><div class="progress-fill" style="width:' + progress + '%"></div></div>' +
        '<span class="progress-text">' + (order.current_step_index || 0) + '/' + order.total_steps + '</span>';
    }

    var overdueClass = isOrderOverdue(order) ? ' kanban-card-overdue' : '';
    var dueDateHtml = '';
    if (order.due_date) {
      var dueText = formatDateShort(order.due_date);
      if (isOrderOverdue(order)) dueText += ' (逾期)';
      dueDateHtml = '<div class="kanban-card-due"' + (isOrderOverdue(order) ? ' style="color:var(--danger);"' : '') + '>截止: ' + escapeHtml(dueText) + '</div>';
    }

    return (
      '<div class="kanban-card' + overdueClass + '" data-order-id="' + order.id + '" style="cursor:pointer;">' +
        '<div class="kanban-card-header">' +
          '<span class="kanban-card-num mono">' + escapeHtml(order.order_number) + '</span>' +
          '<span class="badge ' + getStatusBadgeClass(order.status) + '">' + (STATUS_LABELS[order.status] || order.status) + '</span>' +
        '</div>' +
        '<div class="kanban-card-product">' + escapeHtml(order.product_name) + '</div>' +
        '<div class="kanban-card-customer">' + escapeHtml(order.customer_name) + ' · ' + order.quantity + ' 件</div>' +
        progressHtml +
        dueDateHtml +
      '</div>'
    );
  }

  function bindKanban() {
    var btnRefresh = document.getElementById('btn-refresh-kanban');
    if (btnRefresh) {
      btnRefresh.addEventListener('click', function() {
        loadKanban();
        window.showToast('已刷新', 'success');
      });
    }
  }

  // ════════════════════════════════════════════════════════════════════
  // 通知系统 (Task 19)
  // ════════════════════════════════════════════════════════════════════

  function loadNotifications() {
    fetchJSON(API_BASE + '/notifications').then(function(data) {
      var notifications = normalizeList(data);
      var unreadCount = 0;
      notifications.forEach(function(n) {
        if (!n.read && !n.is_read) unreadCount++;
      });

      var countEl = document.getElementById('notification-count');
      if (countEl) {
        if (unreadCount > 0) {
          countEl.textContent = unreadCount > 99 ? '99+' : unreadCount;
          countEl.style.display = 'inline-grid';
        } else {
          countEl.style.display = 'none';
        }
      }

      var dropdown = document.getElementById('notification-dropdown');
      if (dropdown) {
        if (notifications.length === 0) {
          dropdown.innerHTML = '<div style="text-align:center;color:var(--muted);padding:1rem;">暂无通知</div>';
        } else {
          dropdown.innerHTML = notifications.map(function(n) {
            var level = n.level || 'info';
            var levelClass = 'level-' + level;
            var time = n.created_at ? formatDate(n.created_at) : '';
            return (
              '<div class="notification-item ' + levelClass + '">' +
                '<div style="font-weight:600;margin-bottom:0.2rem;">' + escapeHtml(n.title || n.message) + '</div>' +
                (n.message && n.title ? '<div style="color:var(--muted);font-size:0.8rem;">' + escapeHtml(n.message) + '</div>' : '') +
                (time ? '<div style="color:var(--muted);font-size:0.75rem;margin-top:0.2rem;">' + escapeHtml(time) + '</div>' : '') +
              '</div>'
            );
          }).join('');
        }
      }
    }).catch(function(err) {
      console.error('加载通知失败:', err);
    });
  }

  function bindNotifications() {
    var bell = document.getElementById('notification-bell');
    var dropdown = document.getElementById('notification-dropdown');
    if (bell && dropdown) {
      bell.addEventListener('click', function(e) {
        e.stopPropagation();
        dropdown.classList.toggle('active');
      });
      document.addEventListener('click', function(e) {
        if (!dropdown.contains(e.target) && !bell.contains(e.target)) {
          dropdown.classList.remove('active');
        }
      });
    }

    // 每 60 秒轮询
    if (notificationPollTimer) clearInterval(notificationPollTimer);
    notificationPollTimer = setInterval(loadNotifications, 60000);
  }

  // ════════════════════════════════════════════════════════════════════
  // 系统设置视图 (Task 20)
  // ════════════════════════════════════════════════════════════════════

  function loadSettings() {
    // 检测后端状态
    var statusEl = document.getElementById('db-backend-status');
    fetchJSON(API_BASE + '/dashboard/stats').then(function() {
      if (statusEl) {
        statusEl.textContent = '在线';
        statusEl.style.color = 'var(--success)';
        statusEl.style.fontWeight = '700';
      }
    }).catch(function() {
      if (statusEl) {
        statusEl.textContent = '离线';
        statusEl.style.color = 'var(--danger)';
        statusEl.style.fontWeight = '700';
      }
    });

    // 加载品类表格
    fetchJSON(API_BASE + '/products').then(function(data) {
      var products = normalizeList(data);
      var tbody = document.querySelector('#settings-products-table tbody');
      if (!tbody) return;
      if (products.length === 0) {
        tbody.innerHTML = '<tr><td colspan="5" style="text-align:center;color:var(--muted);">暂无品类</td></tr>';
        return;
      }
      tbody.innerHTML = products.map(function(p) {
        var steps = (p.default_steps || []).join(' → ');
        return (
          '<tr>' +
            '<td class="mono">' + p.id + '</td>' +
            '<td>' + escapeHtml(p.name) + '</td>' +
            '<td>' + escapeHtml(p.description || '-') + '</td>' +
            '<td>' + escapeHtml(steps || '-') + '</td>' +
            '<td>' +
              '<button class="action-btn primary" data-edit-product="' + p.id + '">编辑</button> ' +
              '<button class="action-btn danger" data-delete-product="' + p.id + '">删除</button>' +
            '</td>' +
          '</tr>'
        );
      }).join('');

      // 绑定编辑/删除按钮
      tbody.querySelectorAll('[data-edit-product]').forEach(function(btn) {
        btn.addEventListener('click', function() {
          editProduct(parseInt(btn.dataset.editProduct, 10));
        });
      });
      tbody.querySelectorAll('[data-delete-product]').forEach(function(btn) {
        btn.addEventListener('click', function() {
          deleteProduct(parseInt(btn.dataset.deleteProduct, 10));
        });
      });
    }).catch(function(err) {
      console.error('加载品类表格失败:', err);
      var tbody = document.querySelector('#settings-products-table tbody');
      if (tbody) tbody.innerHTML = '<tr><td colspan="5" style="text-align:center;color:var(--danger);">加载失败</td></tr>';
    });
  }

  function editProduct(productId) {
    fetchJSON(API_BASE + '/products/' + productId).then(function(p) {
      var form = document.getElementById('form-product-edit');
      if (!form) return;
      var idInput = form.querySelector('[name="id"]');
      var nameInput = form.querySelector('[name="name"]');
      var descInput = form.querySelector('[name="description"]');
      var stepsInput = form.querySelector('[name="steps"]');
      if (idInput) idInput.value = p.id;
      if (nameInput) nameInput.value = p.name || '';
      if (descInput) descInput.value = p.description || '';
      if (stepsInput) stepsInput.value = (p.default_steps || []).join(', ');
      openModal('modal-product-edit');
    }).catch(function(err) {
      window.showToast('加载品类详情失败：' + formatError(err), 'error');
    });
  }

  function deleteProduct(productId) {
    if (!window.confirm('确认删除此品类？相关订单不受影响但将失去品类关联。')) return;
    deleteJSON(API_BASE + '/products/' + productId).then(function() {
      window.showToast('品类已删除', 'success');
      loadProducts();
      loadSettings();
      if (document.getElementById('view-products').classList.contains('active')) loadAllProducts();
    }).catch(function(err) { window.showToast('删除失败：' + formatError(err), 'error'); });
  }

  function exportOrders() {
    fetch(API_BASE + '/export/orders', { mode: 'cors' }).then(function(res) {
      if (!res.ok) throw new Error('HTTP ' + res.status);
      return res.text();
    }).then(function(csv) {
      downloadCSV(csv, 'orders-' + formatDateShort(new Date().toISOString()) + '.csv');
      window.showToast('订单导出成功', 'success');
    }).catch(function(err) {
      window.showToast('导出失败：' + formatError(err), 'error');
    });
  }

  function exportMaterials() {
    fetch(API_BASE + '/export/materials', { mode: 'cors' }).then(function(res) {
      if (!res.ok) throw new Error('HTTP ' + res.status);
      return res.text();
    }).then(function(csv) {
      downloadCSV(csv, 'materials-' + formatDateShort(new Date().toISOString()) + '.csv');
      window.showToast('物料导出成功', 'success');
    }).catch(function(err) {
      window.showToast('导出失败：' + formatError(err), 'error');
    });
  }

  function bindSettingsButtons() {
    var btnExportOrders = document.getElementById('btn-export-orders');
    if (btnExportOrders) btnExportOrders.addEventListener('click', exportOrders);

    var btnExportMaterials = document.getElementById('btn-export-materials');
    if (btnExportMaterials) btnExportMaterials.addEventListener('click', exportMaterials);
  }

  // ════════════════════════════════════════════════════════════════════
  // 报表与成本分析 (Task 24.1)
  // ════════════════════════════════════════════════════════════════════

  function loadReports() {
    fetchJSON(API_BASE + '/dashboard/summary').then(function(data) {
      var el;
      if (el = document.getElementById('rpt-total')) el.textContent = data.total_orders;
      if (el = document.getElementById('rpt-completed')) el.textContent = data.completed;
      if (el = document.getElementById('rpt-completion-rate')) el.textContent = '完成率 ' + data.completion_rate + '%';
      if (el = document.getElementById('rpt-active')) el.textContent = data.active;
      if (el = document.getElementById('rpt-cancelled')) el.textContent = data.cancelled;
      if (el = document.getElementById('rpt-cancellation-rate')) el.textContent = '取消率 ' + data.cancellation_rate + '%';

      // 低库存表格
      var tbody = document.querySelector('#low-stock-table tbody');
      if (tbody) {
        var lowStockMaterials = data.low_stock_materials || [];
        if (lowStockMaterials.length === 0) {
          tbody.innerHTML = '<tr><td colspan="4" style="text-align:center;color:var(--success);">所有物料库存充足</td></tr>';
        } else {
          tbody.innerHTML = lowStockMaterials.map(function(m) {
            return (
              '<tr>' +
                '<td>' + escapeHtml(m.name) + '</td>' +
                '<td style="color:var(--danger);font-weight:700;">' + m.stock + '</td>' +
                '<td>' + (m.threshold || m.low_stock_threshold) + '</td>' +
                '<td>' + escapeHtml(m.unit) + '</td>' +
              '</tr>'
            );
          }).join('');
        }
      }

      // 触发报表图表渲染
      window.dispatchEvent(new CustomEvent('refresh-reports', { detail: data }));
    }).catch(function(err) {
      console.error('加载报表失败:', err);
      window.showToast('加载报表失败：' + formatError(err), 'error');
    });

    // 成本分析 (Task 24.1)
    fetchJSON(API_BASE + '/dashboard/cost-analysis').then(function(data) {
      window.dispatchEvent(new CustomEvent('refresh-cost-analysis', { detail: data }));
    }).catch(function(err) {
      console.error('加载成本分析失败:', err);
    });
  }

  // ════════════════════════════════════════════════════════════════════
  // 导航与快捷操作
  // ════════════════════════════════════════════════════════════════════

  function bindNavActions() {
    document.querySelectorAll('.nav-item[data-view]').forEach(function(item) {
      item.addEventListener('click', function(e) {
        e.preventDefault();
        switchView(item.dataset.view);
      });
    });

    var btnAllOrders = document.getElementById('btn-all-orders');
    if (btnAllOrders) btnAllOrders.addEventListener('click', function() { switchView('orders'); });
    var btnAllStatus = document.getElementById('btn-all-status');
    if (btnAllStatus) btnAllStatus.addEventListener('click', function() { switchView('reports'); });
    var btnViewReport = document.getElementById('btn-view-report');
    if (btnViewReport) btnViewReport.addEventListener('click', function() { switchView('reports'); });
    var btnManageMaterials = document.getElementById('btn-manage-materials');
    if (btnManageMaterials) btnManageMaterials.addEventListener('click', function() { switchView('materials'); });
  }

  // ── 刷新按钮 ──
  function bindRefreshButtons() {
    var map = {
      'btn-refresh-pending': loadPendingSteps,
      'btn-refresh-orders': loadOrdersView,
      'btn-refresh-steps': loadAllSteps,
      'btn-refresh-materials': loadAllMaterials,
      'btn-refresh-products': loadAllProducts,
      'btn-refresh-reports': loadReports
    };
    Object.keys(map).forEach(function(id) {
      var btn = document.getElementById(id);
      if (btn) btn.addEventListener('click', function() {
        map[id]();
        window.showToast('已刷新', 'success');
      });
    });
  }

  // ════════════════════════════════════════════════════════════════════
  // 初始化
  // ════════════════════════════════════════════════════════════════════

  function initWelcome() {
    var subtitle = document.getElementById('welcome-subtitle');
    if (subtitle) {
      var hour = new Date().getHours();
      var greeting = '欢迎回来';
      if (hour < 12) greeting = '早上好，开启高效的一天';
      else if (hour < 18) greeting = '下午好，继续专注创作';
      else greeting = '晚上好，记得劳逸结合';
      subtitle.textContent = greeting;
    }
  }

  document.addEventListener('DOMContentLoaded', function() {
    loadProducts();
    bindModals();
    bindForms();
    bindCsvImport();
    bindNavActions();
    bindRefreshButtons();
    bindNotifications();
    bindKanban();
    bindProductDashboard();
    bindOrdersFilters();
    bindSettingsButtons();
    initWelcome();
    refreshDashboard();
    loadNotifications();
  });
})();
