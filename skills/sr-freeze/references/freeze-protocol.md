# 冻结协议

## 入口检查

只有满足以下条件才创建 Freeze Contract：

1. Candidate 报告、代码、配置和数据清单可复现，SHA-256 与父链一致。
2. Candidate 是明确版本，不包含“稍后再调”的开放参数。
3. 独立数据、锁定折或留出资产没有参与假设形成、参数选择和 Experiment 晋升。
4. 成本、成交、资金、并发和风险模型完整，能生成组合资金曲线。
5. 成功/失败阈值、关键测试、允许失败数和随机种子在运行前写定。

探索标签为 true 的候选可以做压力研究，但默认不得包装成确认性 Frozen Release；必须明确说明用途和证据限制。

## 一次性消费

Freeze ID 与 Candidate SHA-256、独立数据 SHA-256 和 Freeze Contract SHA-256 绑定。开始读取锁定结果后，将 `locked_data_consumed_at` 写入记录。之后：

- 不改变参数、规则、费用模型、阈值或测试选择；
- 不删除不利年份、币种或压力场景；
- 不以修复代码为名改变策略语义；
- 基础设施失败可在保留原日志并证明结果未暴露时重试，否则创建新 Freeze ID 和新独立集。

失败后的新想法写 Experiment Request。它必须产生新 Experiment ID、新 Candidate 版本和新 Freeze ID；原 Freeze 保持不可变。

## 产物

保存 Freeze Contract、环境版本、命令、日志、原始逐笔交易、资金曲线、压力场景结果、蒙特卡洛种子与分位数、四份签署、最终 verdict 和全部哈希。冻结不包含部署密钥、交易所写操作或实盘启用。
