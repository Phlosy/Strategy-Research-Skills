---
schema_version: sr-strategy-case/v1
strategy_id: SR-YYYYMMDD-001
artifact_id: CANDIDATE-YYYYMMDD-001
artifact_type: candidate_report
created_at: YYYY-MM-DDTHH:MM:SSZ
case_status: draft | candidate | stopped
research_gate: edge_supported | no_edge | insufficient_evidence
candidate_sha256: REPLACE_ME
parent_artifact: path/to/research-preregistration.md
parent_sha256: REPLACE_ME
evidence_ledger_sha256: REPLACE_ME
exploratory: false
locked_test_evaluated_once: false  # 锁定折只评价一次；实测后置为 true
fold_results: train,validation,locked  # 报告逐折结果的折集
---

# Candidate Report

## 策略定义、参数与已知缺陷

## 复现信息

代码、配置、数据范围、随机种子、费用、滑点和命令。

## signal_forward_return

同时报告原始百分比与 `volatility_normalized_forward_return` 的明确公式；归一化诊断不得称为策略收益。

数据完整区间、信号数、独立事件数、收益中位数、尾部亏损和成本：

## 市场状态条件期望

## trade_return

退出定义、MFE/MAE、逐笔净收益、尾部亏损和持仓时间。

## portfolio_return

初始资金、仓位、并发、拒绝信号、杠杆、现金、成本、资金曲线和最大回撤。

**完整策略收益：可用 | 不可用**

不可用时缺少：

## Walk-forward 分折与稳定性

## 最好的三个组合

分别列出选择折、验证折、锁定折和拼接组合资金收益；不存在组合资金模拟时不得填写策略收益率。

## 尾部亏损与集中度

## 门禁结论与限制

## Experiment Request

仅登记看到结果后产生的新规则、参数、退出或风险想法；不得在本 Candidate 内追加搜索。
