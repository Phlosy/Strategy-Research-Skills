# Strategy Case 契约

Strategy Case 是四个 SR Skill 的最小共享状态，不是把全部研究结果塞进一个文件。每个阶段输出独立、不可变的 Markdown + YAML 工件，并通过路径与 SHA-256 串联。

## 必填元数据

- `schema_version`: 固定为 `sr-strategy-case/v1`。
- `strategy_id`: 创建时生成，整个生命周期不变。
- `artifact_id`、`artifact_type`、`created_at`。
- `case_status`: `idea`、`draft`、`candidate`、`challenger`、`frozen`、`stopped` 或 `rejected`。
- `language`: 默认 `zh-CN`，可由用户持久覆盖。
- `mode`: `standard` 或 `lightweight`，由 Alex 按复杂度选择并在 Case 中记录。
- `role_execution`: `isolated` 或 `sequential-fallback`。
- `exploratory`: 布尔值，后续阶段只能继承或升级为 true，不能静默清除。
- `decision_owner`: 固定为 `user`。
- `evidence_ledger`: 当前追加式 JSONL 的路径和 SHA-256。
- `parent_artifact`、`parent_sha256`: 初始 Brief 可为 null，后续必填。
- `source_artifacts`: 所有只读导入工件的路径、schema 与哈希。
- `baseline_version`、`baseline_sha256`: 当前不可变基线；尚未形成时为 null。
- `experiment_ledger`: 追加式实验索引路径；创建阶段可以为 null。
- `gate_status`: 当前阶段门禁，例如 `pending`、`edge_supported`、`no_edge` 或 `insufficient_evidence`。
- `hypothesis_family`、`family_attempts`: 可选；记录当前机制族与同族失败次数，供 `validate_pivot_proposal.py` 判断是否需要换族或补外部证据。
- `unresolved_dissent`: 未解决角色异议的稳定引用，后续阶段不得静默删除。

## 工件边界

- SR Create 输出 Strategy Brief；未经用户确认只能保持 `idea` 或 `exploratory`。
- SR Research 输出 Preregistration、Candidate Report 或明确的 `no_edge` / `insufficient_evidence` 报告。
- SR Experiment 输出 Experiment Preregistration、Challenger Report 和三态建议，不修改 Champion。
- SR Freeze 输出 Freeze Contract 与 Frozen Release；不执行部署或实盘交易。
- 旧 `strategy-research/v1` 工件只能只读导入，记录原路径与哈希，不原地迁移。

## 完整性检查

交接前计算文件 SHA-256，验证父文件仍存在且哈希一致，并验证报告引用的每个 Evidence ID 都存在于账本。若无法满足，输出阻断原因，不猜测缺失状态。

生成工件必须写入 `output-paths.md` 规定的目录，路径按相对项目根记录；禁止写入 Skill 安装目录。

交接前必须运行 `scripts/validate_handoff.py <父工件> <子工件>`：父文档的未解决分歧与 Evidence ID 未被逐项引用，或父/基 SHA-256 未记录时阻断交接。预注册进入实现或实验前运行 `scripts/validate_gates.py preregistration <文档>`，未通过视为未确认。
