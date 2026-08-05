# 可执行闭环交付说明

## 1. 修复前问题摘要

- `validate_suite.py` 因系统 Python 缺 PyYAML 退出码 1；
- 生命周期/动作/结束条件/Proposal 只有协议与模板，无统一状态迁移脚本；
- Candidate/Freeze 只有校验器，没有不可绕过的晋升/冻结闸门；
- Closed Idea 无写保护；Checkpoint 无渲染器；旧 `validate_role_opinions.py` 未转调新验证器；
- 数据层全部为 stub，无可用离线 Provider；Market Pack 无独立机器校验脚本。

## 2. 可执行生命周期状态机

`references/lifecycle-state-machine.yaml`：active/paused/blocked/closure_proposed/closed/superseded；合法迁移表见文件；closed/superseded 不可回退。`scripts/transition_idea.py` 统一迁移：校验状态、必要字段（closure_proposed 需 closure_reason/result；closed 需先 propose 且用户确认）、更新时间、更新 Case Hash、写 Activity Log、同步 Registry；非法迁移直接失败。

## 3. Action Manager

`scripts/action_manager.py`：plan/confirm/start/complete/invalidate/cancel/supersede/return-to-discussion。硬规则已机器实现：同一 Idea 同时只允许一个未结束 Action（planned/awaiting_confirmation/confirmed/running/awaiting_discussion 均阻断新 plan）；完成动作后必须 return-to-discussion 才能规划下一个；Action ID 自动递增不可复用；每次变化写 Activity Log 并同步 Registry。

## 4. Completion Evaluator

`scripts/evaluate_completion.py`：机器可判定的硬触发（research/work/freeze 计数上限、连续无进展上限、Freeze 有效通过、必需签署、Active Veto、未解决必答问题、blocked）；输出 `continue_allowed / closure_recommended / proposed_result / hard_triggers / unresolved_questions / reason / evidence_ids`。no_edge / insufficient_evidence 不自动判定，必须由 Discussion 通过 `propose_closure.py` 形成带证据的 Closure Proposal。

## 5. Candidate / Freeze / Closure 强制闸门

- `promote_candidate.py`：Case 校验、Work Order 校验、Action 完成且 result=supported、Sign-off/Veto 校验、Active Veto 阻断、data hash 存在，任一失败不创建 Candidate。
- `begin_freeze.py`：Candidate 已晋升、Contract 校验、用户确认、candidate_hash 与 Candidate 文件哈希一致、无未结束 Action、无 Active Veto、Freeze ID 不可复用；Contract 复制锁定。
- `finalize_freeze.py`：Contract 未变、no_retuning=true、压力矩阵完整、全部必需签署存在、无 Fail/Active Veto、Repro 签署通过、Candidate 哈希与开始时一致，才写 frozen；rejected 记录 freeze_rejected。
- Closure：Skill 只能 propose（`propose_closure.py`），用户 confirm（`confirm_closure.py`）才 closed；reject（`reject_closure.py`）回 active。

## 6. Proposal 管理

`scripts/manage_proposal.py`：add/list/accept/reject/defer/implement/supersede；implemented 必须关联 Action ID；状态迁移表强制；每次写 Activity Log；Closed Idea 拒绝写入。

## 7. Closed Idea 写保护

`sr_state.assert_writable` 被所有 mutation 脚本（action/proposal/evidence/transition/promote/freeze）调用；closed 时任何写入抛 PermissionError；继续研究需 `new_idea.py --parent --supersedes/--reopens` 记录 parent/derived_from/supersedes/reopens_as。测试证明 closed 后 plan/add/evidence 均被拒绝。说明：无法阻止模型绕过脚本直接改文件，但正式流程与校验会拒绝非法哈希/状态。

## 8. Checkpoint 生成

`scripts/render_checkpoint.py`：读取 Case/Actions/Registry/Proposals/Completion Evaluation，输出 checkpoint.yaml + checkpoint.md；编号选项仅本次展示，`option_map` 绑定稳定 ID（如 review_action→WORK-006、review_proposal→PROPOSAL-003）。

## 9. 角色校验补强

- `validate_role_opinions.py` 改为兼容入口，转调 assignments/artifacts/diversity/signoffs；旧通用意见格式不再有效。
- 角色 Schema 增加 allowed_extra_fields，验证器拒绝未允许字段（职责越界检测）。
- 新增领域否决测试（stat/exec/risk/repro）、用户覆盖与完整性覆盖规则、Freeze 独立性（Sophia 不在签署者、Freeze ID 不复用、Candidate 篡改导致 finalize 失败、rejected 后同 Candidate 不可再 Begin）。

## 10. Market Pack 校验

`schemas/market-pack.schema.json` + `scripts/validate_market_pack.py`：Common 必需键、品种强制数据规则（equities: price_adjustment/delisting；futures: dominant/continuous；options: chain_snapshot/bid_ask；crypto: funding_rate/mark_price；rates-bonds: clean_dirty_price/accrued_interest；fx: spot_date/swap_points）、派生 rule_id 唯一性、Work Order market_pack 一致性、缺失强制规则时 Sign-off 不得 Pass。

## 11. 数据 Provider

- `provider_registry.py`：fixture/local 注册表，为未来供应商预留；
- `FixtureProvider`：完全离线 discover/fetch_metadata/fetch_raw/normalize/snapshot/validate/point_in_time_check；
- `LocalFileProvider`：CSV/JSON、字段映射、时间戳/时区配置、哈希 manifest、原始/标准化分离；
- 输出写入 `Docs/strategy-research/ideas/<idea>/data/`；无适配器时仍明确失败（退出码 2），不伪造数据；凭据不实现（未来从环境变量/项目私有配置读取，不写入日志）。

## 12. 兼容层收敛

`shared/LEGACY.md` 标记旧层；`test_legacy_boundary.py` 断言旧四 Skill 的 SKILL.md 不含 input_state/执行流程/规则五问等协议定义，只允许迁移说明；统一 Skill 为唯一权威实现。

## 13. 新增/修改文件

- 新增：requirements-dev.txt、lifecycle-state-machine.yaml、transition_idea.py、action_manager.py、evaluate_completion.py、propose/confirm/reject_closure.py、promote_candidate.py、begin/finalize_freeze.py、manage_proposal.py、render_checkpoint.py、sr_state.py、sr_tools.py、evidence.py、schemas/market-pack.schema.json、validate_market_pack.py、data/provider_registry.py、data/providers/{fixture,local_file}_provider.py、shared/LEGACY.md、docs/executable-loop-deliverables.md、tests（test_executable_core / test_executable_loop / test_role_gaps / test_legacy_boundary）。
- 修改：validate_suite.py（PyYAML 可选）、SKILL.md、new_idea.py（parent/supersedes/reopens）、begin_freeze.py（ID 唯一/Contract 锁定）、validate_role_artifacts.py（strict fields）、validate_role_signoffs.py（完整性覆盖）、load_market_pack.py（--role 守卫）、data 7 个脚本（真实调用适配器）、README。

## 14. 测试清单与结果

`python3 -m unittest discover -s tests -p 'test_*.py'` → 101 个测试 OK（新增：生命周期非法迁移、单 Idea 单 Action、Action 返回 Discussion、Closure 需确认、Stop Rules、Closed 写保护、Proposal 生命周期、Candidate/Freeze 闸门、领域 Veto、用户 Override、非空 Evidence Slice、内置工具权限、Market Pack 规则、Provider 离线、完整成功闭环、Exhausted 失败闭环、旧兼容边界）。

## 15. 三条验证命令

```bash
python3 -m unittest discover -s tests -p 'test_*.py'
npm test
python3 scripts/validate_suite.py
```

全部退出码 0（quick_validate 在缺 PyYAML 时跳过并以仓库内 frontmatter 契约测试覆盖；安装 requirements-dev.txt 可启用外部校验）。

## 16. 运行环境限制

- 非底层工具沙箱：协议级守卫 + 审计；模型绕过脚本直接编辑无法被阻止，但会被哈希/状态校验拒绝。
- 无实时用户输入抢占：无法中断正在执行的原子动作；动作内不可分割步骤完成后停止。
- 数据 Provider 仅 Fixture/Local 离线实现；网络供应商为预留接口。
- Closure 的 no_edge / insufficient_evidence 仍需 Discussion 判断，脚本只做记录与门禁。

### 机器强制 vs 协议约束

机器强制：状态迁移、Action 单例、计数上限、Closed 写保护、Proposal 状态机、Candidate/Freeze 闸门、权限守卫、Market Pack 规则、Provider 离线路径。协议约束：Round 0-4 轮次编排、用户抢占、Checkpoint 输出时机、Closure 内容判断。
