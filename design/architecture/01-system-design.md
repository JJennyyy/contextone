# 技术架构与选型 ADR V1.0
状态：候选选型，尚未安装、运行、压测。版本、镜像架构、许可证在Spike锁定。

## 1. 设计目标
单机可部署、可替换模型、任务状态持久化、数据不默认出域、服务端强制权限、评测可重复。先模块化单体+独立worker，不为未来规模提前拆微服务。

```mermaid
flowchart TD
  UI[React Web 工作台 / 控制台] --> API[FastAPI 认证及业务API]
  API --> DB[(PostgreSQL 应用库 + pgvector)]
  API --> W[任务 Worker / 有界状态图]
  W --> C[Context Engine]
  C --> DB
  W --> G[模型网关]
  G --> L[本地推理 Ollama]
  G --> X[外部API 仅显式授权]
  W --> T[工具策略与参数校验]
  T --> R[(只读业务库 / 授权视图)]
  API --> O[本地 Trace / 审计]
  W --> O
  I[文档目录 / 增量索引] --> DB
```

## 2. 技术选型
| 层 | 首选候选 | 决策原因/备选 |
|---|---|---|
| Web | React+TypeScript+Vite；组件库任选一种；ECharts | 动态卡片与任务流；不做自定义前端代码生成 |
| API/worker | Python 3.12候选、FastAPI、Pydantic、SQLAlchemy/Alembic | 类型契约、异步API；耗时任务独立进程 |
| 存储 | PostgreSQL 17候选+pgvector，文件卷 | 单机减少服务数；业务库单独账号/连接池；后续对象存储 |
| 检索 | Postgres FTS（中文显式分词/术语），pgvector，RRF，轻量reranker可选 | 先精确向量检索基线，规模增长再HNSW并验证过滤召回；不先上ES |
| 文档 | Docling候选（文本/表格/布局），图片页可选本地视觉模型 | parser输出统一结构；扫描页不足时OCR或显式失败；安装兼容待测 |
| 模型 | OpenAI兼容接口适配器+Ollama本地候选；embedding单独接口 | 不假设所有模型支持同样工具/JSON/视觉；能力矩阵与契约测试 |
| Harness | 显式状态图+PG job/event/checkpoint；LangGraph候选用于图节点编排 | 自研产品契约，不自研通用框架；持久化/重放/interrupt须实测；不得同时用两套状态权威 |
| SQL | SQLGlot AST+认证查询模板+PG只读权限 | AST不是安全边界；数据库权限与视图是最后防线 |
| Trace | OpenTelemetry本地导出+PG业务事件；pytest、Playwright候选 | 关联trace_id/run_id，默认不采集全文/密钥 |
| 部署 | Docker Compose（web/api/worker/db）；本地Ollama可在宿主机 | 默认127.0.0.1绑定；服务内网；依赖版本与digest锁定；备份恢复 |

## 3. Context Engine
IntentContract: intent, business_domain, period, metric_candidates, constraints, requested_output。路由：精确术语/指标查询→认证对象；简单知识→单轮混合检索；复杂→分解问题、多次受控检索。先用服务端principal/ACL过滤再检索（不得在prompt里充当权限）。关键词与向量各取20、RRF k=60、重排前20取前6（初始参数，按Recall/NDCG实验调优）；中英混合语料先显式分词并对字段名/编号做精确匹配。证据对象包含 source/version/page/locator/acl/synthetic。按口径、资产、证据、用户约束分预算；动态压缩必须保留原引用和版本；不能混入越权内容。证据不足最多补检2次，仍不足进入澄清或partial。只将已认证、当前适用范围的指标用于计算；未认证内容仅作候选，不自动覆盖。检索/embedding更新以版本切换，失败保留旧版状态但撤销标记始终生效。

## 4. Agent Harness
单Agent状态机，工具注册表固定schema与allowlist，禁止任意shell、网页写入、业务库写入。典型路径：resolve_intent→resolve_context→clarify/plan→tool_policy→execute→verify→compose。每个节点的输入/输出、预算、状态、证据引用结构化。初始工具：search_knowledge, get_metric, find_assets, query_metric, execute_readonly_sql, make_chart, build_report。plan仅允许工具ID+JSON参数，模型不能注册工具。worker使用PG lease/heartbeat和幂等键（claim使用FOR UPDATE SKIP LOCKED，过期租约可恢复）。查询只读但可能重复消耗资源，记录result_ref+snapshot+参数哈希；报告生成按(run, artifact_type)幂等写入。等待用户输入将状态落库，释放worker租约；resume检查权限和数据版本，变化则重规划。至少验证取消、超时、模型429、格式错误、DB失败、进程kill、重复请求。限制步数/总时间/Token、查询次数；不可重试授权错误；退避重试2次候选。UI展示工具事件与状态，不展示私有推理链。

## 5. 安全与数据出域
应用鉴权+资源授权；不让模型决定访问控制。业务库执行角色非owner、非superuser、无BYPASSRLS、无DDL/DML权限；受控安全视图/数据库行策略（验证视图及RLS实际行为），按授权映射独立角色或安全会话策略，连接池不得残留角色。优先参数化认证指标查询。自由SQL仅单条SELECT/只读CTE，遍历整棵AST拒绝DML/DDL/SELECT INTO/多语句、系统schema、未许可视图/函数、文件/网络/扩展函数；禁止危险函数与未知函数，使用正向allowlist。DB read-only transaction、statement_timeout（初始10s）、行数上限500、结果字节上限1MB；聚合查询仍须耗时/资源限制。工具执行前再验身份和策略，报告读取及下载重新验源ACL，撤销缓存；已导出文件无法收回。日志脱敏、密钥env/secret、文件路径/上传限制、防SSRF与prompt injection。模型外部API默认关闭，显式开关+数据分类策略+域名allowlist，仅公开/合成数据可出域，原始客户编号、私有文档、访问令牌不得出域；embedding和rerank同样受控。完全离线、SSO、渗透测试另列后续，不把本地部署等同全面企业合规。

## 6. 资源与部署验证
个人电脑内存/芯片未知。8GB优先API+小型embedding，16GB可尝试小型量化本地模型（非保证），32GB以上再测试更大模型/视觉；实际内存取决于上下文和模型。优先本地解析和检索，API与本地推理可通过gateway切换；模型版本/维度改变需新索引。Docker Compose: web/API/worker/PG；宿主本地模型按系统独立配置，避免把未认证本地模型端口暴露到公网。迁移/健康检查/种子用户/本地日志/备份恢复说明；lockfile和镜像digest在spike后冻结。先公开小样本，逐步导入全部数据；记录机器/模型/并发/温度/延迟。

## 7. 核实参考
- pgvector 混合检索 https://github.com/pgvector/pgvector
- Ollama OpenAI兼容（仅子集） https://github.com/ollama/ollama/blob/main/docs/api/openai-compatibility.mdx
- LangGraph interrupt https://github.com/langchain-ai/docs/blob/main/src/oss/langgraph/interrupts.mdx
- SQLGlot AST https://github.com/tobymao/sqlglot/blob/main/posts/onboarding.md
- PostgreSQL RLS https://www.postgresql.org/docs/current/ddl-rowsecurity.html
- OpenTelemetry https://opentelemetry.io/docs/languages/python/instrumentation/
参考文档已查看，方案本身未做依赖兼容或性能验证。
