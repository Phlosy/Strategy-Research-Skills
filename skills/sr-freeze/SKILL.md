---
name: sr-freeze
description: 对锁定的策略 Candidate、独立数据和预先定义门槛执行一次性测试、成本与执行压力、参数扰动、最佳交易删除、分年度币种和蒙特卡洛检验，并保留独立角色签署。用于判断候选能否冻结为不可变版本；不用于调参、修复失败结果、继续实验、部署或实盘交易。
---

# SR Freeze

冻结是独立审查，不是最后一轮优化。进入本阶段后，Candidate、数据、阈值和测试矩阵全部锁定；任何失败后的修改都返回新的 SR Experiment 周期。

## 契约

- `input_state: candidate`
- `output_state: frozen`
- 输入：锁定 Candidate 及 SHA-256、独立数据及 SHA-256、Freeze ID、预先门槛和完整复现环境。
- 输出：Freeze Contract、原始压力测试工件、四方签署和 Frozen Release。
- 交付位置：统一写入 `<项目根>/Docs/sr-freeze/`，命名 `<strategy_id>-<artifact_type>.<ext>`；规范见 `references/output-paths.md`，不得写入 Skill 安装目录。
- 终态：全部关键门禁通过为 `frozen`；硬门槛失败为 `rejected`；工件、工具或独立性不足为 `insufficient_evidence`。后两者都必须用新的 Experiment/Candidate/Freeze ID 改进，不能重写本次冻结。
- verdict 只能是 `frozen | rejected | insufficient_evidence`。
- 不部署、不下单、不修改 Champion 或 Candidate。

开始时读取：

1. `references/freeze-protocol.md`
2. `references/stress-and-signoff.md`
3. `references/evidence-source-protocol.md`
4. `references/language-policy.md`
5. `references/lifecycle-gates.md`
6. `references/role-roster.md`
7. `references/strategy-case-contract.md`
8. `references/output-paths.md`
9. `references/handoff-recommendation.md`

## 工作流

1. 验证 Candidate 的父链、代码/配置/数据哈希、可复现命令、探索标签和 Evidence ID。运行 `scripts/validate_handoff.py`（Candidate Report → Freeze Contract），缺失引用或哈希未记录时阻断冻结。缺失或不一致时停止。
2. 使用 `assets/freeze-contract-template.md` 在运行前锁定 Freeze ID、独立数据、阈值、成本假设、压力矩阵、随机种子、允许失败数和 `no_retuning: true`。
3. 确认独立数据从未参与参数选择；如已查看或来源无法证明，输出 `insufficient_evidence`，不要换个名字继续用。
4. 一次性运行基准锁定测试和全部关键压力测试，保存命令、日志、逐笔交易、资金曲线、随机种子及每项 pass/fail。
5. 分别展示 Quinn、Ethan、Riley、Marcus 的原始签署和条件；Alex 根据预注册门禁给最终状态，不得隐藏反对意见。
6. 用 `assets/frozen-release-template.md` 生成报告。关键测试缺失不得 `frozen`。
7. 测试失败后若提出改动，只创建 Experiment Request；相同 Freeze ID 不再运行，不再消费同一锁定集。

## 必需压力测试

- 手续费提高 50%；
- 滑点提高 2 倍；
- 成交延迟 1 根 K 线；
- 关键参数上下浮动 10%–20%；
- 删除表现最好的 5 笔交易；
- 改变回测起始日期；
- 分年度、币种、方向与状态测试；
- 蒙特卡洛重排交易顺序，并报告回撤/破产概率分布。

若删除最佳五笔后策略从盈利变为严重亏损，必须明确标为利润集中和异常行情依赖，不能只展示原始总收益。

## 独立签署

- Quinn：锁定数据、统计门槛、复现和参数扰动。
- Ethan：手续费、滑点、延迟、成交和可执行性。
- Riley：尾部、回撤、连亏、集中度和蒙特卡洛生存风险。
- Marcus：数据污染、替代解释和冻结反方意见。

用户 `@Name` 时先展示该角色签署原文，Alex 的最终状态另列。

## 运行结束建议

每次运行结束并交付产物后，按 `references/handoff-recommendation.md` 输出本 Skill 预设的编号选项（一/二/三/四），并根据本次实际 verdict 在对应选项后标注（推荐），不固定为第 1 项；用户直接回复数字选择。

## 停止条件

- 缺少锁定 Candidate 哈希、独立数据哈希、门槛或关键压力测试：不得开始或不得 `frozen`。
- 相同 Freeze ID 已消费锁定数据：不得回调参数后重跑。
- 工具失败或样本不足以完成关键测试：`insufficient_evidence`。
- 任一预注册硬门槛失败：`rejected`；修改建议交回 `sr-experiment` 并生成新 Candidate 与新 Freeze ID。
