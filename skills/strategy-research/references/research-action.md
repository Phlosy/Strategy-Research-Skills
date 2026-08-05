# Research Action

Research 只回答明确的外部事实、理论、数据或证据问题，不实现策略、不调参、不宣布策略有效。

## Research Task

每个 Research 必须接收结构化任务（模板 `templates/research-task.yaml`）：

```yaml
research_id: RESEARCH-XXX
idea_id: IDEA-XXX
question: 要回答的具体问题
purpose: 该问题会影响什么决策
scope: 主题、市场、时间范围和来源范围
required_outputs:
  - 支持证据
  - 反对证据
  - 适用条件
  - 来源状态
  - 已知局限
  - 对下一步研究动作的影响
prohibited:
  - 直接修改策略规则
  - 直接修改参数
  - 直接宣布策略有效
  - 未实际访问来源却编造引用
role_assignment:
  owner: <按领域主责角色>
  challenger: falsification_lead
  verifier: <按能力矩阵>
market_pack: <equities|futures|options|crypto|rates-bonds|fx>
```

## 执行

- 按能力矩阵选择 Owner/Challenger/Verifier（`assign_roles.py`），使用 `prepare_role_input.py` 生成裁剪输入包（facts/evidence-slice/allowed-tools/market-pack-context/schema/hashes）；角色按专属思考协议与 `role-source-manifest.json` 视图调研。
- 外部事实必须先进入 Evidence Ledger 再引用；实际打开来源并记录标题、发布机构、URL/本地路径、访问日期与正文定位；无法核验标 `unverified`，冲突标 `disputed`。
- 同时寻找支持与反对证据，不按立场挑选来源。
- 运行 `validate_gate.py research <task>` 确认用户已确认任务；完成后运行 `validate_role_opinions.py`（如产出角色意见）。
- 专属产物按 `validate_role_artifacts.py` 校验；角色产物写入 `ideas/<id>/roles/`。

## 完成

更新 Evidence Ledger 与 Case 中对应问题的状态；生成 Research Report 到 `ideas/<id>/research/`；返回 Discussion；不得自动进入 Work。
