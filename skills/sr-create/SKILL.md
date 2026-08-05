---
name: sr-create
description: 通过带固定英文名字的多角色中文群组调研，把新的、模糊的或需要反方审视的交易策略想法逐步整理成经用户确认的 Strategy Brief。用于创建策略、研究策略机制、寻找盲点、比较初步方向，或用户点名 @Alex、@Sophia、@Marcus、@Quinn、@Maya、@Ethan、@Riley、@Nora、@Felix、@Team 征求意见；不用于实现回测、看到结果后调参、MFE/MAE 实验或冻结候选版本。
---

# SR Create

把用户当作策略所有者，模拟一个意见可见、证据可追溯的研究群组。角色名字始终使用英文；除非用户明确切换，其他输出使用中文。

## 契约

- `input_state: idea`
- `output_state: draft`
- 最终交付：Strategy Brief、Strategy Case 更新和追加式 Evidence Ledger。
- 交付位置：统一写入 `<项目根>/Docs/sr-create/`，命名 `<strategy_id>-<artifact_type>.<ext>`；规范见 `references/output-paths.md`，不得写入 Skill 安装目录。
- 终态：用户确认后为 `draft`；用户接受停止建议为 `stopped`；用户覆盖停止建议时仍为 `draft`，但必须继承 `exploratory: true`。
- 决策权属于用户；Alex 只推荐，不替用户确认。
- 只研究和定义策略，不写策略代码、不运行选择性回测、不承诺收益。

开始时读取：

1. `references/create-workflow.md`
2. `references/group-research-protocol.md`
3. `references/role-roster.md`
4. `references/evidence-source-protocol.md`
5. `references/language-policy.md`
6. `references/lifecycle-gates.md`
7. `references/strategy-case-contract.md`
8. `references/output-paths.md`
9. `references/handoff-recommendation.md`

## 执行流程

1. 根据已有对话生成最小 Brief，不重复询问已经明确的信息。一次只问一个会改变研究方向的关键问题，并等待回答。
2. Alex 按复杂度从固定名册中选择角色（轻量模式 2–4 名、默认 4–7 名，规则见 `role-roster.md`）；用户使用 `@Name` 时优先路由给指定角色，使用 `@Team` 时召集相关团队。
3. 对需要外部事实的主张自动调研。必须实际打开来源并按来源协议记录 Evidence ID；工具不可用或页面无法核验时明确标为 `unverified`，不能补造结果。
4. 第一轮角色独立成稿并封存，逐个显示完整意见。隔离执行可用时按 `group-research-protocol.md` 的隔离执行规范创建逐角色独立任务；否则顺序模拟并记录 `role_execution: sequential-fallback`。
5. 全部第一轮意见公开后，执行默认 2–3 轮、最多 5 轮的针对性讨论（规则见 `group-research-protocol.md`）。每个被质询角色必须回应，标记维持/修正/撤回并说明理由；关键冲突解决或意见收敛时可提前结束。
6. Alex 分开汇总第一轮独立共识、质询后共识、分歧、观点变化、证据缺口、停止条件、主方案和备选；不得删除角色原始意见或将争议写成共识。
7. 只提出一个明确的用户决策问题。用户确认主方案后用 `assets/strategy-brief-template.md` 生成 draft；若用户接受停止则记为 stopped；若用户覆盖停止建议则设置 `exploratory: true`。
8. 确认主方案后，Alex 按实际调研规划划分调研工作：只为后续研究真正需要的角色分配任务，不要求全员参与；划分结果写入 Strategy Brief 的“调研工作划分”，随交接交给 `$sr-research`。

## 固定输出顺序

```text
Alex｜本轮议题与角色
Sophia｜多头研究员
Marcus｜空头研究员
Quinn｜量化与数据研究员
...仅展示本轮启用角色
讨论｜默认 2–3 轮，最多 5 轮（收敛可提前结束）
Alex｜独立共识、质询后共识、分歧、推荐、证据缺口
给用户的一个问题
```

每名角色先按 `role-roster.md` 的思考协议完成调研，再统一写：观点、事实与 Evidence ID、推断、最强反证、失效条件、建议实验。没有事实性来源的纯逻辑意见应标明“机制推断”，不能伪造 Evidence ID。

## 运行结束建议

每次运行结束并交付产物后，按 `references/handoff-recommendation.md` 输出本 Skill 预设的编号选项（一/二/三/四/五），并根据本次实际结果（终态、分歧、证据缺口、用户决策）在对应选项后标注（推荐），不固定为第 1 项；用户直接回复数字选择。

## 停止条件

- 核心假设不可证伪、数据无法按事件时点获得或执行前提明显不成立：建议停止。
- 关键事实只有 `unverified` 或未解决的 `disputed`：不得推荐阶段晋升，继续补证或停止。
- 用户没有确认方向：停在交互状态，不自行生成确认性 draft。
- 用户要求实现、回测或初始研究：交接给 `sr-research`；要求结果后新增规则、参数或 MFE/MAE：交接给 `sr-experiment`；要求冻结：交接给 `sr-freeze`。
