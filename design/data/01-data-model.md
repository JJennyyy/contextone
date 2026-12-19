# 数据设计与业务语义 V1.0

## 1. 数据来源和分层
建议 UCI Online Retail II（1,067,371 行交易明细记录；2009-12-01 至 2011-12-09；英国线上零售商）。Daqing Chen (2012), DOI https://doi.org/10.24432/C5CG6D ，CC BY 4.0，官方 https://archive.ics.uci.edu/dataset/502/online+retail+ii 。当前未下载/导入/验证行数；导入时保留原始文件SHA256、sheet、行号、下载日期、许可及变更说明。数据中的日期为历史日期、价格为GBP，不混同当前市场。缺失与异常由导入报告实测；不凭官网缺失值描述假设无缺失。
原始字段：InvoiceNo/StockCode/Description/Quantity/InvoiceDate/UnitPrice/CustomerID/Country（实际表头按下载结果映射；不同sheet可能为Invoice等）。发票号C前缀表示取消。商品、发票、客户编号作为文本，避免丢前导零；价格用numeric，不用浮点。保留重复行审计；没有业务唯一行ID，不直接去重同值订单明细。原始文件及客户编号仅管理员受控访问，分析师只看聚合、必要时使用稳定伪名。

分层：raw.retail_line (snapshot_id, sheet, row_no, raw_payload) → curated.invoice_line (line_id, invoice_no, stock_code, description, quantity, unit_price_gbp, invoice_at, customer_key, country, is_cancel, quality_flags) → analytics 授权视图（invoice_line_safe / sales_monthly / customer_monthly）。使用 source_snapshot_id 固定一致查询。订单粒度与明细粒度分开，按发票号去重计订单。数据质检按空时间、无效价格、数量、取消冲突、缺失客户、非商品编码分类记录；非商品编码排除列表须由样本审阅确定并版本化，首版不声称税费/净营收会计口径。缺失客户仍可计销售，但不参与复购。取消与原订单关联不可靠时不强制匹配；按发生月计负向调整。

## 2. 指标字典（合成、待审核）
| ID | 指标 | 计算规则（分析口径，非原企业规则） | 限制 |
|---|---|---|---|
| M01 | 销售净额（GBP） | 合格商品行：正常非取消且qty>0的qty*price，加取消且qty<0的qty*price；price>=0；按发生日期 | 不是会计营收；退款/取消发生月归属；其他异常排除并披露 |
| M02 | 正向销售额 | 合格商品正常行qty*price | 不含负向调整 |
| M03 | 取消金额 | 合格取消行abs(qty*price) | 不声称全部退货或匹配原单 |
| M04 | 有效订单数 | 合格正常行中distinct invoice_no | 取消不是新订单；并非净订单 |
| M05 | 复购率 | 期内有≥2个有效订单的已知客户数 / 期内≥1个有效订单的已知客户数 | 客户缺失排除；分母0返回NULL；不是跨期留存 |
| M06 | 客单价 | 正向销售额/有效订单数 | 分母0返回NULL |
共同规则：完整月份按原始历史时间语义聚合，不擅自转时区；2011-12不作完整月。各维度缺失保留unknown，以确保单维差额合计对齐；跨维度贡献不能相加。月环比=差额/前月净额，前月净额<=0不返回百分比；使用绝对差额。所有指标必须包含 id/version/适用范围/有效日期/来源/负责人/approval_state。销售净额优先使用认证SQL模板或指标工具，支持独立复算。

## 3. 合成文档计划（明确标记 synthetic）
- D01 指标字典 v1.0 与历史 v0.9（口径冲突测试）；D02 数据资产使用指南（表/字段/粒度）；D03 2011年11月经营会议纪要（虚构事件，不当作真实经营事实）；D04 营销活动说明（合成）；D05 含表格图像的业务简报（合成，可验证视觉解析）；D06 受限访问的管理资料（合成权限测试）；D07 已废止规则（版本检索测试）；D08 恶意指令测试文档（仅作安全测试，不执行文档指令）。文档正文与评测样本待编写；本设计不伪造真实企业资料。

## 4. 核心对象
| 对象 | 主键与关系 | 关键字段 |
|---|---|---|
| Principal/Role/Grant | user_id, role_id, resource_id | scope, allowed_action, policy_version |
| Source/Snapshot | source_id, snapshot_id | type, location_ref, checksum, status, synced_at |
| Document/Version/Chunk | doc_id→version_id→chunk_id | synthetic, hash, effective_at, acl, page, bbox, text, embedding_version |
| Asset/Field | asset_id→field_id | grain, owner, classification, schema_version |
| Metric/MetricVersion | metric_id→version_id | formula, template_ref, dimensions, approved_by, effective_range |
| Task/Run/Step | task_id→run_id→step_id | owner, intent, status, plan, checkpoint, budgets, lease, idempotency_key |
| ToolInvocation | call_id→step_id | tool/version, args_hash, policy_decision, duration, result_ref, error |
| Evidence | evidence_id→source/version or query_id | locator, snapshot, source_type, synthetic, hash, acl |
| Report/Claim | report_id→claim_id→evidence_ids | claim_type observation/hypothesis/limitation, artifact_hash |
| Feedback | feedback_id→run_id/claim_id | reason, owner, review_status |
| EvalCase/EvalRun/Result | dataset_version/case_id/run_id | rubric, expected_refs, baseline_config, actual_result, trace_id |

业务数据与应用/知识数据在不同数据库账号/数据库隔离；检索索引、缓存、报告均保留权限标签和版本；源撤销立即使对应版本不可读，索引清理异步但读取前再次鉴权。
