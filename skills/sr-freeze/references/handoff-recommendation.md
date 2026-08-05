# 下一步建议协议

每个 SR Skill 每次运行结束、交付阶段产物并给出终态后，必须输出本 Skill 预设的编号选项，并基于本次实际结果在对应选项后标注（推荐）。用户直接回复数字即可选择。选项内容按 Skill 固定预设；推荐项根据当前结果变化，不固定为第 1 项。

## 固定选项（按 Skill）

### sr-create

一：交接 `$sr-research`：执行预注册与首次研究（输入：Strategy Case 路径、父 SHA-256、Evidence Ledger 路径、调研工作划分）

二：再讨论一轮：召集 `@Team` 或指定角色继续质询与补盲点

三：补证或补充调研：核验 `disputed` / `unverified` 关键事实，更新 Evidence Ledger

四：停止并归档：保留停止理由；若选择继续探索则标记 `exploratory: true`

五：调整主方案或备选：基于分歧重新成稿后再确认

### sr-research

一：交接 `$sr-experiment`：对结果后改动发起隔离实验

二：继续调研：补充数据、样本或推进状态/退出/组合研究

三：重新 Review 本次结果文档：核对 Preregistration 与 Candidate Report 的口径、收益层级和结论；发现问题后回到对应阶段修正

四：交接 `$sr-freeze`：锁定 Candidate 做独立压力测试

五：停止并归档：记录 `no_edge` / `insufficient_evidence` 或用户接受的停止理由；转向新假设按 `failure-pivot-protocol.md`（外部来源驱动）

### sr-experiment

一：交接 `$sr-freeze`：对本次改动做锁定验证（仅当五问与用户需求综合评估过关；未过关则本项标注“当前不可执行”）

二：发起下一个 Experiment：新 Experiment ID，并给出基于本次结果的优化路径（参数预算、观察窗、归因、样本或规则拆分）

三：停止该改动并保留 Champion：记录 reject 结论；后续转向按 `failure-pivot-protocol.md`

四：补证或补充数据后重新预注册：复现失败、样本或数据不足时使用

五：回到 `$sr-research` 复核基线或收益层级：实验暴露 Champion 基线、信号定义或收益分层问题时使用

### sr-freeze

一：交付冻结版本并结束流程：`frozen` 为不可变研究版本

二：交接 `$sr-experiment`：生成新 Candidate 与新 Freeze ID 后重新冻结

三：补独立性、工件或工具后重新冻结：`insufficient_evidence` 路径

四：停止并归档：记录无法继续的原因

## 输出格式

```text
## 下一步建议（请回复数字选择）

一~五：<本 Skill 固定选项内容，按实际选项数列出>

当前推荐：<对应选项>（推荐）—— <基于本次实际结果的理由，引用终态、verdict、证据缺口或用户决策>
```

- 列出本 Skill 的全部固定选项，不按结果删减；某选项当前不可执行时，在该选项后注明“（当前不可执行：<原因>）”。
- 推荐项根据本次实际结果标注，不固定为第 1 项；推荐理由必须引用本次产出。
- 用户回复数字后按对应选项执行；回复不在范围内时重新列出并等待。
- 阻塞状态（如 prereg 未确认、哈希不一致）下，推荐行输出“无推荐，先处理阻塞：<原因>”，不标注任何选项。

## 推荐规则（当前结果 → 推荐选项）

| Skill | 本次结果 | 推荐选项 |
|---|---|---|
| sr-create | `draft` 已确认 | 一（推荐），交接 `$sr-research` |
| sr-create | 关键事实 `disputed` / `unverified` 未解决 | 三（推荐），先补证再交接 |
| sr-create | 用户想继续质询或补盲点 | 二（推荐） |
| sr-create | `stopped` | 四（推荐）；用户覆盖停止则标记 `exploratory` 后回到选项二或一 |
| sr-create | 主方案分歧大、需重选 | 五（推荐） |
| sr-create | 用户未确认 | 不标注推荐，等待用户决策后按选择执行 |
| sr-research | `candidate` 形成且用户要做结果后改动 | 一（推荐），交接 `$sr-experiment` |
| sr-research | `candidate` 形成且用户要锁定验证 | 四（推荐），交接 `$sr-freeze` |
| sr-research | 需要更多数据或推进后续层级 | 二（推荐） |
| sr-research | 结果文档口径或结论需要复核 | 三（推荐） |
| sr-research | `no_edge` / `insufficient_evidence` | 五（推荐） |
| sr-research | prereg 未确认 | 无推荐，先等待确认 |
| sr-experiment | `promote` 且五问、稳定性与用户需求综合评估过关 | 一（推荐），交接 `$sr-freeze` |
| sr-experiment | `promote` 但用户要继续优化 | 二（推荐），附优化路径 |
| sr-experiment | 五问或稳定性未过关，但改动方向可改进 | 二（推荐），先给出具体优化路径再发起新 Experiment |
| sr-experiment | 改动方向本身不可取或用户不接受 | 三（推荐） |
| sr-experiment | `reject` | 三（推荐） |
| sr-experiment | `insufficient_evidence` / 复现失败 | 四（推荐） |
| sr-experiment | 暴露基线、信号定义或收益层级问题 | 五（推荐） |
| sr-experiment | prereg 未确认 | 无推荐，先等待确认；不得推荐任何运行类选项 |
| sr-freeze | `frozen` | 一（推荐） |
| sr-freeze | `rejected` | 二（推荐），交接 `$sr-experiment` |
| sr-freeze | `insufficient_evidence` | 三（推荐） |
| sr-freeze | 无法继续 | 四（推荐） |

## 硬性规则

- 交接类选项必须点名 `$sr-xxx` 并给出输入条件（Strategy Case 路径、父 SHA-256、Evidence Ledger 路径）。
- 存在未解决分歧或证据缺口时，推荐不得跳过补证类选项直接交接，除非用户明确选择继续。
- `$sr-experiment` 推荐交接 `$sr-freeze` 必须基于五问回答、稳定性与用户需求的综合评估，不能仅凭 verdict；未过关时推荐优化路径而不是冻结。
- 未确认 Experiment Preregistration 时，`$sr-experiment` 不得推荐任何运行类选项，只能等待确认。
- `no_edge` / `reject` / `insufficient_evidence` 后不允许原地重试同一机制族；转向方向必须按 `failure-pivot-protocol.md` 给出外部来源动机，并通过 `validate_pivot_proposal.py` 后再进入新预注册。
- 推荐必须与本次实际产出一致：终态、门禁和引用文件与 Strategy Case 记录不符时，先纠正记录再给推荐。
