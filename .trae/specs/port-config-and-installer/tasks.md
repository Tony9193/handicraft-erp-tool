# Tasks

- [x] Task 1: 修改后端配置默认端口为 8848 并支持环境变量覆盖
  - [x] SubTask 1.1: 读取 `backend/crafter_erp/config.py` 了解当前配置
  - [x] SubTask 1.2: 将默认端口/URL 改为 8848
  - [x] SubTask 1.3: 支持 `os.environ.get("PORT", "8848")` 覆盖
- [x] Task 2: 修改前端 HTML 的 API_BASE
  - [x] SubTask 2.1: 将 `crafter-erp-ui.html` 的 `data-api-base` 从 `http://localhost:8000/api` 改为 `http://localhost:8848/api`
- [x] Task 3: 修改启动脚本端口和自动打开浏览器
  - [x] SubTask 3.1: 修改 `start-erp.ps1` 的端口为 8848
  - [x] SubTask 3.2: 在 `start-erp.ps1` 后端启动成功后，自动打开浏览器访问 `crafter-erp-ui.html`
  - [x] SubTask 3.3: 修改 `start-erp.bat` 的端口为 8848
  - [x] SubTask 3.4: 在 `start-erp.bat` 后端启动成功后，自动打开浏览器访问 `crafter-erp-ui.html`
- [x] Task 4: 修改停止脚本端口
  - [x] SubTask 4.1: 修改 `stop-erp.ps1` 中查找/终止进程的端口为 8848
  - [x] SubTask 4.2: 修改 `stop-erp.bat` 中查找/终止进程的端口为 8848
- [x] Task 5: 创建一键安装依赖脚本
  - [x] SubTask 5.1: 创建 `install-deps.bat`（CMD），执行 `pip install -r backend/requirements.txt`，失败时提示
  - [x] SubTask 5.2: 创建 `install-deps.ps1`（PowerShell），执行 `pip install -r backend/requirements.txt`，失败时提示
  - [x] SubTask 5.3: 创建 `install-deps.sh`（Bash），执行 `pip install -r backend/requirements.txt`，失败时提示
- [x] Task 6: 更新 README.md
  - [x] SubTask 6.1: 在 README.md 添加"快速开始"小节
  - [x] SubTask 6.2: 说明一键安装脚本的使用方式
  - [x] SubTask 6.3: 说明启动后访问 `http://localhost:8848`（API）和前端 HTML 文件路径

## Task Dependencies

- Task 1 和 Task 2 可并行
- Task 3 依赖 Task 1/2 完成
- Task 4 依赖 Task 1 完成
- Task 5 和 Task 6 可并行
