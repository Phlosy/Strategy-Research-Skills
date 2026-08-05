# 角色交互协议

## 每次动作：Owner / Challenger / Verifier

每个 Research 或 Work 动作必须声明：

```yaml
role_assignment:
  owner: 产生主要产物
  challenger: 攻击主要假设、寻找遗漏与替代解释
  verifier: 检查过程、证据与产物是否满足协议
  signatories: 仅在需要签署时指定
```

通常 3 个角色即可；复杂动作再增加领域签署者。选角规则见 `role-capability-matrix.yaml` 与 `assign_roles.py`；简单数据问题只选 Iris、Marcus、Owen/Quinn 中必要角色，不默认全员参与。

## Discussion 轮次

**Round 0（问题分解）**：Alex 生成唯一决策问题、子问题、Owner/Challenger/Verifier、每个角色的输入范围与专属产物、结束条件。

**Round 1（独立产物）**：每个角色在隔离输入包中生成自己的专属 Artifact（`prepare_role_input.py` 输出包）；角色之间不可互读；按 `validate_role_artifacts.py` 校验专属 Schema。

**Round 2（定向交叉审查）**：由能力矩阵指定审查关系（如 Marcus 审 Sophia 机制链、Iris 审 Quinn 数据假设、Quinn 审 Maya 样本与功效、Ethan 审规则到订单翻译、Riley 审收益集中与尾部、Owen 审定义/代码/结果映射），不是所有角色互相评论。

**Round 3（回应）**：被质询角色必须回答 `maintain / revise / withdraw`，并指出修改了哪个 Artifact 字段。

**Round 4（Decision Map）**：Alex 只汇总已签署事项、条件通过事项、生效否决、未解决分歧、用户提案、可选下一动作；不得强行形成一致意见。

默认最多 3 轮（Round 1–3）；只有出现会改变用户决策的冲突时才增加轮次。

## 签署与否决

签署结果：`pass / conditional_pass / fail / not_applicable / insufficient_evidence`。每个角色只能在自己的领域签署。

否决必须记录：

```yaml
veto:
  active: true
  domain: data_integrity
  rule_id: DATA-LOOKAHEAD-001
  evidence_ids: [EV-XXX]
  reason: ...
  remediation: ...
```

规则：

- Alex 不得取消专业否决；其他角色不得代替领域角色解除否决。
- 修复后必须由原领域角色或同职能独立实例重新签署。
- 用户可以覆盖非安全性质的研究门禁，但必须记录覆盖理由；数据泄漏、证据造假、结果后调参和哈希不一致等研究完整性问题不得无记录覆盖。
- 用户覆盖后，报告必须保留原始否决与覆盖记录（`user_overrides`）。

## sequential-fallback

无法创建真正独立角色上下文时：

- 不得称为"独立专家意见"；
- 标记为 `single-context committee simulation`；
- 输出披露角色共享上下文；
- 不把角色数量当成独立证据数量；
- 不通过多角色一致提高置信度；
- 仍然生成不同的专属 Artifact；
- 优先减少角色数量，而不是在单一上下文中模拟多个相似意见。

## 权限披露

当前实现为"协议隔离 + 调用前权限检查 + 日志"（`tool_guard.py`）；若运行环境不能从底层真正隔离工具，输出中必须标注"协议隔离"而非"工具硬隔离"。
