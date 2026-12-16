# 03 · Redis 与缓存（Q1–Q8）

## Q1 Redis 在项目中如何应用

**速办智库（标讯 AI）**
- 登录态：`UserSessionStore` / `TokenSupport`，token 放 Redis，带 TTL
- 服务号扫码登录：`WechatMpLoginService` 一次性 ticket 写 Redis，5 分钟 TTL；授权回调换 openid/unionid；轮询换 token
- AI 会话：`AiSessionService` 热状态在 Redis，MySQL 归档，7 天 TTL；服务端签发并绑定 userId
- AI 额度：`AiTokenQuotaService` 每日 token 用量，Redis 热数据 + `ai_usage_daily`
- AI 结果缓存：`AiResultCacheService`
- 支付/订单：幂等标记、防重、状态缓存（按模块）

**秒杀项目**
- Lua 库存扣减 + 一人一单；令牌桶/滑动窗口限流
- 订阅 ZSet（按订阅时间取最早未购用户）
- 多层缓存：本地 + Redis + 空值缓存 + 布隆过滤器
- 缓存失效经 Kafka 广播同步本地缓存
- `@RepeatExecuteLimit` 幂等标记（本地锁 + Redisson 公平锁 + TTL）

## Q2 高并发实现方式

**秒杀**
1. 入口：令牌桶 + 滑动窗口双限流（IP + 用户），前置资格令牌
2. 库存：Lua 原子校验 + 扣减；一人一单
3. 落库：Kafka 异步，把 DB 写移出同步链路
4. 一致性：扣减记录 + 对账日志 + 失败回滚 + 定时对账
5. 缓存：本地 + Redis + 空值 + 布隆 + 双重检查锁
6. 幂等：`@RepeatExecuteLimit`；分布式锁
7. 数据层：分库分表 + 路由表；雪花 ID

**平台/AI**
- 读多写少用缓存；AI 检索用有界线程池（8/256/CallerRunsPolicy）做背压
- 长耗时用 SSE 流式，避免一次性等待
- 额度前置拦截（每日 token 上限）

## Q3 设计一个固定容量缓存，数据结构选型

**核心**：`HashMap` + 双向链表，O(1) get/put。

- HashMap: key → Node
- 双向链表：头是最近使用，尾是最久未使用
- get 命中：把节点移到头
- put：存在则更新并移到头；不存在则新建到头；超容量删尾

Java 可用 `LinkedHashMap(accessOrder=true)` + `removeEldestEntry` 快速实现。

线程安全版本：`Collections.synchronizedMap(new LinkedHashMap(..., true))`、`ReentrantLock`、分段锁，或直接 `Caffeine`。

## Q4 工程实现上的考量

- 容量与淘汰策略：LRU / LFU / FIFO / W-TinyLFU
- TTL：过期与淘汰分开
- 命中率统计：hit/miss/eviction
- 并发：读写锁、分段锁、无锁读
- 空值缓存 / 穿透保护
- 缓存击穿：加载时只允许一个线程回源（Future / single-flight）
- 序列化与内存占用：对象头、key 长度
- 监控：命中率、内存、淘汰数、回源耗时
- 预热 / 刷新（refresh-ahead）
- 一致性与失效广播
- 降级：缓存不可用时是否放行

## Q5 API 怎么设计

- 资源导向：`/api/orders/{id}`，动词用 HTTP method
- 统一响应：`{code, message, data}`；错误码可定位
- 状态码：200/201/204/400/401/403/404/409/429/500
- 分页：cursor 或 page/size；排序参数
- 幂等：支付/下单用幂等键（out_trade_no）
- 鉴权：token + 权限
- 校验：参数校验、长度、枚举
- 版本：`/v1` 或 header；向后兼容
- 限流：429 + Retry-After
- 文档：OpenAPI
- 时间统一 ISO 8601 / 时区

**本项目示例**：`POST /subanzhiku/api/.../order` 先落库再下单；回调按 `out_trade_no` 幂等。

## Q6 缓存容量为 0 怎么办

- 视为禁用缓存：get 直接 miss，put 不存任何东西
- 不要除零、不要无限循环、不要分配节点
- `size() <= 0` 时 `put` 直接返回；`get` 返回 null
- 统计照常（hit=0，miss 增加），可打 warn
- 若用 `LinkedHashMap`，`removeEldestEntry` 返回 `size() > 0` 即永远淘汰

## Q7 缓存设计边界条件

- key：空、null、超长、哈希冲突
- value：null、超大对象、不可序列化
- 容量：0、负数、1
- TTL：0、负数、溢出、同一时刻过期
- 并发：同时 get/put/evict；更新已有 key
- 淘汰边界：容量满时插入
- 统计：计数溢出、时钟回拨（用单调时钟）
- `computeIfAbsent` 递归更新同一个 map 可能死循环

## Q8 怎样保证缓存的线程安全

- 最简单：方法级 `synchronized`（读多写少时竞争大）
- `ConcurrentHashMap` 只保证 map 安全，LRU 链表仍需锁
- 分段锁：按 key 哈希分 N 段，每段独立 LRU；近似全局 LRU
- 读路径优化：读不加锁 + 版本号/CAS 更新链表，或用 Caffeine（W-TinyLFU，读近无锁）
- 加载保护：single-flight，避免缓存击穿时多线程同时回源
- 不要在持锁时做慢操作（DB/HTTP）
- 值对象不可变，避免外部修改
