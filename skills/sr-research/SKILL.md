---
name: sr-research
description: 将已确认的 Strategy Brief 或明确策略需求预注册为可执行研究计划，随后实现初始策略、运行滚动走步回测并报告候选结果。用于初次落地策略、研究原始信号预测信息、市场状态、退出、组合风险，或解释已有回测的收益层级；不用于看到结果后追加规则或调参、不用于隔离 MFE/MAE 优化，也不用于最终冻结。
---

# SR Research

把规划和首次落地作为同一个有确认边界的研究阶段：先只读检查和预注册，等待用户确认，再实现、回测和报告。

## 契约

- `input_state: draft`
- `output_state: candidate`
- 接受：已确认 Strategy Brief；也可把旧 `strategy-research/v1` 工件作为只读来源导入。
- 输出：Research Preregistration、可复现代码与工件、Candidate Report，或 `no_edge` / `insufficient_evidence` 报告。
- 交付位置：统一写入 `<项目根>/Docs/sr-research/`，命名 `<strategy_id>-<artifact_type>.<ext>`；规范见 `references/output-paths.md`，不得写入 Skill 安装目录。
- 终态：形成可复现候选为 `candidate`；原始信号失败为 `no_edge`；证据不足为 `insufficient_evidence`；前提不可行且用户接受停止为 `stopped`。
- 看到结果后产生的新规则、参数或组合只能登记 Experiment Request，不能在本次运行继续搜索。

开始时读取：

1. `references/research-execution-protocol.md`
2. `references/metrics-and-reporting.md`
3. `references/evidence-source-protocol.md`
4. `references/language-policy.md`
5. `references/lifecycle-gates.md`
6. `references/role-roster.md`
7. `references/strategy-case-contract.md`
8. `references/output-paths.md`
9. `references/handoff-recommendation.md`

## 工作流

1. 验证上游 `strategy_id`、状态、用户确认、探索标签、Evidence ID 和哈希。运行 `scripts/validate_handoff.py`（父工件 → 预注册草案），父文档的未解决分歧与 Evidence ID 未被逐项引用或父哈希未记录时阻断交接。旧工件只读导入并记录原路径与 SHA-256。
2. 只读检查目标仓库、数据目录、回测框架、现有测试和可用工具。不得先写代码或先跑用来选规则的回测。
3. 召开研究启动会：先回顾 Create 移交的调研工作划分、Evidence Ledger 与未解决分歧，再组织相关角色综合讨论调研范围、数据与工具边界、指标口径和分工；只给实际需要的角色分配任务，不要求全员参与，并明确记录“本轮不参与”的角色。
4. 每名被分配角色按角色思考协议输出自己的研究方案（调研或实现计划），Alex 汇总成预注册草案。
5. 用 `assets/research-preregistration-template.md` 锁定数据、事件时序、费用、滑点、基线、参数预算、调研分工与角色方案、Walk-forward、purge/embargo、指标、阶段门禁和停止条件。
6. 向用户展示预注册并取得明确确认。确认后先运行 `scripts/validate_gates.py` 的 preregistration 命令校验预注册文档，通过才允许进入实现；未通过视为未确认。确认前不写策略代码、不运行正式研究、不消费锁定测试集。
7. 确认后在目标仓库实现最小可复现版本和测试，按研究协议依次执行原始信号、市场状态、退出、组合风险；每个阶段失败时跳过依赖阶段。
8. 保存配置、代码哈希、数据范围、随机种子、逐笔交易、每折结果、资金曲线、MFE/MAE 和成本明细。
9. 使用 `assets/candidate-report-template.md` 报告。明确区分三层收益，绝不把归一化远期收益称为策略总收益。
10. 结果后新增想法只写 Experiment Request，保留当前 Candidate 文件与哈希不变。

## 角色访问

研究启动会上，Alex 按实际需求分工；被分配角色先出自己的方案再进入实现，未被分配的角色记录“本轮不参与”，不强制全员出席。

用户在研究中使用 `@Quinn`、`@Maya`、`@Ethan`、`@Riley` 或 `@Marcus` 时，按当前 Case 和已生成工件展示该角色的独立判断；Alex 可以组织，但不能用总体报告替代角色意见。外部事实仍须引用合格 Evidence ID。

## 收益表述硬约束

- `signal_forward_return`：固定观察窗内的方向调整价格变化，用于判断信号是否含预测信息。
- `volatility_normalized_forward_return`：上述原始远期收益除以入场时可知的波动率尺度，只是跨资产/状态诊断量；报告必须同时给公式与未归一化收益。
- `trade_return`：按明确退出规则、成交和成本得到的逐笔净收益。
- `portfolio_return`：结合初始资金、仓位、并发、拒绝信号、杠杆、现金和复利后的资金曲线收益。

只有第四层实际运行且输入齐全时才能回答“完整策略收益率”。否则明确写：`完整策略收益：不可用`，并列出缺少的组合模拟要素。

## 运行结束建议

每次运行结束并交付产物后，按 `references/handoff-recommendation.md` 输出本 Skill 预设的编号选项（一/二/三/四/五），并根据本次实际结果（`candidate` / `no_edge` / `insufficient_evidence`、证据缺口）在对应选项后标注（推荐），不固定为第 1 项；用户直接回复数字选择。

## 停止条件

- 原始信号门禁为 `no_edge`：停止，不用退出、仓位或过滤器制造盈利 Candidate。
- 样本、数据时间戳、成本模型或工具不足：输出 `insufficient_evidence`，不改写为信号无效。
- Preregistration 未确认：停止并等待用户。
- 用户要求结果后调参、增加过滤器、修改退出或风险配置：交接 `sr-experiment`。
- 用户要求锁定候选的独立压力测试：交接 `sr-freeze`。
