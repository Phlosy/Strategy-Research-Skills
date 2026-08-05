# 角色体系重构交付说明

## 1. 当前角色体系问题诊断

重构前角色已有不同思考协议、来源范围、强制概念与中间产物，但仍是"不同人设 + 检查清单对同一问题发表意见"：共享同一份 Case/Ledger/Brief 视图、使用同一套工具、输出同一通用模板（观点/事实/推断/反证/建议实验），因此结论容易趋同；Quinn 同时承担数据治理与统计职责；没有工程复现角色；没有品种级知识注入；没有签署/否决机制；`sequential-fallback` 仅靠文字声明。

## 2. 新旧角色映射

| 旧 | 新 role_id | 变化 |
|---|---|---|
| Alex | research_chair | 保留名称，改为纯主持 + Decision Map |
| Sophia（多头研究员） | mechanism_analyst | 机制与收益来源分析 |
| Marcus（空头研究员） | falsification_lead | 证伪与基线负责人 |
| Quinn（量化与数据） | statistical_methodologist | 只留统计职责 |
| — | data_steward（Iris） | 新增，承接 Quinn 的数据职责 |
| Maya | regime_analyst | 保留状态与非平稳性 |
| Ethan | execution_analyst | 强化执行与微观结构 |
| Riley | risk_analyst | 保留风险职责 |
| — | reproducibility_auditor（Owen） | 新增复现与工程审计 |
| Nora / Felix | event_macro_analyst / fundamental_analyst | 改为按需启用 |

## 3. 新核心角色名册

见 `skills/strategy-research/references/role-roster.md`：11 个角色，每个含 role_id、职能、专属产物、硬否决域与禁止越界事项。

## 4. 职责、权限、专属产物与否决

机器可读定义在 `references/role-source-manifest.json`：view（证据种类/状态/关键词/是否可见收益与原始数据）、allowed_tools / denied_tools、allowed_paths / denied_paths、allowed_evidence_types、required_artifact、veto_rules（含 integrity 标记）。专属 Schema 在 `schemas/roles/*.json`。

## 5. Owner / Challenger / Verifier 分配

`references/role-capability-matrix.yaml` + `scripts/assign_roles.py`：Research 按 domain 选 owner（data→data_steward 等），challenger 默认 falsification_lead，verifier 按 domain 映射；initial_discussion 固定 Alex+Sophia+Marcus；work_design/work_evaluation/freeze 有独立阵容；通常 3 角色，上限 5。

## 6. Market Pack 架构

`market-packs/common + equities/futures/options/crypto/rates-bonds/fx`，每个含 data_contract / execution_rules / risk_rules / research_checklist / sources；`load_market_pack.py` 合并 common 与品种并校验；`market-pack-protocol.md` 说明结构、凭据与数据接口。

## 7. 各金融品种差异

股票（复权/公司行为/退市/幸存者/财报点时/停牌/涨跌停/借券）、期货（合约/主力/连续合约/换月/基差/保证金/交割/夜盘/乘数/展期）、期权（链快照/美式欧式/IV/Greeks/bid-ask/OI/早行权/指派/Pin Risk）、Crypto（碎片化/资金费率/标记价/强平/保险基金/24×7/中断/稳定币/链上/供应）、利率债券（净价全价/应计利息/久期凸性/DV01/回购/信用利差/评级/宏观发布）、外汇（Spot Date/隔夜利息/Swap Points/Fixing/时区/OTC/干预）。

## 8. 数据获取与标准化脚本

`scripts/data/`：discover / fetch_metadata / fetch_raw / normalize / snapshot / validate / point_in_time_check，均为 provider adapter 接口 + stub；无适配器时退出码 2 并明确"未获取、未写入、不伪造数据"；凭据从项目配置读取，Skill 不保存 API Key。

## 9. 输入隔离机制

`prepare_role_input.py` 生成每个角色的裁剪包：packet.yaml / task.md / facts.json / evidence-slice.jsonl / allowed-tools.yaml / market-pack-context.yaml / required-output-schema.yaml / input-hashes.yaml；证据切片按 view 过滤，收益数字按 see_returns 是否披露；包哈希记录实际下发内容。

## 10. 工具与路径权限机制

`tool_guard.py` 调用前检查 allowed/denied tools 与 paths 并追加 JSONL 日志；`validate_role_permissions.py` 复核日志。当前为"协议隔离 + 检查 + 日志"，不是底层工具硬隔离；输出必须如实标注。

## 11. 讨论与交叉审查流程

Round 0 问题分解 → Round 1 隔离专属产物 → Round 2 定向交叉审查（矩阵指定，如 Marcus 审 Sophia、Iris 审 Quinn、Quinn 审 Maya）→ Round 3 `maintain/revise/withdraw` 并指明修改字段 → Round 4 Decision Map；默认最多 3 轮。

## 12. 签署、否决与用户覆盖

签署结果 `pass / conditional_pass / fail / not_applicable / insufficient_evidence`；否决必须含 domain/rule_id/evidence_ids/reason/remediation；Alex 不得取消专业否决；修复后由原领域角色重新签署；用户可覆盖非安全门禁但必须记录；完整性类否决（泄漏/造假/调参/哈希）不得无记录覆盖；`validate_role_signoffs.py` 校验。

## 13. 新增/修改文件清单

- 新增：`schemas/`（11 角色 + assignment + signoff）、`market-packs/`（7 个包）、`scripts/data/`（8 个文件）、`scripts/assign_roles.py / validate_role_assignments.py / validate_role_artifacts.py / validate_role_permissions.py / tool_guard.py / validate_role_diversity.py / validate_role_signoffs.py / load_market_pack.py`、`references/role-interaction-protocol.md / market-pack-protocol.md / role-capability-matrix.yaml`、`docs/role-refactor-deliverables.md`、测试 `tests/test_role_system.py` 与夹具。
- 重写：`role-source-manifest.json`（v2，11 角色）、`role-roster.md`、`discussion-loop.md`、`research-action.md`、`work-action.md`、`freeze-action.md`、模板（research-task/work-order/freeze-contract）、SKILL.md、README、`validate_suite.py`、`test_skill_contracts.py`。

## 14. 测试场景与结果

81 个单元测试全部通过（新增 19 个角色体系测试）：选角不默认全员、专属产物 Schema、职责越界（通用模板失败）、数据否决（veto 校验）、统计/执行/复现否决、Market Pack 差异注入、权限拒绝与日志复核、输入包隔离与哈希不同、模板化趋同警告、合法共识不阻断、sequential-fallback 披露、Freeze 独立签署。

## 15. 兼容与迁移说明

旧 `validate_role_opinions.py` 与旧共享层角色协议保留为兼容入口；旧 fixture 保留用于证明新体系能识别趋同；Strategy Case、Evidence Ledger、哈希链与用户门禁保持兼容；`role-source-manifest.json` 升级为 v2 并保留旧字段（required_concepts 等）。

## 16. 未实现的硬隔离能力与真实限制

- 工具/路径权限是"协议级 wrapper + 检查 + 日志"，不是操作系统级沙箱；同一模型上下文仍可绕过（如实披露为协议隔离）。
- 输入切片是文件级裁剪，`sequential-fallback` 下角色仍共享生成上下文（标记为 committee simulation）。
- Market Pack 为知识/规则注入，不包含真实供应商适配器；数据脚本是 stub，需用户提供 adapter。
- `validate_role_diversity.py` 是诊断工具（警告），不能证明认知独立性。
