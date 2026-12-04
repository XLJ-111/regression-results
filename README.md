# 中国上市公司面板数据：双向固定效应回归结果

本项目存放一次完整的实证分析成果：基于 2001—2024 年中国 A 股非金融、
非 ST/PT 上市公司面板数据，做描述性统计与双向固定效应（企业 + 年份）回归。

## 数据说明

- 样本：59,241 个公司—年度观测，5,271 家公司，2001—2024 年。
- 已剔除金融业与 ST/PT 公司，连续变量已缩尾处理。
- **原始 `.dta` 数据未包含在本仓库**。数据来自商业数据库，受版权与使用
  协议约束，且含公司层面微观信息，不适合公开。请自行准备数据后按下方
  「复现方法」运行代码。
- 本仓库中的 xlsx 仅含**汇总统计量 / 回归系数**，不含个体观测值。

## 模型设定

被解释变量 `ROA`，核心解释变量 `Lev`（资产负债率），控制变量
`Size`（公司规模）、`Growth`（营收增长率）、`Cashflow`（经营现金流比率）：

```
ROA_it = β1·Lev_it + β2·Size_it + β3·Growth_it + β4·Cashflow_it
         + μ_i (企业固定效应) + λ_t (年份固定效应) + ε_it
```

估计方法：企业 + 年份双向固定效应，标准误按**企业层面聚类**调整。
第 (5) 列把被解释变量换成 `TobinQ` 做稳健性检验。

## 主要结果

主模型（第 4 列）：`Lev` 系数 **-0.1691***，聚类稳健标准误 0.0034，
t = -50.14，N = 59,129，双向去均值 within R² = 0.2837。
含义：控制其他因素与双向固定效应后，资产负债率每上升 10 个百分点，
ROA 平均下降约 1.69 个百分点。四个设定方向一致。

五列 within R² 依次为 0.1414 / 0.1626 / 0.2399 / 0.2837 / 0.1141，
随变量加入单调递增。

> 注：`linearmodels` 在双向固定效应下直接给出的 `rsquared_within`
> 只做了个体去均值，会出现负值；本项目统一改为标准双向去均值口径
> `1 − SSR / TSS`，其中 TSS 由 y 同时扣除个体均值、时间均值并加回总均值得到。

## 文件清单

**最终成果（论文三线表）**
- `双向固定效应回归结果表.html` — 纯三线表，A4 打印样式，可直接另存 PDF
- `双向固定效应回归结果表.xlsx` — 结果表 + 主模型明细 + 描述统计 + 模型设定
- `twfe_regression.py` — Python 实跑脚本
- `twfe_regression.do` — Stata 脚本（`reghdfe` + `esttab`）

**过程与教学材料**
- `描述性统计报告.html` / `描述性统计.xlsx` / `descriptive_stats.py`
- `五变量回归报告.html`（含「怎么读这张表」说明）/ `five_var_analysis.py` / `five_var_regression.do`
- `regression_python.py` / `regression_stata.do` / `回归结果.xlsx`
- `guide-python-stata.html` — 本机 Python 与 Stata 协作方式说明

## 复现方法

Python（本机实测环境：Python 3.13）：

```bash
python -m venv venv
venv/Scripts/python.exe -m pip install -i https://pypi.org/simple \
    pandas numpy pyreadstat matplotlib openpyxl statsmodels linearmodels
venv/Scripts/python.exe twfe_regression.py
```

运行前把脚本开头的 `PATH` 改成本地 `.dta` 路径，把 `Y` / `X` / `CTRL`
改成自己的变量设定即可。

Stata（需先安装外部命令）：

```stata
ssc install reghdfe, replace
ssc install ftools, replace
ssc install estout, replace
do twfe_regression.do
```

## 数据口径提醒

- `AgC1_1` 与 `Mfee`、`AgC2` 与 `Occupy` 是同一指标的两种命名，勿重复入模。
- `Indep`、`Mshare` 为百分数（0–100），`Top1`、`Balance1`、`INST` 为比例（0–1）。
- `Board`、`ListAge`、`FirmAge`、`Cap1`、`Pay` 已取对数，勿重复变换。
- `SOE` 在公司内不随时间变化，双向固定效应下会被完全吸收。
