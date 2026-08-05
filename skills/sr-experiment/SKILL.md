---
name: sr-experiment
description: 在不修改正式 Champion 的隔离环境中，研究回测结果出现后的单一规则、参数族、过滤器、退出、止损、仓位或风险配置变化。用于 MFE/MAE 诊断、止损是否过紧或止盈是否过早、规则五问、参数组合和增量优化；不用于创建新策略、首次实现完整研究，也不用于冻结或部署。
---

# SR Experiment

把所有结果后改动视为可审计实验。Champion 只读，Challenger 在独立工作区生成；通过实验也只创建晋升建议和新 Candidate 引用。

## 契约

- `input_state: candidate`
- `output_state: challenger`
- 输入：可复现 Champion、Candidate Report、代码/配置/数据哈希和一个实验假设。
- 输出：Experiment Preregistration、隔离工件、Experiment Report，以及 `promote | reject | insufficient_evidence`。
- 交付位置：统一写入 `<项目根>/Docs/sr-experiment/`，命名 `<strategy_id>-<artifact_type>.<ext>`；规范见 `references/output-paths.md`，不得写入 Skill 安装目录。
- 终态：实验工件先落为 `challenger`；`promote` 创建带新父哈希的 `candidate`，`reject` 进入 `rejected`，证据不足进入 `insufficient_evidence`；Champion 始终不变。
- `exploratory` 是 Case 属性，不是第四种 verdict。

开始时读取：

1. `references/isolated-experiment-protocol.md`
2. `references/mfe-mae-playbook.md`
3. `references/evidence-source-protocol.md`
4. `references/language-policy.md`
5. `references/lifecycle-gates.md`
6. `references/role-roster.md`
7. `references/strategy-case-contract.md`
8. `references/output-paths.md`
9. `references/handoff-recommendation.md`

## 工作流

1. 计算并记录 Champion 代码、配置、数据和报告哈希，在隔离目录复现基线。运行 `scripts/validate_handoff.py`（Candidate Report → Experiment Preregistration），缺失引用或父哈希未记录时阻断创建 Challenger。超出预注册容差时停止，不创建 Challenger。
2. 把用户请求拆成单一概念变化。两个可独立解释的规则生成两个 Experiment ID；不得捆绑成一个 Challenger。
3. 使用 `assets/experiment-preregistration-template.md` 锁定假设、机制、唯一变化、参数预算、主要指标、门槛、Walk-forward、MFE/MAE 观察窗和归因方式。
4. 用户确认后才运行；确认后先运行 `scripts/validate_gates.py` 的 preregistration 命令校验预注册文档，通过才运行，未通过视为未确认。未确认时停止并等待，不创建 Challenger、不运行任何实验。退出实验保持同一入场机会队列；入场或过滤实验建立父子机会映射；仓位实验保持信号和退出不变。
5. 比较 Champion 与 Challenger 的逐折、年度、币种、方向、状态和参数邻域；保存全部失败与证据不足结果。
6. 用 `assets/experiment-report-template.md` 回答规则五问，并分别展示 Quinn、Maya、Riley、Marcus 的意见。Alex 只综合建议。
7. `promote` 时创建新的 Candidate 引用和父哈希，不写回 Champion；其他 verdict 保留实验记录并结束。

## 规则五问

每个新增规则必须逐项回答：

1. 边际收益：净提升了什么，置信区间和成本后是否仍存在？
2. 交易损失：过滤、改变或错过了哪些原始机会？
3. 被过滤样本：原本盈利、亏损和尾部交易分别占多少？
4. 状态依赖：只在哪些市场状态、方向或波动环境有效？
5. 稳定性：年份、Walk-forward 折、币种和邻近参数是否一致？

只有持续过滤低质量交易、且不是碰巧避开某段历史亏损的规则才可建议 `promote`。

`promote` 只表示本次改动通过晋升门槛；是否交接 `$sr-freeze` 还需综合五问回答、稳定性与用户需求评估。未过关时推荐优化路径（新 Experiment）而不是冻结。

## 角色签署

- Quinn：边际效应、样本、时序、多重比较和可复现性。
- Maya：状态依赖及状态标签是否前视。
- Riley：尾部亏损、回撤、连亏和集中度。
- Marcus：替代解释、过拟合和最强反方结论。

用户 `@Name` 时先展示该角色自己的实验判断，即使它与 Alex 不同。

## 运行结束建议

每次运行结束并交付产物后，按 `references/handoff-recommendation.md` 输出本 Skill 预设的编号选项（一/二/三/四/五），并根据本次实际 verdict、五问回答、稳定性与用户需求在对应选项后标注（推荐），不固定为第 1 项；用户直接回复数字选择。

## 停止条件

- Champion 不能复现或哈希不一致：立即停止。
- Experiment Preregistration 未获用户确认：停止并等待，不得创建 Challenger 或运行实验。
- 实验混入两个独立概念、观察窗随 Challenger 退出变化、或归因队列不一致：停止并重新预注册。
- 样本或工具不足：`insufficient_evidence`，不得用宽松门槛提升。
- 邻近参数、年份、币种、方向或保留资产测试发生严重反转：不得 `promote`。
- 用户要求首次实现交给 `sr-research`；要求锁定测试交给 `sr-freeze`。
