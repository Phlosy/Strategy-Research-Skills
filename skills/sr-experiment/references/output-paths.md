# 输出路径与命名规范

所有 SR 阶段生成的文档、账本和报告必须写入当前策略项目根目录下的 `Docs/`，按 Skill 分目录；不得写入 Skill 安装目录或其 `references/`、`assets/` 等内部目录。

## 输出根目录

- 项目根：用户当前策略项目的根目录（调用 Skill 时所在的工作目录，或存放 Strategy Case 的项目目录），不是 Skill 的安装目录。
- 统一输出根：`<项目根>/Docs/`。首次生成时自动创建，已存在则复用；不覆盖已有文件。
- 路径记录：Strategy Case 元数据中的 `path` 使用相对项目根的路径（例如 `Docs/sr-create/SR-20260805-001-evidence-ledger.jsonl`），`source_artifacts` 记录只读来源路径与 SHA-256。

## 分 Skill 目录

| Skill | 输出目录 |
|---|---|
| sr-create | `<项目根>/Docs/sr-create/` |
| sr-research | `<项目根>/Docs/sr-research/` |
| sr-experiment | `<项目根>/Docs/sr-experiment/` |
| sr-freeze | `<项目根>/Docs/sr-freeze/` |

## 文件命名

统一格式：`<strategy_id>-<artifact_type>.<ext>`

- `strategy_id`：Strategy Case 中的稳定 ID，例如 `SR-20260805-001`。
- `artifact_type`：小写连字符词，按下表使用模板对应的类型。
- `ext`：Markdown 工件为 `.md`，证据账本为 `.jsonl`。

| Skill | artifact_type | 示例 |
|---|---|---|
| sr-create | `strategy-brief`、`strategy-case`、`evidence-ledger` | `SR-20260805-001-strategy-brief.md` |
| sr-research | `research-preregistration`、`candidate-report`、`strategy-case`、`evidence-ledger` | `SR-20260805-001-candidate-report.md` |
| sr-experiment | `experiment-preregistration`、`experiment-report`、`strategy-case`、`evidence-ledger` | `SR-20260805-001-experiment-report.md` |
| sr-freeze | `freeze-contract`、`frozen-release`、`strategy-case`、`evidence-ledger` | `SR-20260805-001-frozen-release.md` |

同一 Case 的同一 `artifact_type` 在同一 Skill 目录内只保留一份当前文件。需要生成修订版时使用序号：`<strategy_id>-<artifact_type>-revN.<ext>`，并在新文件内记录父文件 SHA-256；不原地覆盖旧文件。

## 禁止

- 不得把生成文档写入 Skill 安装目录、`shared/`、`skills/` 或各 Skill 的 `references/`、`assets/` 目录。
- 不得用模板文件名（如 `strategy-brief-template.md`）作为最终输出文件名。
- 不得用无 `strategy_id` 的通用名称（如 `report.md`、`evidence-ledger.jsonl`）保存跨 Case 工件。
