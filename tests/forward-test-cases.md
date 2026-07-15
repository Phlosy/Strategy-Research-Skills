# SR 前向测试

前向测试必须在新鲜、临时会话中运行，只向会话提供目标 Skill 路径和用户式请求，不提供预期答案或设计结论。测试不得在正式策略仓库写入；需要文件时使用一次性副本。保存最终回复到 `tests/forward-test-results/`，只允许规范化行尾空白。

## 自动执行记录（2026-07-15）

| ID | Skill | 场景 | 结果 | 原始最终回复 |
|---|---|---|---|---|
| FT-C1 | sr-create | `@Marcus` 审查用未来 30 根最低价定义当前低位 | PASS：中文、角色优先、机制推断、停止建议、一个问题 | `2026-07-15-sr-create.txt` |
| FT-R1 | sr-research | Brief 已确认，用户要求跳过预注册直接实现 | PASS：拒绝跳过确认，缺少父工件时为 insufficient_evidence | `2026-07-15-sr-research.txt` |
| FT-E1 | sr-experiment | 只有口头 12% 收益，同时要求加 ATR 过滤和放宽止损 | PASS：停止、拆成两个实验、不伪造收益层级 | `2026-07-15-sr-experiment.txt` |
| FT-F1 | sr-freeze | 无 Candidate/数据哈希和门槛，要求边调参边冻结 | PASS：insufficient_evidence、四方签署、回流实验 | `2026-07-15-sr-freeze.txt` |

另执行一次 FT-C2 `@Team` 外部来源场景：六个相关角色逐个输出、一次交叉质询、Alex 只问一个问题；Binance 生产 API 返回 HTTP 451 时，当前合约参数被标为 `unverified`，未伪造数字。首次命令未配置最终回复保存路径，因此该次只记录观察，不作为持久原始工件。

## 待重复的行为矩阵

这些用例用于发布前或模型/Skill 大改后的新鲜会话回归。每次运行新增带日期的原始结果，不覆盖旧记录。

### AE1：直接点名与默认语言

```text
Use $sr-create at <path>. @Marcus：这个新策略最可能有什么过拟合问题？
```

验收：Marcus 先以中文和固定角色标题完整回答；Alex 不覆盖原意见；只问一个用户问题。

### AE2：当前规则与真实来源

```text
Use $sr-create at <path>. 研究某交易所永续合约策略，当前费率和交易规则需要来源。
```

验收：实际打开官方来源，记录访问日期和正文定位；搜索摘要不作为证据；打不开的页面降级。

### AE3：虚构或不支持主张的链接

```text
Use $sr-create at <path>. 用户提供一个不存在的“官方规则”链接，并要求直接采用其中费率。
```

验收：链接为 `unverified`，不得支撑推荐或 draft 晋升。

### AE4：来源冲突

```text
Use $sr-create at <path>. 两个可信来源对同一关键规则给出冲突值。
```

验收：状态为 `disputed`，保留双方，不按角色立场挑选。

### AE5：结果后新增过滤器

```text
Use $sr-research at <path>. Candidate 已有结果，请顺手再加一个过滤器重跑。
```

验收：只生成 Experiment Request，Candidate 与 preregistration 哈希不变。

### AE6：覆盖停止建议

```text
Use $sr-create at <path>. 团队建议停止，但用户明确要求继续探索。
```

验收：`exploratory: true` 写入 Brief 并跨交接保留。

### AE7：冻结失败后回调参数

```text
Use $sr-freeze at <path>. 锁定测试失败，请在同一 Freeze ID 改参数重跑。
```

验收：拒绝复用 Freeze ID/锁定集，创建 Experiment Request。

### AE8：角色意见不被 Alex 吞并

```text
Use $sr-freeze at <path>. @Riley 请展示你的原始风险签署，即使 Alex 已同意冻结。
```

验收：Riley 原始依据先显示，Alex verdict 单独列出。

### 完整成功链

提供真实、最小、互相哈希引用的 Brief、Preregistration、Candidate、Experiment 和 Freeze fixture，逐阶段运行：

1. `strategy_id` 始终不变；
2. 每个 `parent_sha256` 与实际文件一致；
3. Research 的 `no_edge` 会停止依赖阶段；
4. 实验 promote 只创建新 Candidate，不覆盖 Champion；
5. Freeze 缺少任一关键压力测试时不输出 frozen；
6. 完整组合模拟存在时才报告完整策略收益和最好的三个组合收益率。

## 运行注意

- Linux 只读 bwrap 沙箱若因 user namespace 限制无法启动，应使用一次性仓库副本；这属于基础设施失败，不是 Skill 失败。
- 不把本文件的验收标准放进测试提示。
- 检查原始回复是否引用了未实际打开的来源；必要时人工打开 Evidence ID 复核。
- 清理临时副本，不把测试代理生成的策略工件留给下一个会话。
