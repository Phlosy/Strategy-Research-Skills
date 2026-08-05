# 生命周期门禁

## 允许的主路径

- `idea -> draft`：SR Create 形成 Strategy Brief，用户确认后进入 draft。
- `draft -> candidate`：SR Research 的预注册得到确认，原始信号存在证据，且形成可复现 Candidate。
- `candidate -> challenger`：SR Experiment 锁定 Champion 后创建单一变化的 Challenger。
- `challenger -> candidate`：实验结论为 `promote` 时创建新的 Candidate 版本；不得覆盖 Champion。
- `candidate -> frozen`：SR Freeze 对锁定候选、独立数据和预先门槛完成验证。

## 终止与证据不足路径

- `idea -> stopped`、`draft -> stopped`：用户接受停止建议，保留停止理由和已有证据。
- `draft -> no_edge`：原始信号未通过预测信息门禁；不得继续研究依赖它的状态、退出或组合。
- `draft -> insufficient_evidence`：数据、样本或工具不足以判断；不得写成 `no_edge` 或成功。
- `challenger -> rejected`：实验的预注册主要门槛失败；Champion 保持不变。
- `challenger -> insufficient_evidence`：实验无法可靠区分通过或失败；保留所有已尝试结果。
- `candidate -> rejected`：冻结硬门槛失败；修改必须新建 Experiment、Candidate 和 Freeze ID。
- `candidate -> insufficient_evidence`：冻结所需独立性、工件或测试不足；不得换名重跑同一锁定集。

## 失败后的转向

- `no_edge`、`reject`、`insufficient_evidence` 是研究结论，不是研究终点：按 `failure-pivot-protocol.md` 归因、检索外部证据并提出转向方向，再走新的预注册；不允许原地重试同一机制族。
- 同一机制族连续失败 ≥2 次后，下一次同族尝试必须引用新的外部证据（≥2 个不同 EV ID）或换族；≥3 次硬停该族，除非用户明确覆盖。
- 转向文档进入新预注册前必须通过 `validate_pivot_proposal.py`，未通过不得创建新的 Preregistration 或 Experiment。

## 状态语义

- `stopped`：理论、数据或执行前提不可行，用户接受停止建议。
- `exploratory`：用户在停止建议后仍要求探索；标签必须跨阶段继承，不能伪装成确认性结果。
- `no_edge`：原始信号没有可复现预测信息；跳过依赖它的状态、退出、组合和冻结研究。
- `insufficient_evidence`：样本、工具、数据或关键测试不足；不得改写成 `no_edge` 或成功。
- `rejected`：Candidate 或 Freeze 未通过预注册门槛；原 Candidate 仍可作为新 Experiment 的只读父版本，但不能复用失败的 Freeze ID。

## 运行结束要求

- 每个 Skill 每次运行结束必须输出本 Skill 预设的编号下一步选项（见 `handoff-recommendation.md`），并按本次实际结果在对应选项后标注（推荐），不固定为第 1 项；用户可直接回复数字选择。
- 交接建议必须点名 `$sr-xxx` 并给出输入条件（Strategy Case 路径、父 SHA-256、Evidence Ledger 路径），不能只写“下一步继续研究”。

## 禁止转换

- `frozen -> candidate: forbidden`：冻结版本的任何改变必须新建 Experiment、Candidate 和 Freeze ID。
- `rejected -> frozen: forbidden`：失败后不能在同一 Freeze ID 内回调参数或复用已查看的锁定集。
- 未确认 preregistration 不得写策略代码、运行选择性回测或消费锁定测试集。
- 未确认 Experiment Preregistration 不得创建或运行 Challenger，不得执行任何结果后实验；预注册范围变化必须更新文档并重新确认。
- 未通过 `validate_gates.py preregistration` 的预注册视为未确认：不得进入实现、实验或冻结。交接前必须通过 `validate_handoff.py`，否则阻断。
- 看到结果后产生的新参数、过滤器、退出或组合规则必须登记 Experiment Request。

每次交接必须保留相同 `strategy_id`、上游工件路径、`parent_sha256`、Evidence ID 引用、探索标签和语言偏好。哈希不匹配、父状态未知或引用不存在时停止。
