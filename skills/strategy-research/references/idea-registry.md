# 项目级 Idea Registry

Registry 是项目内所有策略想法的持久化总索引，不依赖聊天历史。

## registry.yaml

```yaml
registry_version: 1
active_idea_id: IDEA-002
ideas:
  - idea_id: IDEA-001
    title: MACD 背离反转策略
    summary: 使用多周期 MACD 背离识别潜在反转
    created_at: ...
    updated_at: ...
    lifecycle_status: active
    closure_result: null
    maturity: idea
    objective: ...
    expected_target: ...
    current_conclusion: ...
    current_action:
      type: work
      id: WORK-006
      status: completed
    progress:
      mandatory_questions_resolved: 3
      mandatory_questions_total: 7
      research_actions_completed: 4
      work_actions_completed: 6
      freeze_attempts: 0
    current_candidate_id: CANDIDATE-002
    main_open_question: ...
    next_recommended_action:
      type: research
      reason: ...
    blockers: []
    path: Docs/strategy-research/ideas/IDEA-001-macd-divergence/
    case_hash: ...
```

- `active_idea_id` 唯一指定当前交互 Idea；多个未关闭 Idea 可以同时处于 `active` 状态，但只有 Active Idea 接受下一次动作。
- 进度使用可核验指标（必答问题完成数、Research/Work/Freeze 次数、成熟度、当前 Candidate），不生成主观百分比。

## 单个 Idea 目录

每个 Idea 有独立 `case.yaml`（必填字段见 `templates/strategy-case.yaml`）、`evidence-ledger.jsonl`（只追加）、`activity-log.jsonl`（只追加）、`proposals.yaml` 和 research/work/candidates/freeze/artifacts 子目录。

## 活动日志

Activity Log 记录“这个 Idea 发生过什么”（创建、切换、提案、动作完成、Candidate、Closure、暂停/恢复、状态迁移、Registry 同步），每条含 `event_id / idea_id / timestamp / event_type / summary / related_artifacts / previous_case_hash / new_case_hash`。它不替代 Evidence Ledger（记录结论依据的证据）。

## 用户提案

当前 Idea 内的改进输入记录到 `proposals.yaml`：`proposal_id / content / submitted_at / status / source`。状态：`pending_review / accepted / rejected / deferred / implemented / superseded`。

## List、切换与恢复

支持 `list / new / open / switch / continue / status / pause / resume / close` 语义（自然语言即可）。List 输出表格与编号选项；编号只用于本次展示，永久标识是 Idea ID；切换使用 `switch_idea.py` 更新 `active_idea_id` 与 `active-idea.yaml`。
