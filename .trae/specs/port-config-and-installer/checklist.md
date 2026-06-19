# Checklist

- [x] `backend/crafter_erp/config.py` 默认端口为 8848
- [x] `backend/crafter_erp/config.py` 支持环境变量 `PORT` 覆盖
- [x] `crafter-erp-ui/crafter-erp-ui.html` 的 `data-api-base` 为 `http://localhost:8848/api`
- [x] `start-erp.ps1` 使用端口 8848 启动 uvicorn
- [x] `start-erp.ps1` 启动成功后自动打开浏览器访问前端页面
- [x] `start-erp.bat` 使用端口 8848 启动 uvicorn
- [x] `start-erp.bat` 启动成功后自动打开浏览器访问前端页面
- [x] `stop-erp.ps1` 使用端口 8848 停止 uvicorn
- [x] `stop-erp.bat` 使用端口 8848 停止 uvicorn
- [x] `install-deps.bat` 存在且能安装 `backend/requirements.txt`
- [x] `install-deps.ps1` 存在且能安装 `backend/requirements.txt`
- [x] `install-deps.sh` 存在且能安装 `backend/requirements.txt`
- [x] 安装脚本在安装失败时给出友好提示
- [x] `README.md` 包含"快速开始"小节
- [x] `README.md` 说明一键安装脚本
- [x] `README.md` 说明前端访问方式
