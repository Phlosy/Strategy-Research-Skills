---
name: strategy-research
description: 统一策略研究 Skill：在一个持续 Discussion 控制层下，用 Research（回答外部事实）、Work（实现与实验验证）、Freeze（不可调参独立验证）三个原子动作，管理用户项目内多个独立策略想法（Idea）的完整生命周期，支持创建、切换、暂停、恢复、关闭与历史索引。用于新建策略想法、继续历史想法、调研外部证据、实现回测、结果后改动、冻结验证或查看所有想法；用户始终拥有方向选择与最终结束权。
---

# Strategy Research

一个统一入口，控制用户项目中的多个独立策略想法。Discussion 是持续存在的控制层；Research、Work、Freeze 是由 Discussion 创建和调度的原子动作；每个动作完成后返回 Discussion，输出检查点与动态编号选项，用户可随时参与、修改、暂停、切换或终止。

开始时读取：

1. `references/discussion-loop.md`
2. `references/idea-registry.md`
3. `references/research-action.md`
4. `references/work-action.md`
5. `references/freeze-action.md`
6. `references/lifecycle-and-closure.md`
7. `references/role-roster.md`
8. `references/evidence-protocol.md`
9. `references/output-paths.md`
10. `references/role-interaction-protocol.md`
11. `references/role-capability-matrix.yaml`
12. `references/market-pack-protocol.md`
13. `references/lifecycle-state-machine.yaml`

## 可执行闭环（机器强制）

模型负责理解与协作，脚本负责状态、门禁、哈希、权限、签署与结束条件：

- 生命周期：`scripts/transition_idea.py` 按 `references/lifecycle-state-machine.yaml` 迁移状态；Closed/Superseded 不可回退；所有写入经 `sr_state.assert_writable` 写保护。
- 原子动作：`scripts/action_manager.py`（plan/confirm/start/complete/invalidate/cancel/supersede/return-to-discussion），同一 Idea 同时只允许一个未结束主要 Action；完成必须返回 Discussion 后才可规划下一个。
- 结束条件：`scripts/evaluate_completion.py` 自动检查计数上限/无进展/Freeze 通过/签署/否决/必答问题；`propose_closure.py`（Skill 提出）、`confirm_closure.py`（用户确认）、`reject_closure.py`（用户拒绝后回 active）。
- 强制闸门：`promote_candidate.py`（Case/Work Order/Action/Artifacts/Sign-off/Veto/哈希全过才晋升）、`begin_freeze.py`（Candidate/哈希/确认/签署/无未结束 Action/无 Veto）、`finalize_freeze.py`（Contract 未变、no_retuning、压力项、签署、无 Fail/Veto、Repro 通过、哈希一致才 frozen）。
- 提案：`manage_proposal.py`（add/list/accept/reject/defer/implement/supersede，implemented 必须关联 Action ID）。
- Checkpoint：`render_checkpoint.py` 生成 YAML + Markdown，编号选项映射稳定 ID。
- 内置工具权限：`sr_tools.py` 统一守卫，`evidence.py` 与 `load_market_pack.py --role` 自动执行权限检查并写审计日志；数据工具经 data 子目录中的接口脚本调用 Fixture/Local Provider。
- Market Pack：`validate_market_pack.py` 校验必需规则、rule_id 唯一性与 Work Order/Sign-off 一致性。

以上为脚本级机器强制；运行环境无法保证模型绕过文件直接编辑，但所有正式状态操作与校验会拒绝非法哈希/状态并记录审计。

## 每次运行的决策顺序

1. 定位当前项目根目录（当前工作目录或其上层含 `.git` 的目录）。
2. 检查 `Docs/strategy-research/` 是否存在；不存在则运行 `scripts/init_registry.py`（--project <项目根>）初始化，不写入 Skill 安装目录。
3. 解析用户输入属于：新独立 Idea、当前 Idea 的 Proposal、List、切换、状态查询、Research、Work、Freeze、暂停/恢复/结束，或对上一动作结果的讨论。
4. 读取 Registry 与目标 Idea 的 `case.yaml`，校验 Case 哈希、Evidence Ledger 与当前门禁。
5. 优先处理用户最新输入；用户指令高于 Skill 原有推荐计划。
6. 一次最多执行一个主要原子动作；禁止一次调用自动连续执行“讨论 → 调研 → 实现 → 多轮调参 → Freeze”。
7. 动作完成后更新 Case、Evidence Ledger、Activity Log 与产物目录。
8. 运行 `scripts/sync_registry.py`（--project <项目根> --render）同步 Registry 与 `registry.md`。
9. 运行终止条件检查（见 `references/lifecycle-and-closure.md`）。
10. 输出 Checkpoint 与动态编号选项。

## 意图处理

- **List**：读取 Registry，按 `registry.md` 输出表格与编号选项（编号只用于本次展示，永久标识是 Idea ID）。
- **新独立想法**：创建新 Idea（`scripts/new_idea.py`），不覆盖当前 Idea，不自动合并；新 Idea 成为 Active Idea。
- **当前 Idea 的改进**：写入 `proposals.yaml`，返回 Discussion，未确认前不修改已有 Work。
- **切换/继续/打开**：用 `scripts/switch_idea.py` 切换 `active_idea_id`；已关闭 Idea 默认只读。
- **暂停/恢复**：更新 `case.yaml` 的 `lifecycle.status` 为 `paused` / `active` 并记录 Activity Log。
- **Research/Work/Freeze**：按对应 Action 模板创建结构化任务，展示给用户确认，门禁校验通过后执行。
- **关闭**：只能提出 `closure_proposed`，用户确认后才置为 `closed`。

## 原子动作

- **Research**：只回答外部事实/理论/数据/证据问题（`templates/research-task.yaml`），带 `role_assignment` 与 `market_pack`；完成后更新 Evidence Ledger 与 Case，返回 Discussion，不得自动进入 Work。
- **Work**：实现、运行、复现或计算验证（`templates/work-order.yaml`），`single_change` 只允许一个主要概念变化，带 `role_assignment / market_pack / required_signoffs / required_artifacts`；完成后保存代码/配置/哈希并生成 Work Report，返回 Discussion，不得自行创建下一个 Work。
- **Freeze**：对锁定 Candidate 的不可调参验证（`templates/freeze-contract.yaml`），`no_retuning: true`，独立数据与压力矩阵缺一不可，声明独立签署者；结果 `frozen / rejected / insufficient_evidence / invalid_freeze / cancelled`。

每个动作执行前必须通过对应门禁：`validate_gate.py research|work|freeze <文档>`（用户确认），以及 `validate_work_order.py` / `validate_freeze_contract.py` / `validate_case.py` / `validate_registry.py` / `validate_handoff.py` / `validate_pivot_proposal.py` 中适用的校验。

## 用户随时参与

用户在任意时刻可以提出新想法、改进、修改目标/范围/约束、质疑结论、要求解释、否决推荐、暂停、切换、结束或恢复历史想法。优先级：用户最新明确指令 > 防数据窥探/结果后调参/证据造假硬约束 > 已确认任务 > 上次推荐。

- Work 尚未执行：原 Order 标记 `superseded_before_execution`，返回 Discussion 生成新 Order。
- Work 已开始未完成：不得偷偷加入新规则；取消，或完成不可分割的原子步骤后停止。
- Work 已有结果：按原预注册保存；新想法创建 Proposal，经 Discussion 后创建新 Work ID。
- Freeze 已开始：可取消或质疑实现；不得修改 Candidate 后沿用同一 Freeze。

## 角色

核心职能角色 + Market Pack（名册见 `references/role-roster.md`，交互规则见 `role-interaction-protocol.md`，选角规则见 `role-capability-matrix.yaml`）。每个动作用 `assign_roles.py` 选择 Owner / Challenger / Verifier（通常 3 个角色，不默认全员参与）；按当前市场用 `load_market_pack.py` 注入数据、执行与风险规则；用 `prepare_role_input.py` 生成裁剪输入包（facts / evidence-slice / allowed-tools / market-pack-context / required-output-schema / input-hashes）。角色按专属 Schema 产出 Artifact（`validate_role_artifacts.py`），工具与路径调用前经 `tool_guard.py` 检查并记录日志（`validate_role_permissions.py` 复核）；签署与否决经 `validate_role_signoffs.py` 校验，Alex 不得取消专业否决。用户意见是最高优先级输入，Alex 负责综合与 Decision Map，不替用户决定。

当前实现的权限为"协议隔离 + 调用前检查 + 日志"；若运行环境不能从底层真正隔离工具，输出必须标注"协议隔离"而非"工具硬隔离"。

## 输出：Checkpoint 与编号选项

每个原子动作完成后，输出 Checkpoint（`templates/checkpoint.yaml` 结构）：Active Idea、刚完成动作、结论、新增证据、产物、Case 变更、待处理提案、生命周期、终止检查、推荐下一步。然后给出基于当前实际情况的动态编号选项（例如：一、继续推荐动作（推荐）；二、先讨论新提案；三、查看 Idea 完整状态；四、切换历史 Idea；五、暂停/结束），用户直接回复数字选择。

## 结束

首次 Discussion 为每个 Idea 建立 Completion Contract（成功条件、必答问题、`stop_rules`）。每个动作完成后检查终止条件；继续研究的充分条件是仍然存在一个重要、明确、可回答且未超过预算的问题。关闭结果：`frozen / no_edge / insufficient_evidence / exhausted / stopped_by_user / superseded`；只有用户确认后才从 `closure_proposed` 进入 `closed`。
