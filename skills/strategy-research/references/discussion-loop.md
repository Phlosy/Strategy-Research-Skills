# Discussion Loop

Discussion 是持续存在的控制、解释和用户协作层；Research、Work、Freeze 是由 Discussion 创建和调度的原子动作，完成后必须返回 Discussion。

```text
用户输入或动作结果
→ Discussion 更新当前认知
→ 判断当前最重要的问题
→ 按能力矩阵选角（Owner/Challenger/Verifier + 按需签署者）
→ 生成角色输入包（prepare_role_input.py）
→ 用户确认必要门禁
→ 执行一个原子动作
→ 保存结果并形成检查点
→ 返回 Discussion
→ 继续、调整、冻结或提出结束
```

硬性约束：

- 不允许 Research 自动跳到 Work；不允许 Work 自动创建下一个 Work；不允许 Work 自动进入 Freeze。
- 所有方向变化必须经过 Discussion；用户的最新输入始终优先于推荐计划。
- 一次调用最多一个主要原子动作。

## 轮次

Round 0（问题分解）→ Round 1（角色独立专属产物，隔离输入包）→ Round 2（定向交叉审查，按 `role-capability-matrix.yaml` 的 cross_review）→ Round 3（被质询角色 `maintain / revise / withdraw` 并指出修改字段）→ Round 4（Alex 输出 Decision Map）。默认最多 3 轮（Round 1–3），只有出现会改变用户决策的冲突时才增加。完整规则见 `role-interaction-protocol.md`。

## 场景

`initial_discussion / research_review / work_review / freeze_readiness_review / freeze_result_review / user_proposal_review / closure_review`。

首次 Discussion：判断新独立想法还是现有改进；澄清最小可证伪假设；明确目标、范围、费用/滑点/执行假设、成功条件、必答问题、停止条件与研究预算；选择初始角色（默认 Alex + Sophia + Marcus，按主题加 Iris/Quinn/Maya/Ethan/Nora/Felix）；创建 Idea、Case 与 Completion Contract；生成第一批 Research 或 Work 建议。

## 选角

按 Action 类型、Market Pack、问题领域、当前风险与缺口动态选择，不默认全员参与。机器规则见 `role-capability-matrix.yaml`，脚本见 `assign_roles.py`；一次动作通常 3 个角色。

## 用户输入优先级

1. 用户最新明确指令；
2. 防数据窥探、结果后调参和证据造假的硬约束；
3. 已确认的 Research Task / Work Order / Freeze Contract；
4. Skill 上一次推荐的下一动作。

## 输出

每个动作完成后输出 Checkpoint（`templates/checkpoint.yaml` 结构）与动态编号选项；用户直接回复数字选择。角色产物属于具体 Idea，写入 `Docs/strategy-research/ideas/<idea-id>/roles/` 等目录，不写入 Skill 安装目录。

## sequential-fallback

无法真正隔离上下文时标记为 `single-context committee simulation`，披露共享上下文，角色数量不等于独立证据数量；仍须生成不同专属 Artifact；优先减少角色数量而不是模拟多个相似意见。
