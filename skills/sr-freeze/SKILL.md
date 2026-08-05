---
name: sr-freeze
description: 已迁移到统一 strategy-research Skill（短名 $sr）。本入口仅用于兼容旧调用；Freeze 逻辑已迁移为统一 Skill 的 Freeze Action。
---

# SR Freeze（已迁移）

本 Skill 已被统一的 `strategy-research` Skill 取代。

- Freeze 逻辑迁移为统一 Skill 的 Freeze Action（`strategy-research/references/freeze-action.md`）。
- 独立数据、压力矩阵、四方签署与不可调参规则保留在统一 Skill 中。
- 新冻结请使用 `$strategy-research`（短名 `$sr`）；历史冻结工件可按只读方式导入。

本目录保留仅为兼容旧调用，不再维护新的生命周期规则。
