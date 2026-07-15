---
schema_version: sr-strategy-case/v1
strategy_id: SR-YYYYMMDD-001
artifact_id: FREEZE-CONTRACT-YYYYMMDD-001
artifact_type: freeze_contract
freeze_id: FREEZE-YYYYMMDD-001
created_at: YYYY-MM-DDTHH:MM:SSZ
case_status: candidate
candidate_artifact: path/to/candidate-report.md
candidate_sha256: REPLACE_ME
parent_artifact: path/to/candidate-report.md
parent_sha256: REPLACE_ME
independent_dataset_manifest: path/to/manifest.json
independent_dataset_sha256: REPLACE_ME
contract_sha256: REPLACE_AFTER_LOCK
locked_data_consumed_at: null
no_retuning: true
thresholds:
  net_return: REPLACE_ME
  max_drawdown: REPLACE_ME
  tail_loss: REPLACE_ME
  allowed_critical_failures: 0
random_seed: REPLACE_ME
---

# Freeze Contract

## Candidate 与环境锁定

## 独立数据声明

## 基准成功/失败门槛

## 关键压力测试矩阵

- 手续费 +50%
- 滑点 2x
- 延迟 1 根 K 线
- 参数 ±10%–20%
- 删除最佳 5 笔
- 起始日期偏移
- 年份、币种、方向和状态切片
- 蒙特卡洛重排或分块重采样

## 随机种子与迭代数

## 一次性消费和禁止回调参声明

## 用户确认
