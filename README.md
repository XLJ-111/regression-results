# 上市公司双向固定效应回归结果与复现代码

基于 2001—2024 年中国 A 股非金融、非 ST/PT 上市公司面板数据，
完成描述性统计与**企业 + 年份双向固定效应**回归，并提供 Python / Stata 两套复现代码。

## 目录结构

```
regression-results/
├── src/          Python 核心代码
│   ├── twfe_regression.py        主模型：双向固定效应（论文三线表）
│   ├── five_var_analysis.py      五变量教学模型与报告生成
│   ├── descriptive_stats.py      描述性统计与图表
│   └── regression_python.py      回归模型代码模板
├── stata/        Stata 复现代码（.do）
├── results/      回归结果表（.xlsx）
├── docs/         HTML 报告（浏览器直接打开）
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

## 主要结果

主模型（第 4 列）：`Lev` 系数 **-0.1691***，聚类稳健标准误 0.0034，
t = -50.14，N = 59,129，双向去均值 within R2 = 0.2837。
含义：控制其他因素后，资产负债率每上升 10 个百分点，ROA 平均下降约 1.69 个百分点。
五列 within R2 = 0.1414 / 0.1626 / 0.2399 / 0.2837 / 0.1141。

> 注：`linearmodels` 在双向固定效应下直接给出的 `rsquared_within` 只做了个体去均值，
> 会出现负值；本项目统一改为标准双向去均值口径 `1 - SSR / TSS(双向去均值)`。

## 数据说明

- 样本 59,241 个公司—年度观测，5,271 家公司，2001—2024 年。
- **原始 `.dta` 未包含在本仓库**：数据来自商业数据库，受版权与使用协议约束，
  且含公司层面微观信息。仓库中的 xlsx 只含汇总统计量与回归系数。
- 口径提醒：`AgC1_1` 与 `Mfee`、`AgC2` 与 `Occupy` 是同一指标的两种命名，勿重复入模；
  `Indep` / `Mshare` 为百分数(0–100)，`Top1` / `Balance1` / `INST` 为比例(0–1)；
  `Board` / `ListAge` / `FirmAge` / `Cap1` / `Pay` 已取对数；`SOE` 在双向 FE 下会被吸收。

## License

木兰宽松许可证，第 2 版（Mulan PSL v2），详见 `LICENSE` 与 `NOTICE.md`。
