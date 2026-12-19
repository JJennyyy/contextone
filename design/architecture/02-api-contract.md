# API 与事件契约（设计稿）
前缀 /api/v1；所有业务接口鉴权，服务端由principal注入组织/权限，拒绝客户端自传role。统一错误 {error:{code,message,request_id,retryable}}，禁止泄露不可见资源存在性/内部栈。不存在和不可见资源返回统一404，功能权限不足403。

| 方法/路径 | 作用 | 契约 |
|---|---|---|
| POST /tasks | 建任务 | {query,intent?,selected_sources?}；Idempotency-Key；202 {task_id,run_id,status} |
| GET /tasks | 历史 | cursor分页，按owner/共享授权过滤 |
| GET /tasks/{id} | 详情 | status, plan, required_input, report_ref, latest_seq |
| GET /runs/{id}/events | SSE | Last-Event-ID续传；event_id递增；每次连接鉴权，撤权后结束 |
| POST /runs/{id}/resume | 确认口径/计划 | {expected_state_version,input}；409过期版本；重新验权限 |
| POST /runs/{id}/cancel | 取消 | 幂等，202，终态返回当前状态 |
| POST /runs/{id}/retry | 新运行 | 新run关联旧run；重新验证数据版本与权限 |
| GET /assets /metrics | 资产/指标列表 | keyword, state, cursor；授权可见过滤 |
| GET /metrics/{id} | 指标详情 | version, definition, dimensions, evidence_refs |
| GET /reports/{id} | 报告 | claims, charts, evidence_refs；重新验每条证据授权 |
| GET /evidence/{id} | 证据 | source_kind, version, page, locator, synthetic, excerpt/query_ref |
| POST /feedback | 反馈 | run_id,claim_id?,reason,comment；不直接修改指标 |
| POST /admin/sources/{id}/sync | 同步 | admin scoped权限；job_id；增量幂等 |
| POST /admin/metrics/{id}/approve | 审核 | draft_version,expected_version；写审计 |
| POST /eval/runs | 评测 | dataset_version,config_ids；202；仅评测权限 |
| GET /eval/runs/{id} | 实验结果 | per_bucket metrics, denominators, errors, config_hash |

事件：{seq,run_id,type,step_id?,status?,at,trace_id?,payload}，type=run.started / plan.ready / input.required / tool.started / tool.finished / evidence.added / run.partial / run.succeeded / run.failed / run.cancelled。仅公开工具活动与结构化摘要，不输出内部推理链、密钥或未授权文本。终态事件在事务中持久化。客户端按seq去重；断连重放；取消与恢复通过expected_state_version并发控制。

错误类别：INPUT_AMBIGUOUS（需澄清）、NO_EVIDENCE（partial）、POLICY_DENIED（不可重试）、SQL_REJECTED（不可自动执行）、SOURCE_STALE（重新确认）、MODEL_TIMEOUT（有限重试）、BUDGET_EXCEEDED（停止）、CANCELLED、INTERNAL（脱敏）。
