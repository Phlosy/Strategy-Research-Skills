# Market Pack 协议

金融品种差异通过 Market Pack 注入角色，不复制角色。

## 结构

```text
market-packs/
├── common/market-pack.yaml       # 公共：OHLCV、时间戳、点时、快照、成本接口、Schema、证据接口
├── equities/market-pack.yaml     # 复权/公司行为/退市/幸存者/财报点时/停牌/涨跌停/借券/日历
├── futures/market-pack.yaml      # 合约/主力/连续合约/换月/基差/保证金/交割/夜盘/乘数/展期
├── options/market-pack.yaml      # 链快照/行权/美式欧式/IV/Greeks/bid-ask/OI/早行权/指派/Pin Risk
├── crypto/market-pack.yaml       # 现货/永续/交割/碎片化/资金费率/标记价/强平/保险基金/24×7/中断/稳定币/链上/供应
├── rates-bonds/market-pack.yaml  # 净价全价/应计利息/收益率/久期凸性/DV01/回购/信用利差/评级/宏观发布
└── fx/market-pack.yaml           # 基础报价货币/Spot Date/隔夜利息/Swap Points/Fixing/时区/OTC/干预
```

每个 Pack 至少包含 `data_contract`、`execution_rules`、`risk_rules`、`research_checklist`、`sources`；由 `load_market_pack.py --market <id>` 合并 common + 具体品种并校验，产物写入项目目录。

## 数据脚本与凭据

- 脚本位于 Skill 的 `scripts/data/`（接口与 stub），用户数据与下载结果写入项目目录。
- Skill 不保存 API Key；凭据从项目配置或环境变量读取。
- 每次获取保存来源、请求参数、时间与哈希；原始数据与标准化数据分开。
- 使用 provider adapter；没有真实适配器时脚本必须明确失败（退出码 2），不得伪造数据。
- 测试使用固定 fixture，不依赖实时网络。

## 数据接口

`discover / fetch_metadata / fetch_raw / normalize / snapshot / validate / point_in_time_check`。

## 角色数据工具权限

- Iris：可获取、标准化和审计数据；
- Quinn：默认只读已审计快照；
- Ethan：可读订单簿、费用与执行数据；
- Riley：只读收益路径与风险工件；
- Sophia：默认不能直接修改数据；
- Alex：不能直接调用数据下载和回测执行工具。
