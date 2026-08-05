# 重构交付说明：统一 strategy-research Skill

## 1. 重构前仓库现状与问题

重构前为四个独立 Skill（`sr-create` / `sr-research` / `sr-experiment` / `sr-freeze`）+ `shared/` 规范源（同步复制进四个 Skill）+ 6 个共享校验脚本 + 45 个测试。核心问题：

- 生命周期被写成线性：Create → Research → Experiment → Freeze，实际是“一个 Case 走到底”的单向流程；
- 多想法无法并存：Strategy Case 是单一实例，新想法会覆盖或混入当前 Case；
- 结果只存在于聊天历史与单一 Case 文件，没有项目级持久索引与切换/恢复能力；
- Experiment 只验证单一改动，失败后缺少有序转向路径（后续已补 Failure Pivot，但仍是阶段内机制）；
- 用户只能在预设门禁处参与，不能在任意时刻插入新意见、切换方向或暂停；
- 运行时产物与 Skill 文件同库管理，缺少“Skill 只装协议、项目存数据”的边界。

## 2. 最终架构

```text
strategy-research（统一 Skill，短名 $sr）
└── 持续 Discussion Loop（控制、解释、协作层）
    ├── Research Action  —— 回答外部事实/理论/数据/证据问题
    ├── Work Action      —— 实现、运行、复现、计算验证（单一变化）
    └── Freeze Action    —— 对锁定 Candidate 的不可调参独立验证
```

每个原子动作由 Discussion 创建与调度，完成后保存结果、形成检查点并返回 Discussion；不自动串联。用户输入优先级：用户最新明确指令 > 防数据窥探/结果后调参/造假硬约束 > 已确认任务 > 上次推荐。

## 3. 关键设计决策

1. **单 Skill 单入口**：`strategy-research` 是唯一权威 Skill；旧四 Skill 转为迁移入口，能力分别并入 Discussion / Research / Work / Freeze。
2. **项目级 Registry**：`Docs/strategy-research/` 保存 `registry.yaml`（机器索引）+ `registry.md`（人读总览）+ `active-idea.yaml` + `ideas/IDEA-XXX/`；Skill 安装目录只放协议/模板/角色/脚本。
3. **多想法并行**：每个 Idea 独立 `case.yaml`、Evidence Ledger、Activity Log、Proposals 与产物目录；`active_idea_id` 唯一指定当前交互 Idea；已关闭 Idea 默认只读。
4. **受限 YAML 子集**：`sr_yaml.py` 提供标准库纯实现（块映射/嵌套/序列/注释/标量），避免引入 PyYAML 依赖；所有模板限制在该子集内。
5. **原子动作纪律**：一次调用最多一个主要原子动作；禁止 Research→Work、Work→Work、Work→Freeze 自动串联。
6. **机械门禁**：`validate_gate.py` 强制用户确认；`validate_work_order.py` 强制单一变化；`validate_freeze_contract.py` 强制 `no_retuning` 与压力矩阵；`validate_registry.py`/`validate_case.py` 强制路径、唯一性、哈希与关闭字段。
7. **结束权归用户**：Skill 只能提出 `closure_proposed`，用户确认后进入 `closed`；关闭结果 `frozen / no_edge / insufficient_evidence / exhausted / stopped_by_user / superseded`。

## 4. 新 Skill 目录结构

见 README「统一 Skill 目录结构」；权威内容不再依赖 `shared/` 同步，`shared/` 保留给旧兼容入口维护。

## 5. 项目级 Registry 目录结构

```text
<project-root>/Docs/strategy-research/
├── registry.yaml
├── registry.md
├── active-idea.yaml
└── ideas/IDEA-001-<slug>/
    ├── case.yaml
    ├── overview.md
    ├── evidence-ledger.jsonl
    ├── activity-log.jsonl
    ├── proposals.yaml
    ├── research/  work/  candidates/  freeze/  artifacts/
```

## 6. 生命周期与结束逻辑

- Idea 状态：`active / paused / blocked / closure_proposed / closed / superseded`。
- 关闭结果：`frozen / no_edge / insufficient_evidence / exhausted / stopped_by_user / superseded`。
- Completion Contract：成功条件、必答问题、`stop_rules`（max_research_actions / max_work_actions / max_freeze_attempts / same_failure_limit / no_progress_limit）。
- 终止检查：每个动作后执行；继续研究的充分条件是仍存在一个重要、明确、可回答且未超过预算的问题。
- 死胡同防线：同机制族失败 ≥2 次需 ≥2 个新外部证据或换族；≥3 次硬停（除非用户覆盖）；转向提案必须通过 `validate_pivot_proposal.py`。

## 7. 用户随时参与

- Work 未执行：原 Order 标 `superseded_before_execution`，生成新 Order；
- Work 已开始：取消或完成不可分割原子步骤后停止，不偷偷加规则；
- Work 已有结果：按原预注册保存，新想法转 Proposal，经 Discussion 后建新 Work ID；
- Freeze 已开始：可取消或质疑实现，不得改 Candidate 后沿用同一 Freeze；
- 已运行实验不会被用户新想法无痕修改。

## 8. 多 Idea 创建、索引、切换与恢复

- 新独立想法：`new_idea.py` 创建稳定 `IDEA-XXX`，不覆盖当前 Idea；
- 当前 Idea 改进：写入 `proposals.yaml`，返回 Discussion；
- List：`registry.md` 表格 + 编号选项（编号仅本次展示，永久标识是 Idea ID）；
- 切换/继续/打开：`switch_idea.py` 更新 `active_idea_id`；
- 暂停/恢复/关闭：更新 `case.yaml` 生命周期字段并记 Activity Log。

## 9. 迁移说明

| 旧入口 | 迁移去向 |
|---|---|
| `sr-create` | 首次 Discussion（`initial_discussion`），保留角色讨论/证据/确认机制 |
| `sr-research` | Research Action（`research-action.md`） |
| `sr-experiment` | Work Action（`work-action.md`），扩展覆盖消融/稳定性/跨标的/负对照/复现 |
| `sr-freeze` | Freeze Action（`freeze-action.md`） |

旧入口保留为兼容迁移提示；历史工件可按只读方式导入统一 Registry。

## 10. 新增/修改文件清单

- 新增 `skills/strategy-research/`：SKILL.md、agents/openai.yaml、9 个 references、7 个 templates、17 个 scripts。
- 重写四个旧 Skill 的 SKILL.md 为迁移入口（目录与旧文件保留）。
- 新增测试：`test_yaml_subset.py`、`test_registry_flow.py`、`test_validators_new.py`、`test_scenarios.py`。
- 更新测试：`test_skill_contracts.py`、`test_lifecycle_handoffs.py`、`scripts/validate_suite.py`。
- 更新 README；新增本交付文档。

## 11. 校验脚本说明

| 脚本 | 作用 |
|---|---|
| `init_registry.py` | 初始化项目 Registry 骨架 |
| `new_idea.py` / `switch_idea.py` | 创建 Idea / 切换 Active Idea |
| `sync_registry.py` / `render_registry.py` | 从 Case 同步 Registry / 渲染 registry.md |
| `validate_registry.py` | Registry 结构、路径、唯一性、md/yaml 同步 |
| `validate_case.py` | Case 字段、生命周期、计数、哈希、关闭字段 |
| `validate_evidence_ledger.py` | 账本结构与只追加 |
| `validate_gate.py` | Research/Work/Freeze 用户确认门禁 |
| `validate_handoff.py` | 父工件开放项逐项引用 |
| `validate_role_opinions.py` | 角色意见强制要素与 EV 引用 |
| `validate_work_order.py` | 单一概念变化、数据契约、预算 |
| `validate_freeze_contract.py` | no_retuning、独立数据、压力矩阵 |
| `validate_pivot_proposal.py` | 转向外部证据与同族上限 |
| `prepare_role_input.py` | 角色隔离输入包 |
| `sr_yaml.py` / `sr_project.py` | YAML 子集与路径助手 |

## 12. 测试场景与结果

62 个单元测试全部通过（含旧共享逻辑测试与 npm 安装器 3 项）。覆盖：

- 场景 1 创建第一个 Idea：IDEA-001 + Case + Registry + Active（`test_registry_flow`）。
- 场景 2 中途新独立 Idea：IDEA-002 并存、不覆盖、可切换（`test_registry_flow`、`test_scenarios`）。
- 场景 3 当前 Idea 改进：proposals.yaml 机制（协议层）。
- 场景 4 List：表格 + 稳定 ID 映射（`test_scenarios`）。
- 场景 5 Work 结果后插入新意见：原 Work 保存、新提案/新 ID（协议层）。
- 场景 6 Freeze 失败：invalid 契约被拒、valid 契约通过（`test_validators_new`）。
- 场景 7 停止规则：Completion Contract 字段与 exhausted 语义（`test_lifecycle_handoffs`）。
- 场景 8 用户结束：closed 需 closure_result + closed_at（`test_scenarios`）。
- 场景 9 已关闭只读：closed 字段强制（`test_scenarios`）。
- 场景 10 路径检查：Registry 拒绝 Docs 外路径（`test_scenarios`）。

## 13. 实际使用示例

```text
用户：创建一个新的策略想法：研究 BTC 1H 量价结构概率模型
Skill：初始化 Registry → 创建 IDEA-001 → 首次 Discussion 澄清假设与范围 → 输出 Checkpoint 与编号选项

用户：先调研已实现波动率是否有可预测聚类
Skill：创建 RESEARCH-001 → 用户确认 → 角色隔离调研 → 更新 Evidence Ledger → 返回 Discussion

用户：实现最小可复现回测
Skill：创建 WORK-001（single_change）→ validate_gate 确认 → 执行 → 生成 Work Report → 返回 Discussion

用户：列出所有想法 / 切换到第二个想法 / 暂停当前想法
```

## 14. 尚未完成或存在风险的部分

- `case.yaml` 的语义字段（maturity、current_conclusion、recommended_next_action）由 Agent 维护，脚本只做结构校验；内容质量仍依赖执行纪律。
- Activity Log 写入目前依赖 Skill 运行逻辑，尚无独立脚本强制逐事件追加（Registry/新建事件由脚本写入）。
- 旧四 Skill 的目录与 `shared/` 保留为兼容层，未来可整体移除并清理同步脚本。
- 受限 YAML 子集不支持锚点/多行字符串等特性；超出子集的文件会解析失败（按设计拒绝）。
- quick_validate 依赖 PyYAML，本机系统 Python 未预装，验证套件中该步骤需自带依赖环境运行（与重构无关的既有环境问题）。
