# S0 实际验证记录
验证环境：Linux 容器，Python 3.13.5，Node v22.16.0（仅用于 JS 语法检查）。未在用户 Mac 上执行。

- `python -m pytest -q`：7 passed（0.54s），覆盖鉴权与资产过滤、运行记录与 owner 隔离、证据 ACL、无证据、重复导入与删除/旧证据失效、API 出域许可/受限证据拒绝、模型契约成功和错误引用拒绝。模型契约测试采用 HTTP 客户端测试替身，非真实模型调用。
- `node --check`：浏览器 JS 语法检查通过；无真实浏览器端到端测试。
- `python -m app.cli eval`：6/6 检索冒烟样例通过，详细记录见 evaluation-smoke.json（非答案正确率）。
- 启动真实 Uvicorn HTTP 服务器，在临时数据库初始化三份样本文档及随机令牌，通过 curl 访问 /health、/ 和 POST /api/v1/tasks；结果 succeeded / extractive，返回 2 条原文引用，事件 run.started → tool.finished → run.succeeded。单次容器运行记录：检索 2ms、任务 6ms；并非 P95、生产性能或 Mac 基准。
- 未实测：真实外部模型 API、Ollama、本机 Mac 安装、公开交易数据下载导入、真实浏览器交互、并发及负载、PDF 解析专项、任务恢复和部署/安全全量验收。

结论：轻量知识闭环容器侧冒烟通过；S0 技术验证仍需目标机和真实模型补验。不能宣称完整 S0 门禁完成，更不能宣称生产级系统。
