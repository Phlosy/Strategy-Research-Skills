# 生命周期与结束逻辑

## Idea 生命周期状态

`active / paused / blocked / closure_proposed / closed / superseded`

- `active`：可以继续调度动作；多个未关闭 Idea 可同时 active，但 Active Idea 唯一（`active_idea_id`）。
- `paused`：用户暂停，不调度新动作。
- `blocked`：缺少仓库、数据、运行环境或必要输入；暂停状态，不必然关闭。
- `closure_proposed`：满足结束条件，等待用户最终确认。
- `closed`：用户确认后的终态；默认只读。
- `superseded`：被新版本/新 Idea 取代。

## 关闭结果

`frozen / no_edge / insufficient_evidence / exhausted / stopped_by_user / superseded`

- `frozen`：Candidate 已锁定、Freeze 有效通过、关键成功条件满足、无阻止冻结的未解决问题。
- `no_edge`：核心假设在当前范围得到充分反对，且没有新外部证据支持合理转向。
- `insufficient_evidence`：关键问题因数据、样本量或变量不可获得而无法判断；不得写成策略无效。
- `exhausted`：达到预算上限、重复失败上限或连续无进展上限。
- `stopped_by_user`：用户主动停止。

Skill 默认只能提出 `closure_proposed`，不得替用户正式关闭；只有用户确认后才进入 `closed`。

## Completion Contract

首次 Discussion 必须为每个想法建立 Completion Contract（字段在 `templates/strategy-case.yaml` 的 `success_conditions / mandatory_questions / stop_rules`）：

```yaml
stop_rules:
  max_research_actions: ...
  max_work_actions: ...
  max_freeze_attempts: ...
  same_failure_limit: ...
  no_progress_limit: ...
```

## 终止检查

每个动作完成后检查一次终止条件。继续研究的充分条件不是“还可以再试”，而是：**仍然存在一个重要、明确、可回答且未超过预算的问题。**

## 失败转向与死胡同防线

`no_edge / reject / insufficient_evidence` 是研究结论，不是研究终点。失败后按顺序：归因 → 外部证据检索 → 提出 2–3 个候选转向（每个方向绑定 EV ID，无来源必须标“探索性”）→ Alex 推荐 → 用户选择 → 新预注册。同机制族失败 ≥2 次必须补 ≥2 个新外部证据或换族；≥3 次硬停该族（除非用户明确覆盖）。转向提案进入新预注册前运行 `validate_pivot_proposal.py`。

预注册内发现的新信号（如失败研究中一个显著诊断量）按新假设处理：登记为 Proposal/Experiment Request，进入外部证据驱动的重新预注册；不因单次显著而直接晋升。
