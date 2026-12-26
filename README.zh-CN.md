# funding-odds-radar

[English README](README.md)

**币安 USDT 交易对的资金费率定位 + 支撑/压力赔率几何工具——只用公开数据、无需 API key、零依赖。**

很多工具只甩一个原始费率数字，比如 `+0.0097%`，剩下的靠你自己猜。但币安 U 本位永续合约每 8 小时结算一次，**默认费率就是 +0.0100%**——所以 `+0.0097%` 不是"多头在付费、看空"，而是几乎完全中性。拿零轴而不是基准来读费率，是币圈行情解读里最常见的错误之一。

本工具把这个基准写死进分档逻辑，并组合：

- **资金费率五档判读**：相对 +0.0100%/8h 基准，分为中性 / 低于基准 / 空头付费 / 空头拥挤 / 多头过热。
- **支撑与压力**：1 小时 K 线摆动高低点聚类（0.6% 内合并为一个价位），含下一支撑与破位等距投影。
- **赔率几何**：到支撑与到压力的距离比，多头与空头两个方向都给。
- **持仓量 OI**：当前值 + 24 小时变化。
- **EMA20 / EMA60（1h）** 趋势背景。
- **透明的 setup 评分（0–100）**：位置、赔率、费率拥挤度、OI 变化、趋势五项，永远附完整分项拆解，不做黑箱。
- **全市场筛选**：24h 成交额 ≥ 3000 万美元、振幅 > 6% 的 USDT 交易对，自动排除稳定币与杠杆代币。

全部只读币安**公开**接口。不支持 API key、不碰账户、不能下单——这是刻意的设计。

## 安装

需要 Python 3.10+：

```bash
git clone https://github.com/vfwbkbsob6bti-ai/funding-odds-radar.git
cd funding-odds-radar
pip install .
```

不安装也能跑：

```bash
PYTHONPATH=src python -m funding_odds_radar BTCUSDT
```

## 用法

```bash
funding-odds-radar BTCUSDT                    # 单币，JSON 输出
funding-odds-radar BTCUSDT --format markdown  # 单币，Markdown 输出
funding-odds-radar --screen --limit 10        # 扫市场
funding-odds-radar --screen --max-change 12 --format markdown
```

输出示例见 [`examples/`](examples/)（真实接口实测抓取，数字随行情变化）。

## 费率分档（每 8 小时）

| 费率 | 档位 | 解读 |
| --- | --- | --- |
| `> +0.0300%` | 多头过热 | 多头付高溢价、拥挤 |
| `+0.0050% … +0.0300%` | 中性 | 在 +0.0100% 基准附近 |
| `0 … +0.0050%` | 低于基准 | 偏防守，空头还没开始付费 |
| `-0.0200% … 0` | 空头付费 | 空头补贴多头 |
| `≤ -0.0200%` | 空头拥挤 | 轧空风险升高 |

数据拿不到时一律置 `null` 并在 `notes` 里说明，绝不编造。部分地区币安接口受限时，合约侧数据会标记不可用，现货侧分析照常返回。

## 开发

```bash
pip install -e ".[dev]"
python -m pytest -q   # 全离线测试：纯函数 + 假 fetch
```

## 免责声明

本工具仅供信息与研究使用，**不构成任何投资建议**，不是交易信号。加密货币衍生品风险极高；费率与支撑位描述的是过去，不是未来。请自行研究判断。

## 许可证

[MIT](LICENSE)
