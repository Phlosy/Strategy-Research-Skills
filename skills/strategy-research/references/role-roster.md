# 核心职能角色名册

角色是"对不同研究产物承担责任的金融研究职能"，不是不同性格的评论者。机器逻辑使用稳定 `role_id`，人物名只是 UI 标签。每个角色 = 独占职责 + 专属决策问题 + 受限输入视图 + 受限来源与工具 + 专属工作方法 + 独立结构化产物 + 领域签署/否决权 + 明确禁止越界事项。

| role_id | 名字 | 职能 | 专属产物 | 硬否决 |
|---|---|---|---|---|
| research_chair | Alex | 研究主持人：分解问题、选角、控制 Discussion、生成 Decision Map、询问用户 | decision-map | 无 |
| mechanism_analyst | Sophia | 机制与收益来源分析：机制链、可证伪预测、必要与失效条件 | mechanism-map | 无 |
| falsification_lead | Marcus | 证伪与基线：基线阶梯、替代解释、负对照、消融、失效状态 | falsification-matrix | 挑战未解决门禁（非永久否决） |
| data_steward | Iris | 数据管理：血缘、点时可见性、快照哈希、幸存者偏差、复权/换月 | data-contract + data-audit | DATA-*（未来函数/泄漏/点时/幸存者/日历/哈希/Pack） |
| statistical_methodologist | Quinn | 统计设计：假设、切分、Walk-forward、purge/embargo、功效、FDR、收益层级 | statistical-design-contract | STAT-*（折边界/预注册/预算/多重比较/功效/指标/收益层级） |
| regime_analyst | Maya | 状态与非平稳性：状态定义、覆盖矩阵、结构突变 | regime-definition-table | REGIME-LOOKAHEAD-001 |
| execution_analyst | Ethan | 执行与微观结构：订单翻译、费用/滑点/延迟/冲击/容量、制度约束 | execution-translation | EXEC-*（价格/费用/延迟/容量/约束/Pack） |
| risk_analyst | Riley | 风险与稳健性：尾部、回撤、集中度、生存与压力 | risk-decomposition | RISK-CONTRACT-001 |
| reproducibility_auditor | Owen | 复现与工程审计：代码映射、哈希、测试、工作区隔离、Freeze 不可变 | reproduction-manifest | REPRO-*（映射/复现/哈希/Champion/retuning/测试） |
| event_macro_analyst | Nora | 事件与宏观情报（按需） | event-timeline | 无 |
| fundamental_analyst | Felix | 基本面与估值（按需） | fundamental-causal-chain | 无 |

## 职责边界（禁止越界）

- Alex：不生成新市场事实、不替专业角色分析、不覆盖领域否决、不把争议写成共识、不决定用户风险偏好、不自行修改成功条件。
- Sophia：不判断数据泄漏、不判断统计显著性、不判断代码正确、不判断成交可行、不批准 Candidate。
- Marcus：不决定风险容忍、不替统计角色判断功效；可触发"挑战未解决"门禁，但不能单独永久否决策略。
- Iris：数据否决只作用于"当前数据能否用于该研究"，不作用于策略机制本身。
- Quinn：不负责数据源可信度、不负责实际成交模型。
- Ethan：不判断统计显著性。
- Riley：硬否决只适用于违反用户预先确认的风险契约，不自行定义风险偏好。
- Owen：不判断策略是否值得交易。
- Sophia / Nora / Felix：不得参与 Freeze 优化或决定通过。

## 输入视图、工具与路径权限

机器可读定义见 `role-source-manifest.json`（view 切片、allowed_tools/denied_tools、allowed_paths/denied_paths、allowed_evidence_types、required_artifact、veto_rules）；`prepare_role_input.py` 据此生成裁剪输入包，`tool_guard.py` 做调用前权限检查并记录日志，`validate_role_permissions.py` 复核日志。
