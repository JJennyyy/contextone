# ContextOne | V1.0 产品设计与技术方案
2026-12-11 · 已确认方向，设计基线候选，未进入实际开发

## 阅读顺序
1. [产品需求 PRD](prd/01-prd.md)：目标、JTBD、功能、验收、状态。
2. [数据与对象模型](data/01-data-model.md)：UCI 来源、数据字典、指标口径、实体。
3. [交互规格](prd/02-interaction.md) / [离线交互原型](prototype/index.html)：原型为固定模拟流程，无后端、无真实查询。
4. [技术架构及 ADR](architecture/01-system-design.md)：组件、运行时、检索、权限、部署。
5. [API 契约](architecture/02-api-contract.md)：接口、SSE、错误与权限。
6. [评测与验收](evaluation/01-evaluation.md) / [验收样例](evaluation/acceptance-cases.jsonl)：尚无实测值。
7. [开发实施计划](delivery/01-roadmap.md)：阶段门禁、证据与能力沉淀映射。
8. shaping/：保留原工作区历史及用户确认记录。

## 决策与边界
数据源建议 UCI Online Retail II；首版 PostgreSQL+pgvector、Python/FastAPI、React/TypeScript、单 Agent 有界运行时、模型网关。技术选型未实际压测；不承诺完全离线、SSO、高可用或真实商用。公开历史交易和合成文档严格分离。当前交付是设计与可点击原型，不是生产系统、不是实际部署、不包含原始数据下载或真实评测结果。
