# SR Strategy Research Skills

一套独立可安装的量化交易策略研究 Skill，把策略生命周期收敛为四个清晰入口：创建、初始研究、隔离实验和冻结。默认使用中文，角色名字固定为英文；所有外部事实都必须绑定实际核验的来源。

这个项目融合了多角色研究、严谨的实验纪律和可执行的策略落地流程，但运行时不依赖 TradingAgents、Vibe-Trading 或其他仓库。

## 生命周期

```mermaid
flowchart LR
    A[想法] --> B[SR Create]
    B -->|用户确认 Brief| C[SR Research]
    C -->|Candidate| D[SR Experiment]
    D -->|promote 为新 Candidate| D
    C -->|锁定 Candidate| E[SR Freeze]
    D -->|锁定新 Candidate| E
    E -->|frozen| F[不可变版本]
    E -->|失败后的修改| D
```

| Skill | 何时使用 | 核心输出 |
|---|---|---|
| `sr-create` | 新建策略、想法模糊、希望多角色调研或找盲点 | 经用户确认的 Strategy Brief |
| `sr-research` | 首次规划、实现和回测，或解释完整收益层级 | Preregistration、代码/回测、Candidate Report |
| `sr-experiment` | 结果后加规则、调参数、改退出，研究 MFE/MAE | 隔离 Challenger、规则五问和晋升建议 |
| `sr-freeze` | 对锁定 Candidate 做独立测试和压力验证 | Freeze Contract、四方签署和 Frozen Release |

策略定义始终覆盖：

`市场状态 → 候选入场 → 信号确认与过滤 → 仓位和风险管理 → 退出管理`

研究证据按以下顺序积累：

`数据与基线 → 原始信号 → 市场状态 → 退出 → 组合资金 → 隔离增量实验 → 冻结压力测试`

## 输出位置

所有阶段生成的文档统一写入当前策略项目根目录下的 `Docs/`，每个 Skill 使用自己的子目录（`Docs/sr-create/`、`Docs/sr-research/`、`Docs/sr-experiment/`、`Docs/sr-freeze/`），文件命名 `<strategy_id>-<artifact_type>.<ext>`，不写入 Skill 安装目录。完整规则见 `shared/references/output-paths.md`。

每个 Skill 运行结束都会输出预设的编号下一步选项（一/二/三/四/五），并根据本次实际结果在对应选项后标注（推荐），用户直接回复数字即可选择；固定选项与推荐规则见 `shared/references/handoff-recommendation.md`。

## 门禁校验

关键门禁有可运行脚本支撑，不依赖模型自觉：

- `validate_gates.py preregistration <文档>`：校验预注册已获用户确认（`user_confirmed_at` 非空）且 Walk-forward 折设计与 purge/embargo/停止门槛已锁定；未通过视为未确认，禁止进入实现或实验。
- `validate_gates.py report <报告>`：校验锁定折只评价一次（`locked_test_evaluated_once: true`）且报告声明了逐折结果。
- `validate_handoff.py <父工件> <子工件>`：校验子工件逐项引用了父工件的未解决分歧（`DISSENT-*`）与 Evidence ID，并记录父/基 SHA-256；缺失项阻断交接。

多角色独立性以真隔离为优先：需要独立性时宁可减少角色数也要隔离；无法隔离的回退结果按“内部辩论纪要”定性，不表述为独立专家意见。复杂度低的构想可用轻量模式（2–4 名角色、1–2 轮讨论），在 Case 中记录 `mode`。

## 研究群组

SR Create 会选择 4–7 位相关角色，逐个展示意见，而不是只输出一段合并结论。

| 名字 | 职位 |
|---|---|
| Alex | 研究主持人 |
| Sophia | 多头研究员 |
| Marcus | 空头研究员 |
| Quinn | 量化与数据研究员 |
| Maya | 市场状态研究员 |
| Ethan | 交易执行研究员 |
| Riley | 风险研究员 |
| Nora | 新闻与情绪研究员 |
| Felix | 基本面研究员 |

第一轮角色独立调研，随后进行默认 2–3 轮、最多 5 轮的针对性讨论，每个被质询角色必须回应；关键冲突解决或意见收敛时可提前结束。Alex 保留共识、分歧和观点变化，推荐主方案但把最终决定交给用户。支持 `@Marcus`、`@Quinn` 等直接点名，也支持 `@Team`。能真正隔离执行时记录 `isolated`，否则明确记录 `sequential-fallback`，不会把顺序模拟包装成完全独立的多智能体结果。

每名角色按自己的思考协议与来源类型完成调研（详见 Skill 内的 `role-roster.md`），输出使用统一字段，便于横向比较；隔离执行时按 `group-research-protocol.md` 的隔离执行规范创建逐角色独立任务。

Create 确认后会按实际需求划分调研工作（不要求全员参与）；Research 开始前召开研究启动会，综合讨论确定方案与分工，每个被分配角色先出自己的方案，再进入实现。

## 来源真实性

调研不是生成几个看起来合理的链接。每个事实性主张必须：

- 实际打开来源并确认正文支持主张；
- 记录 URL/本地路径、标题、作者或发布机构、发布日期或版本、正文定位和访问日期；
- 优先使用官方规则、原始数据、论文或监管文件；
- 给关键事实寻找独立交叉来源；
- 对无法打开、不支持主张或只有搜索摘要的材料标记 `unverified`；
- 对可信来源冲突标记 `disputed`，不按角色立场挑选。

数据证据还要记录提供方、市场、标的、时间范围、抓取时间、当时可见性和可复现快照 ID。

Evidence Ledger 使用 `verified-primary`、`corroborated`、`single-source`、`disputed`、`unverified` 五种状态。`unverified` 和未解决的 `disputed` 不得支持推荐或阶段晋升。标准库验证器检查账本结构、状态语义、来源独立性和追加性；它不会假装能替代人工/模型对网页正文真实性的核验。

## 收益与过拟合约束

- 使用滚动 Walk-forward 的训练、验证和锁定测试，不用单段连续回测同时选参和报告。
- 跨分区未来标签执行 purge，相邻折使用不短于最大观察窗的 embargo。
- 先研究原始信号是否具有预测信息，再研究状态、退出、仓位和组合资金。
- 严格区分信号远期收益、实际逐笔交易收益和组合资金收益。
- 波动率归一化远期收益只是跨资产诊断量，必须同时给原始百分比和公式，不能称为完整策略收益。
- “最好的三个组合”必须报告选择折、验证折、锁定折和组合资金曲线；未运行组合模拟时明确写“完整策略收益：不可用”。
- 结果后新增规则全部进入 SR Experiment，原 Candidate/Champion 不原地修改。
- 每条规则回答边际收益、交易损失、过滤样本、状态依赖和稳定性五个问题。
- 冻结压力至少覆盖费用 +50%、滑点 2 倍、延迟一根 K、参数扰动、删除最佳五笔、起始日期、年度/币种和蒙特卡洛。

## 安装

每个 Skill 都是自包含的 `SKILL.md` 目录；安装器只复制 `skills/` 下的四个目录，不把维护用的 `shared/` 带入 Agent 运行时。需要 Node.js 18+。

从 npm 安装到当前用户的 Codex：

```bash
npx --yes strategy-research-skills install --agent codex
```

从 GitHub 直接安装（无需先 clone）：

```bash
npx --yes github:Phlosy/Strategy-Research-Skills install --agent codex
```

通过 `--agent` 和 `--scope` 选择常见 Agent 的目录：

| Agent | 用户级默认目录 | 项目级目录 |
|---|---|---|
| `codex` / `openai` | `~/.codex/skills`（尊重 `$CODEX_HOME`） | `.codex/skills` |
| `claude` / `claude-code` | `~/.claude/skills` | `.claude/skills` |
| `cursor` | `~/.cursor/skills` | `.cursor/skills` |
| `gemini` / `gemini-cli` | `~/.gemini/skills` | `.gemini/skills` |
| `generic` | `~/.agents/skills`（尊重 `$AGENT_SKILLS_HOME`） | `.agents/skills` |

例如安装到当前项目的 Claude Code，或只安装一个入口：

```bash
npx --yes strategy-research-skills install --agent claude --scope project
npx --yes strategy-research-skills install --agent codex --skill sr-create
```

其他遵循 `SKILL.md` 目录约定的 Agent，使用显式目标目录：

```bash
npx --yes strategy-research-skills install --target /path/to/agent/skills
```

安装器默认不覆盖已有目录；升级时显式使用 `--force`。可用 `targets --scope user|project` 查看路径，或用 `--dry-run` 预览变更。安装完成后刷新 Agent 会话，然后可以这样使用：

```text
使用 $sr-create 研究一个 ETH 1 小时 RSI 底背离策略，先让不同角色各自给意见。
使用 $sr-research 从已确认 Brief 预注册并实现初始走步回测。
使用 $sr-experiment 判断当前止损是否过紧，不要修改 Champion。
使用 $sr-freeze 对锁定 Candidate 执行独立压力测试。
```

发布者更新版本后可执行 `npm publish`；GitHub 安装始终读取仓库默认分支的 `package.json` 和 `skills/`，npm 安装则读取已发布版本。建议发布前运行下方完整验证，并使用 Git tag 对齐 npm 版本。

## 流程覆盖与边界

当前流程完整覆盖策略研究闭环：想法澄清、来源核验、多角色质询、预注册、原始信号门禁、状态/退出/组合分层、隔离增量实验、独立冻结，以及 `stopped`、`no_edge`、`rejected` 和 `insufficient_evidence` 分支。每次交接保留 `strategy_id`、父工件 SHA-256、Evidence ID、探索标签和语言偏好。

以下内容明确不在本项目覆盖范围内：交易所写操作、部署、实盘/纸面交易执行、运行监控、告警、密钥管理和灾备。Frozen Release 是不可变研究版本，不是生产上线许可；若需要这些能力，应另建经过运维和风险审批的部署/监控流程。

## 迁移

旧版本的四个公开目录已经由 SR 生命周期入口取代。升级前如果曾创建旧符号链接，请从个人 Skill 目录删除那些旧链接，再安装 `sr-*`。旧 `strategy-research/v1` 研究工件仍可在 SR Research 中只读导入；系统会记录原路径和 SHA-256，不会覆盖旧文件。

## 项目结构

```text
.
├── shared/                  # 公共规范源
├── scripts/                 # 同步与整套验证
├── tests/                   # 契约、交接与前向测试用例
├── Docs/                    # 生成文档输出根（按 sr-* 分目录）
└── skills/
    ├── sr-create/
    ├── sr-research/
    ├── sr-experiment/
    └── sr-freeze/
```

`shared/` 是维护时的规范源；`python scripts/sync_shared_resources.py` 将其复制进每个可独立安装的 Skill。不要手工修改生成副本。

## 验证

```bash
python scripts/sync_shared_resources.py --check
python -m unittest discover -s tests -p 'test_*.py'
npm test
python scripts/validate_suite.py
```

整套验证会检查共享资源漂移、Evidence Ledger 负例、预注册/报告门禁正反例、交接完整性正反例、阶段模板、生命周期交接、四个 Skill 的元数据和 Skill Creator 结构。人工行为前向测试见 `tests/forward-test-cases.md`。
