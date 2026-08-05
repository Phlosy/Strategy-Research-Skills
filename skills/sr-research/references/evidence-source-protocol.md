# 来源与证据协议

所有外部事实先进入 Evidence Ledger，再进入角色意见、研究假设或阶段结论。搜索摘要、模型记忆和未打开的链接只能作为线索，不能当作已经核验的来源。

## 调研动作

1. 明确要核验的原子主张；不要让一个 Evidence ID 同时承载多个互不相干的事实。
2. 实际打开来源，检查正文是否直接支持主张，并记录页面标题、作者或发布机构、URL/本地路径、发布日期或版本、正文定位和访问日期。
3. 优先使用交易所规则页、官方 API 文档、原始数据集、论文或监管文件等一手来源。
4. 对会改变策略方向、数据口径、交易成本或可执行性的关键事实，寻找第二个独立来源；两个转载同一稿件的站点不算独立来源。
5. 若来源不可访问、正文不支持主张、只有搜索摘要或无法判断版本，标为 `unverified`。
6. 若可信来源互相冲突，保留双方并标为 `disputed`；不得挑选更符合角色立场的一方。

## Evidence Ledger 状态

| 状态 | 含义 | 决策资格 |
|---|---|---|
| `verified-primary` | 至少一个实际访问的一手来源直接支持主张 | 可以，但关键事实仍应尽量交叉验证 |
| `corroborated` | 至少两个独立发布者的来源支持主张 | 可以 |
| `single-source` | 只有一个可访问来源支持主张 | 非关键事实可用，必须披露低置信度 |
| `disputed` | 可信来源冲突且尚未解决 | 不可用于阶段晋升 |
| `unverified` | 未访问、无法定位或不支持主张 | 不可用于推荐或阶段晋升 |

`critical: true` 的 `single-source` 必须设置 `decision_eligible: false`。`disputed` 与 `unverified` 永远不得设置为决策可用。

## 账本规则

- 每行一个 JSON 对象；`evidence_id` 在整个 Strategy Case 内唯一且稳定。
- `sources` 中每项必须含 `title`、`publisher`、`published_at_or_version`、`locator`、`accessed_at`、`source_type`，以及 `url` 或 `local_path`。
- `source_type` 只能是 `primary` 或 `secondary`。
- `evidence_kind` 只能是 `fact` 或 `data`。数据证据还必须有 `data_context`，记录 `provider`、`market`、`instrument`、`time_range`、`retrieved_at`、`point_in_time_visibility` 和 `snapshot_id`。
- 账本只追加，不覆写或删除历史行。结论变化时新增 Evidence ID，并在 `notes` 中引用旧 ID。
- 可选 `role` 字段标注证据来源角色；`shared` 或缺失表示共享证据，所有角色可引用；角色引用的非共享证据应对应其所属角色。
- 事实陈述使用 `[EV-xxx]`；推断必须明确写“推断”，并列出支撑它的 Evidence ID。
- 来源失效不删除旧记录；新增降级记录并更新相关工件的证据状态。

运行 `python scripts/validate_evidence_ledger.py <ledger.jsonl>` 检查结构；有旧快照时加入 `--previous <old.jsonl>` 检查追加性。
