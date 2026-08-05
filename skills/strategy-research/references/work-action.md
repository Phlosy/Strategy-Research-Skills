# Work Action

Work 是所有需要实现、运行、复现或计算验证的原子研究动作。Work 不是自由开发模式。

## Work Order

每个 Work 必须接收结构化订单（模板 `templates/work-order.yaml`），必须通过 `validate_work_order.py` 与 `validate_gate.py work`（用户确认）后才能执行。

```yaml
work_id: WORK-XXX
idea_id: IDEA-XXX
question: 本次工作需要回答的唯一主要问题
work_type: prototype | baseline_replication | rule_change | ablation | regime_analysis
          | parameter_sensitivity | data_extension | cross_asset_validation
          | cost_test | negative_control | implementation_repair | replication
baseline: 当前基线或 Candidate ID
single_change: 本次唯一允许发生的概念变化
data_contract:
  data / range / version / hash
evaluation: 评价指标和必须输出的分析
success_condition: 预注册判断标准
parameter_budget: 允许搜索或扰动的范围
prohibited:
  - 看到结果后修改参数
  - 同时引入多个独立规则
  - 无记录地改变数据范围
  - 无记录地改变费用模型
  - 将信号收益写成策略组合收益
role_assignment:
  owner: <按 work_type 主责角色>
  challenger: falsification_lead
  verifier: <按能力矩阵>
market_pack: <equities|futures|options|crypto|rates-bonds|fx>
required_signoffs: []
required_artifacts:
  - <owner 专属产物>
  - <challenger 专属产物>
  - <verifier 专属产物>
```

## 执行纪律

- 一个 Work 只回答一个问题、只允许一个主要概念变化；`single_change` 包含多个连接词时校验失败。
- 先加载 Market Pack（`load_market_pack.py`）获取数据/执行/风险规则；角色通过 `prepare_role_input.py` 输入包获得切片视图与权限。
- 结果状态统一为：`supported / rejected / partially_supported / inconclusive / invalid / blocked`。
- 需要领域签署时，签署/否决按 `validate_role_signoffs.py` 校验。
- 结果状态统一为：`supported / rejected / partially_supported / inconclusive / invalid / blocked`。
- Work 只输出事实和实验结论，不自行决定项目下一步，不修改核心假设，不自行进入 Freeze。

## 完成

保存代码与运行工件、实际配置与哈希；更新 Strategy Case、Evidence Ledger；生成 Work Report 到 `ideas/<id>/work/`；返回 Discussion；不得自行创建下一个 Work。
