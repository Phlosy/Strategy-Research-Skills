# Strategy Research Skills

一套可安装的策略研究 Skill，核心是一个统一入口 `strategy-research`（短名 `$sr`）：在持续 Discussion 控制层下，用 Research（回答外部事实）、Work（实现与实验验证）、Freeze（不可调参独立验证）三个原子动作，管理用户项目内多个独立策略想法（Idea）的完整生命周期。

用户始终拥有方向选择与最终结束权；所有运行数据保存在用户项目 `Docs/strategy-research/` 下，不写入 Skill 安装目录。

## 核心原则

```text
Skill 负责研究行为和流程纪律；
项目目录负责保存用户的全部想法、状态、证据与产物；
Discussion 负责持续决策；
Research 回答外部事实；
Work 回答实验问题；
Freeze 回答 Candidate 是否可以冻结；
用户始终拥有方向选择和最终结束权。
```

不是单向的 Create → Research → Experiment → Freeze：Research / Work / Freeze 是可由 Discussion 反复调度的原子动作，每个动作完成后返回 Discussion，输出检查点与动态编号选项。

## 统一 Skill 目录结构

```text
skills/strategy-research/
├── SKILL.md
├── agents/openai.yaml
├── references/
│   ├── discussion-loop.md
│   ├── research-action.md
│   ├── work-action.md
│   ├── freeze-action.md
│   ├── lifecycle-and-closure.md
│   ├── idea-registry.md
│   ├── role-roster.md
│   ├── evidence-protocol.md
│   └── output-paths.md
├── templates/
│   ├── registry.yaml
│   ├── strategy-case.yaml
│   ├── research-task.yaml
│   ├── work-order.yaml
│   ├── freeze-contract.yaml
│   ├── checkpoint.yaml
│   └── registry.md
└── scripts/
    ├── init_registry.py          # 初始化项目 Registry
    ├── new_idea.py               # 创建新 Idea
    ├── switch_idea.py            # 切换 Active Idea
    ├── sync_registry.py          # 从 Case 同步 Registry
    ├── render_registry.py        # 渲染 registry.md
    ├── validate_registry.py
    ├── validate_case.py
    ├── validate_evidence_ledger.py
    ├── validate_gate.py          # Research/Work/Freeze 用户确认门禁
    ├── validate_handoff.py
    ├── validate_role_opinions.py
    ├── validate_work_order.py
    ├── validate_freeze_contract.py
    ├── validate_pivot_proposal.py
    ├── prepare_role_input.py
    ├── sr_yaml.py                # 受限 YAML 子集解析/转储
    └── sr_project.py             # 项目根与 Registry 路径助手
```

## 安装

```bash
npx --yes strategy-research-skills install --agent codex
```

支持 `--agent codex|claude|cursor|gemini|generic` 与 `--scope user|project`；也可只装统一 Skill：

```bash
npx --yes strategy-research-skills install --agent codex --skill strategy-research
```

安装后刷新会话。旧 `sr-create / sr-research / sr-experiment / sr-freeze` 保留为兼容入口，会提示迁移到统一 Skill。

## 使用示例

```text
创建一个新的策略想法：研究 BTC 1H 量价结构概率模型
列出我所有的策略想法
查看历史想法
继续上一次的想法
切换到第二个想法
暂停当前想法
给当前策略增加成交量过滤（作为提案）
先调研：已实现波动率是否在加密市场存在可预测的聚类
执行一个 Work：实现最小可复现回测并验证 baseline
对这个 Candidate 做 Freeze 独立验证
关闭当前想法
```

## 项目级 Registry

首次使用时统一 Skill 会在当前项目初始化：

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

每个 Idea 有独立目标、状态、进度、证据、产物与结束条件；Registry 只保存可核验进度指标，不生成主观百分比。

## 角色体系（核心职能角色 + Market Pack）

角色不是不同性格的评论者，而是承担不同研究产物的金融研究职能（`role_id` 稳定，人物名为 UI 标签）：

- **Alex** research_chair：问题分解、选角、Decision Map，无专业硬否决权；
- **Sophia** mechanism_analyst：机制链与可证伪预测（原多头研究员）；
- **Marcus** falsification_lead：基线阶梯、替代解释、负对照（原空头研究员）；
- **Iris** data_steward：数据血缘、点时可见性、快照哈希、幸存者偏差（从 Quinn 拆出，新增）；
- **Quinn** statistical_methodologist：统计设计、功效、FDR、收益层级（数据职责已拆分）；
- **Maya** regime_analyst：状态定义、覆盖矩阵、非平稳性；
- **Ethan** execution_analyst：订单翻译、费用/滑点/延迟/容量、制度约束；
- **Riley** risk_analyst：尾部、回撤、集中度、生存与压力；
- **Owen** reproducibility_auditor：复现、哈希、工作区隔离、Freeze 不可变（新增）；
- **Nora / Felix**：事件宏观 / 基本面，按需启用。

每个动作声明 Owner / Challenger / Verifier（通常 3 个角色，`assign_roles.py` 按 `role-capability-matrix.yaml` 选角）；角色获得裁剪输入包（`prepare_role_input.py`：facts / evidence-slice / allowed-tools / market-pack-context / required-output-schema / input-hashes），按专属 Schema 产出 Artifact（`validate_role_artifacts.py`），工具与路径经 `tool_guard.py` 检查并记录（`validate_role_permissions.py`），签署与否决经 `validate_role_signoffs.py` 校验，差异度经 `validate_role_diversity.py` 诊断（合法共识不阻断）。

金融品种差异通过 Market Pack 注入（common / equities / futures / options / crypto / rates-bonds / fx），每个 Pack 含数据契约、执行规则、风险规则、研究清单与来源；数据脚本为接口 + stub（无适配器时明确失败，不伪造数据），用户数据始终写入项目目录。

## 可执行闭环

生命周期状态机（`transition_idea.py`）、原子动作（`action_manager.py`）、结束条件（`evaluate_completion.py` + Closure 三脚本）、Candidate/Freeze 强制闸门（`promote_candidate.py` / `begin_freeze.py` / `finalize_freeze.py`）、Proposal 管理（`manage_proposal.py`）、Checkpoint 渲染（`render_checkpoint.py`）、内置工具权限（`sr_tools.py` + `evidence.py`）、Market Pack 机器校验（`validate_market_pack.py`）与 Fixture/Local 数据 Provider 均已实现并由测试覆盖。详见 `docs/executable-loop-deliverables.md`。

## 验证

```bash
python scripts/sync_shared_resources.py --check
python -m unittest discover -s tests -p 'test_*.py'
npm test
python scripts/validate_suite.py
```

测试覆盖：Registry 初始化/多 Idea/切换/List 渲染、Case 校验与哈希、Work Order 单一变化、Freeze Contract 压力矩阵与 `no_retuning`、用户确认门禁、证据账本、交接完整性、角色意见合规、转向提案、生命周期关闭、路径越界与已关闭只读。完整重构说明见 `docs/refactor-deliverables.md`。

## 迁移

旧四 Skill 的能力已迁移：Create → 首次 Discussion；Research → Research Action；Experiment → Work Action；Freeze → Freeze Action。旧目录保留为兼容入口；历史工件可按只读方式导入统一 Skill 的项目 Registry。
