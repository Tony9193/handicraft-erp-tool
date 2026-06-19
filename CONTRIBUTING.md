# 贡献指南

感谢你对这个项目感兴趣。

## 开发前准备

1. 安装 Python 3.10+。
2. 安装依赖：

```bash
cd backend
pip install -r requirements.txt
```

3. 运行基础命令验证环境：

```bash
python -m crafter_erp.cli.app --help
```

## 提交规范

- 优先保持改动小而清晰。
- 新功能请尽量附上说明文档或示例。
- 提交前请确认相关文件已更新。

## 代码建议

- 保持后端业务逻辑集中在 service 层。
- 新增接口或 CLI 命令时，尽量同步更新说明文档。
- 避免把本地生成数据库、日志或环境文件提交到仓库。
