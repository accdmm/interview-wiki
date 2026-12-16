# 02 · CVTE 一面面经（14 题）

## Q1 实习工作介绍

**安全口径**：先说"平台主业务是标讯检索，AI 是问答模块"，再说"我负责问答链路的 Java 侧：检索计划、混合召回、证据分池与引用绑定；文档侧 Python 出结构契约，Java 做投影"。

**坑**：公司名写全称；不要只说"解析表格/附件"，要和简历的检索主线对齐；"更精确"要给度量（48 case 三段回归）。

## Q2 SSE 为什么不用 WebSocket

- 单向推送；HTTP 兼容；不用管 WS 心跳/重连
- 本项目是 `POST /stream`，`EventSource` 只支持 GET、不能带 Authorization → 实际用 `fetch` 读流手动解析
- SSE 的坑：Nginx 缓冲、长连接超时、POST 不能 `Last-Event-ID`
- 双向高频/二进制才用 WebSocket

## Q3 输入 URL 到页面返回

解析 URL → DNS（浏览器 / 系统 / hosts / 递归）→ TCP 三次握手 → TLS（证书、密钥）→ HTTP 请求 → CDN / SLB / Nginx → Filter / Interceptor / Controller / Service → MySQL / Redis → 响应 → DOM / CSSOM / JS / 布局绘制。

补：默认 `Keep-Alive` 复用，不是每次四次挥手；缓存 Cache-Control / ETag / 304。

## Q4 客户端宕机后如何重连

- TCP：没有宕机通知，靠心跳 / 超时发现半开
- 应用层：指数退避 + 抖动重连；刷新 token
- 业务层：游标续传 + 消息幂等；状态放 Redis / MySQL，不依赖连接内存
- SSE：`EventSource` 有 `Last-Event-ID`；POST 场景要前端记序号

## Q5 RAG 文档切割

四类：结构（标题/段落/表格）、滑窗、语义、父子。

本项目：结构优先 + Parent-Child。Child 负责命中，Parent 回表补上下文且只作 Context；overlap 用完整句子；表格单独成块保留行列。

**坑**：不是"父块省 token"；是"Child 命中、Parent 补上下文"。

## Q6 如何选向量数据库

维度：规模、过滤、一致性、运维、生态。

本项目：pgvector 向量 + ES BM25 两路。选 pgvector：能跟 SQL 过滤同查、同库一致、团队已有运维。千万级 / 高写 / 低延迟时考虑 Milvus / Qdrant。

**坑**：不要说"pg 性能比 MySQL 好"。

## Q7 千万级表现

- 构建慢：HNSW 图更新
- 延迟高：`ef_search` 调大；索引放不进内存换页
- 召回降：近似搜索覆盖不够
- 内存：图 + 向量近似线性
- 运维：重建 / 分片 / 备份重

缓解：过滤前置、降维、量化、冷热分离、专用向量库。

## Q8 千万级内存估算

`内存 ≈ 条数 × 维度 × 4 字节`
1000 万 × 768 维 ≈ 30 GB；HNSW ×1.5–2 → 生产按 40–60 GB 准备；量化 / 降维压到 1/2–1/4。要压测。

## Q9 RAG 评测指标

- 检索：Hit Rate / Recall@K / MRR / nDCG / Context Precision
- 生成：Faithfulness / Answer Relevance / Citation 合法性
- 端到端：Answer Correctness / 人工评分
- 本项目：48 case 三段回归 → BLOCKING_FAIL / OBSERVATION_ONLY

## Q10 提高召回率

- 检索前：query rewrite、子问题拆解、HyDE、多变体
- 检索中：混合召回、调阈值、去重（citation identity）
- 检索后：Cross-Encoder rerank、扩大窗口、兜底重试

代价：延迟、成本；用固定召回集对比。

## Q11 接口耗时排查

F12 Timing 分段 → Nginx `$upstream_response_time` → 服务端 trace 分段 → DB 慢查询 / Redis / 外部通道 → 响应大小。

**坑**：先看 TTFB；200 不等于不慢；"堆栈溢出"说法不对（应是 OOM / 线程池打满）。

## Q12 手撕

见 [06-手撕题](06-手撕题.md)。

## Q13 课程外学了什么

按「动机 → 行动 → 产出」讲；不要说"Claude 泄露源码"；产出要具体（工具数、任务、文字记录）。

## Q14 学习 AI 的路径

应用 → 原理 → 工程：
- 应用：temperature、Prompt、function calling
- 原理：embedding、RAG vs 微调
- 工程：Agent loop、harness、预算、可观测
- 落到项目：RAG 检索/融合/引用 + Agent 工具注册/预算

**坑**：模型本身不检索；temperature 是采样随机性；function calling 是"传 schema → 模型返回调用 → 执行 → 回灌"。
