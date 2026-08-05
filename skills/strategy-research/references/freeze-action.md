# Freeze Action

Freeze 是对已锁定 Candidate 的一次不可调参独立验证，不是最后一轮优化。

## Freeze Contract

每个 Freeze 必须接收结构化契约（模板 `templates/freeze-contract.yaml`），必须通过 `validate_freeze_contract.py` 与 `validate_gate.py freeze`（用户确认）后才能运行。

```yaml
freeze_id: FREEZE-XXX
idea_id: IDEA-XXX
candidate_id: CANDIDATE-XXX
candidate_hash: ...
no_retuning: true
independent_data:
  data: ...
  hash: ...
thresholds: ...
random_seed: ...
stress_matrix:
  - 费用增加 50%
  - 滑点放大 2 倍
  - 延迟一根 K 线
  - 参数扰动
  - 删除最佳五笔交易
  - 改变开始日期
  - 分年度验证
  - 分标的验证
  - 蒙特卡洛
required_signatories:
  - data_steward
  - statistical_methodologist
  - execution_analyst
  - risk_analyst
  - reproducibility_auditor
  - falsification_lead
```

## 结果状态

`frozen / rejected / insufficient_evidence / invalid_freeze / cancelled`。

- `frozen`：可以提出正式结束（`closure_proposed: frozen`）。
- `invalid_freeze`：修复执行问题后可用原 Contract 重跑；不是策略失败。
- `rejected`：当前 Candidate 永久记录为 Freeze 失败。
- `insufficient_evidence`：返回 Discussion。
- Freeze 过程中不得修改 Candidate；失败后如需调整，必须通过新的 Work 产生新 Candidate；新 Candidate 必须使用新 Freeze ID。

## 签署

独立签署：Iris（数据锁定与哈希）、Quinn（统计门槛与参数扰动）、Ethan（费用/滑点/延迟/成交）、Riley（尾部、回撤、蒙特卡洛生存风险）、Owen（复现与不可变性）、Marcus（数据污染、替代解释、冻结反方意见）。Sophia 不得参与 Freeze 优化或决定通过，只可提供原机制声明供审查。签署与否决按 `validate_role_signoffs.py` 校验；Alex 不得取消专业否决。
