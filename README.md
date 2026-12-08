# 上市公司双向固定效应回归结果与复现代码

基于 2001—2024 年中国 A 股非金融、非 ST/PT 上市公司面板数据，
完成描述性统计与**企业 + 年份双向固定效应**回归，并提供 Python / Stata 两套复现代码。

> **在线看表**：[results/回归结果表.md](results/回归结果表.md) 可在 GitHub 网页直接显示表格；本文件下方「主要结果」也内嵌了同一张表。`.xlsx` 是二进制文件，网页上不显示内容，需下载后用 Excel 打开。

## 目录结构

```
regression-results/
├── src/          Python 核心代码
│   ├── twfe_regression.py        主模型：双向固定效应（论文三线表）
│   ├── five_var_analysis.py      五变量教学模型与报告生成
│   ├── descriptive_stats.py      描述性统计与图表
│   └── regression_python.py      回归模型代码模板
├── stata/        Stata 复现代码（.do）
├── results/      回归结果表（.md / .csv / .xlsx）
├── docs/         HTML 报告（需下载后用浏览器打开，网页上显示的是源码）
├── requirements.txt
├── LICENSE       木兰宽松许可证 v2
└── NOTICE.md
```

## 技术栈

Python 3.13 · pandas · numpy · statsmodels · linearmodels · pyreadstat ·
matplotlib · openpyxl；Stata（`reghdfe` / `esttab`）为等价复现。

## 快速开始

```bash
pip install -r requirements.txt
python src/twfe_regression.py
```

运行前把 `src/twfe_regression.py` 开头的 `PATH` 改成本地 `.dta` 路径，
把 `Y` / `X` / `CTRL` 换成自己的变量设定即可。

Stata 版：`ssc install reghdfe ftools estout` 后执行 `stata/twfe_regression.do`。

## 模型设定

```
ROA_it = b1*Lev_it + b2*Size_it + b3*Growth_it + b4*Cashflow_it
         + mu_i(企业固定效应) + lambda_t(年份固定效应) + e_it
```

标准误按**企业层面聚类**调整，第 (5) 列换被解释变量为 `TobinQ` 做稳健性。

## 主要结果（表格可直接在此查看）

| 变量 | (1) | (2) | (3) | (4) | (5) |
|:---|:---:|:---:|:---:|:---:|:---:|
| 被解释变量 | ROA | ROA | ROA | ROA | TobinQ |
| Lev | −0.1535\*\*\*<br>(0.0038) | −0.1744\*\*\*<br>(0.0038) | −0.1776\*\*\*<br>(0.0036) | −0.1691\*\*\*<br>(0.0034) | 0.5030\*\*\*<br>(0.0770) |
| Size | — | 0.0164\*\*\*<br>(0.0009) | 0.0142\*\*\*<br>(0.0008) | 0.0138\*\*\*<br>(0.0008) | −0.5760\*\*\*<br>(0.0238) |
| Growth | — | — | 0.0401\*\*\*<br>(0.0010) | 0.0379\*\*\*<br>(0.0010) | 0.1340\*\*\*<br>(0.0132) |
| Cashflow | — | — | — | 0.1923\*\*\*<br>(0.0063) | 1.1812\*\*\*<br>(0.1023) |
| 控制变量 | 否 | 是 | 是 | 是 | 是 |
| 年份固定效应 | 是 | 是 | 是 | 是 | 是 |
| 企业固定效应 | 是 | 是 | 是 | 是 | 是 |
| 样本量 | 59,234 | 59,234 | 59,129 | 59,129 | 59,133 |
| R² | 0.1414 | 0.1626 | 0.2399 | 0.2837 | 0.1141 |

> **表注**：括号内为**企业层面聚类稳健标准误**；\*\*\* 表示 p<0.01；`—` 表示该列未纳入此变量。<br>五列**均为企业 + 年份双向固定效应**，每列各自剔除缺失值，故样本量略有差异；第 (5) 列换被解释变量为 `TobinQ` 作稳健性检验。<br>需要论文排版的 A4 三线表，请下载 `docs/双向固定效应回归结果表.html` 用浏览器打开，或使用 `results/双向固定效应回归结果表.xlsx`。

主模型（第 4 列）：`Lev` 系数 **−0.1691\*\*\***，聚类稳健标准误 0.0034，
t = -50.14，N = 59,129，双向去均值 within R2 = 0.2837。
含义：控制其他因素后，资产负债率每上升 10 个百分点，ROA 平均下降约 1.69 个百分点。
五列 within R2 = 0.1414 / 0.1626 / 0.2399 / 0.2837 / 0.1141。

> 注：`linearmodels` 在双向固定效应下直接给出的 `rsquared_within` 只做了个体去均值，
> 会出现负值；本项目统一改为标准双向去均值口径 `1 - SSR / TSS(双向去均值)`。

## 数据说明

- 样本 59,241 个公司—年度观测，5,271 家公司，2001—2024 年。
- **原始 `.dta` 未包含在本仓库**：数据来自商业数据库，受版权与使用协议约束，
  且含公司层面微观信息。仓库中的结果文件只含汇总统计量与回归系数，不含原始微观样本。
- 口径提醒：`AgC1_1` 与 `Mfee`、`AgC2` 与 `Occupy` 是同一指标的两种命名，勿重复入模；
  `Indep` / `Mshare` 为百分数(0–100)，`Top1` / `Balance1` / `INST` 为比例(0–1)；
  `Board` / `ListAge` / `FirmAge` / `Cap1` / `Pay` 已取对数；`SOE` 在双向 FE 下会被吸收。

## License

木兰宽松许可证，第 2 版（Mulan PSL v2），详见 `LICENSE` 与 `NOTICE.md`。
