# 端口配置、一键安装与页面链接跳转 Spec

## Why

当前项目存在三个影响首次使用和部署体验的摩擦点：后端 API 使用 8000 端口容易与常见服务冲突；没有一键安装依赖的入口，GitHub 用户不清楚如何准备环境；启动脚本启动后端后不会自动打开浏览器，用户需要手动找到 HTML 文件。本轮目标：将后端端口改为不常见的 8848、创建跨平台一键安装依赖脚本、让启动脚本自动打开浏览器访问前端页面，并在 README 中补充链接。

## What Changes

### 端口调整
- 后端 API 端口从 `8000` 改为 `8848`
- 前端 `crafter-erp-ui.html` 的 `data-api-base` 从 `http://localhost:8000/api` 改为 `http://localhost:8848/api`
- 启动脚本 `start-erp.ps1` / `start-erp.bat` 中的端口参数改为 `8848`
- 停止脚本 `stop-erp.ps1` / `stop-erp.bat` 中的端口改为 `8848`
- 后端 `config.py` 中的默认端口/URL 改为 `8848`，并支持通过环境变量 `PORT` 覆盖

### 一键安装依赖
- 在项目根目录新增 `install-deps.bat`（Windows CMD）
- 在项目根目录新增 `install-deps.ps1`（Windows PowerShell）
- 在项目根目录新增 `install-deps.sh`（macOS/Linux）
- 三个脚本都执行：`pip install -r backend/requirements.txt`
- 如果失败（权限问题），脚本应提示使用 `--user` 或管理员权限

### 页面链接跳转
- 修改 `start-erp.ps1`：后端启动成功后，自动调用 `Start-Process` 打开浏览器访问 `crafter-erp-ui/crafter-erp-ui.html`
- 修改 `start-erp.bat`：后端启动成功后，自动调用 `start` 打开浏览器访问 `crafter-erp-ui/crafter-erp-ui.html`
- 更新 `README.md`：补充"快速开始"小节，包含安装依赖命令和前端访问链接

## Impact

- Affected specs: 无
- Affected code:
  - `backend/crafter_erp/config.py`
  - `crafter-erp-ui/crafter-erp-ui.html`
  - `start-erp.ps1`
  - `start-erp.bat`
  - `stop-erp.ps1`
  - `stop-erp.bat`
  - `README.md`
  - 新增：`install-deps.bat`、`install-deps.ps1`、`install-deps.sh`

## ADDED Requirements

### Requirement: 后端使用新端口 8848
系统 SHALL 将后端 API 默认端口改为 `8848`，避免与 8000 等常见端口冲突，并允许通过环境变量 `PORT` 覆盖。

#### Scenario: 默认端口
- **WHEN** 用户直接运行启动脚本
- **THEN** 后端监听 `http://localhost:8848`

#### Scenario: 环境变量覆盖
- **WHEN** 设置环境变量 `PORT=9000` 后运行启动脚本
- **THEN** 后端监听 `http://localhost:9000`

### Requirement: 前端 API_BASE 与新端口一致
系统 SHALL 保证 `crafter-erp-ui.html` 的 `data-api-base` 与后端实际监听端口一致。

#### Scenario: 端口一致
- **WHEN** 后端使用默认端口 8848
- **THEN** HTML 中 `data-api-base="http://localhost:8848/api"`

### Requirement: 一键安装依赖脚本
系统 SHALL 在项目根目录提供跨平台一键安装脚本，自动安装 `backend/requirements.txt` 中的依赖。

#### Scenario: Windows 用户安装
- **WHEN** Windows 用户双击 `install-deps.bat` 或运行 `install-deps.ps1`
- **THEN** 自动执行 `pip install -r backend/requirements.txt`

#### Scenario: macOS/Linux 用户安装
- **WHEN** 用户运行 `./install-deps.sh`
- **THEN** 自动执行 `pip install -r backend/requirements.txt`

#### Scenario: 安装失败提示
- **WHEN** pip 安装因权限失败
- **THEN** 脚本提示用户使用 `--user` 参数或以管理员权限运行

### Requirement: 启动后自动打开浏览器
系统 SHALL 在启动脚本成功启动后端后，自动打开系统默认浏览器访问前端页面。

#### Scenario: PowerShell 启动
- **WHEN** 用户运行 `start-erp.ps1`
- **THEN** 后端启动成功后，浏览器自动打开 `crafter-erp-ui/crafter-erp-ui.html`

#### Scenario: BAT 启动
- **WHEN** 用户双击 `start-erp.bat`
- **THEN** 后端启动成功后，浏览器自动打开 `crafter-erp-ui/crafter-erp-ui.html`

### Requirement: README 快速开始
系统 SHALL 在 `README.md` 中提供"快速开始"说明，包含一键安装、启动、访问链接步骤。

#### Scenario: 新用户阅读 README
- **WHEN** 用户打开 README.md
- **THEN** 能看到可点击的或明确的前端访问地址

## MODIFIED Requirements

### Requirement: 停止脚本端口同步
停止脚本 `stop-erp.ps1` 和 `stop-erp.bat` SHALL 使用新端口 8848 查找并终止 uvicorn 进程。

#### Scenario: 停止服务
- **WHEN** 用户运行停止脚本
- **THEN** 终止监听 8848 的 uvicorn 进程
