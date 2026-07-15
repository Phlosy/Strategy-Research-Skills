# 生命周期门禁

## 允许的主路径

- `idea -> draft`：SR Create 形成 Strategy Brief，用户确认后进入 draft。
- `draft -> candidate`：SR Research 的预注册得到确认，原始信号存在证据，且形成可复现 Candidate。
- `candidate -> challenger`：SR Experiment 锁定 Champion 后创建单一变化的 Challenger。
- `challenger -> candidate`：实验结论为 `promote` 时创建新的 Candidate 版本；不得覆盖 Champion。
- `candidate -> frozen`：SR Freeze 对锁定候选、独立数据和预先门槛完成验证。

## 终止与特殊状态

- `stopped`：理论、数据或执行前提不可行，用户接受停止建议。
- `exploratory`：用户在停止建议后仍要求探索；标签必须跨阶段继承，不能伪装成确认性结果。
- `no_edge`：原始信号没有可复现预测信息；跳过依赖它的状态、退出、组合和冻结研究。
- `insufficient_evidence`：样本、工具、数据或关键测试不足；不得改写成 `no_edge` 或成功。
- `rejected`：Candidate 或 Freeze 未通过预注册门槛。

## 禁止转换

- `frozen -> candidate: forbidden`：冻结版本的任何改变必须新建 Experiment、Candidate 和 Freeze ID。
- `rejected -> frozen: forbidden`：失败后不能在同一 Freeze ID 内回调参数或复用已查看的锁定集。
- 未确认 preregistration 不得写策略代码、运行选择性回测或消费锁定测试集。
- 看到结果后产生的新参数、过滤器、退出或组合规则必须登记 Experiment Request。

每次交接必须保留相同 `strategy_id`、上游工件路径、`parent_sha256`、Evidence ID 引用、探索标签和语言偏好。哈希不匹配、父状态未知或引用不存在时停止。
