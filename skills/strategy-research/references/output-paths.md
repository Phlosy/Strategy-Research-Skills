# 输出路径规范

Skill 安装目录只保存执行协议、模板、角色定义、校验脚本和使用说明。所有用户运行数据（Registry、Case、Evidence Ledger、Activity Log、Research/Work/Freeze 产物、用户提案、运行日志）必须写入用户当前策略项目根目录下的 `Docs/strategy-research/`，绝不写入 Skill 安装目录。

## 项目目录结构

```text
<project-root>/
└── Docs/
    └── strategy-research/
        ├── registry.yaml        # 机器可读总索引
        ├── registry.md          # 人类可读总览（由 registry.yaml 渲染）
        ├── active-idea.yaml     # 当前 Active Idea
        └── ideas/
            ├── IDEA-001-<slug>/
            │   ├── case.yaml
            │   ├── overview.md
            │   ├── evidence-ledger.jsonl
            │   ├── activity-log.jsonl
            │   ├── proposals.yaml
            │   ├── research/
            │   ├── work/
            │   ├── candidates/
            │   ├── freeze/
            │   └── artifacts/
            └── IDEA-002-<slug>/
```

## 初始化

首次使用时运行 `scripts/init_registry.py --project <项目根>` 创建骨架。若 Registry 不存在，Skill 先初始化再继续；初始化不得写入 Skill 安装目录。

## 禁止

- 禁止把任何运行时产物写入 Skill 安装目录、`shared/`、`skills/` 或模板目录。
- 禁止把多个 Idea 混入同一个 Case 或 Registry 条目。
- 已关闭 Idea 默认只读；重新开启必须创建新 Idea 或明确新版本，并记录来源关系。
- 所有路径以项目根相对路径记录；跨阶段引用使用 Idea ID + 文件相对路径。
