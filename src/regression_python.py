# -*- coding: utf-8 -*-
"""上市公司面板数据 · 回归模型模板（Python）

依赖：pandas numpy pyreadstat statsmodels linearmodels openpyxl
运行：python regression_python.py

四个模型递进：
  M1 混合 OLS，仅核心解释变量
  M2 + 控制变量
  M3 + 行业、年度固定效应（哑变量法）
  M4 + 公司、年度双向固定效应（面板内变换，聚类到公司）
"""
import sys
import os

sys.stdout.reconfigure(encoding="utf-8")

import numpy as np
import pandas as pd
import pyreadstat
import statsmodels.api as sm
from linearmodels.panel import PanelOLS

BASE = r"C:/Users/20928/WorkBuddy/2026-11-13-16-40-46"
DATA = r"D:/cxdownload/上市公司 控制变量_剔除金融剔除ST或PT已缩尾(2).dta"
OUT = os.path.join(BASE, "回归结果.xlsx")

# ==================== 1. 变量设定（改这里即可） ====================
DEPVAR = "AgC1_1"          # 被解释变量：第一类代理成本（管理费用率）
CORE_X = "Top1"            # 核心解释变量：第一大股东持股比例（换成你的核心变量）
CONTROLS = [
    "Size", "Lev", "ROA", "Growth", "Cashflow", "ATO", "INV", "FIXED",
    "Board", "Indep", "Dual", "Balance1", "SOE", "ListAge", "FirmAge",
    "INST", "Big4", "Loss",
]
WINSOR = True              # 连续变量是否做 1% / 99% 缩尾
WINSOR_VARS = [DEPVAR, CORE_X] + CONTROLS
# ==================================================================

print("读取数据 ...")
df, meta = pyreadstat.read_dta(DATA, apply_value_formats=False)
df = df.rename(columns={"证券代码": "firmcode", "行业代码": "indcode"})
print(f"  原始样本：{len(df):,} 行")


def winsorize(s, lo=0.01, hi=0.99):
    a, b = s.quantile(lo), s.quantile(hi)
    return s.clip(a, b)


if WINSOR:
    for c in WINSOR_VARS:
        if c in df.columns:
            df[c] = winsorize(df[c])
    print("  已完成 1%/99% 缩尾")

need = [DEPVAR, CORE_X] + CONTROLS
d = df.dropna(subset=need).copy()
print(f"  剔除缺失后：{len(d):,} 行（{len(d) / len(df) * 100:.1f}%）")
print(f"  公司数：{d['firmcode'].nunique()}，年份：{int(d['year'].min())}-{int(d['year'].max())}")

y = d[DEPVAR]
X_base = d[[CORE_X] + CONTROLS]
names = [CORE_X] + CONTROLS
results = {}


def pack(res, name, extra=None, k=len(names) + 1):
    r = {"模型": name, "N": int(res.nobs), "R2": float(res.rsquared)}
    try:
        params = res.params
        bse = res.bse
        pvals = res.pvalues
        for v in [CORE_X] + CONTROLS:
            if v in params.index:
                r[f"b_{v}"] = float(params[v])
                r[f"se_{v}"] = float(bse[v])
                r[f"p_{v}"] = float(pvals[v])
    except Exception:
        pass
    return r


# ---------- M1 仅核心解释变量 ----------
m1 = sm.OLS(y, sm.add_constant(d[[CORE_X]])).fit(cov_type="HC1")
print("\n[M1] 混合 OLS（仅核心变量）")
print(f"  {CORE_X}: {m1.params[CORE_X]:.4f} (se={m1.bse[CORE_X]:.4f}, p={m1.pvalues[CORE_X]:.3f})  N={int(m1.nobs):,}  R2={m1.rsquared:.4f}")

# ---------- M2 加控制变量 ----------
m2 = sm.OLS(y, sm.add_constant(X_base)).fit(cov_type="HC1")
print("\n[M2] 混合 OLS + 控制变量")
print(f"  {CORE_X}: {m2.params[CORE_X]:.4f} (se={m2.bse[CORE_X]:.4f}, p={m2.pvalues[CORE_X]:.3f})  N={int(m2.nobs):,}  R2={m2.rsquared:.4f}")

# ---------- M3 行业 + 年度固定效应 ----------
ind_dum = pd.get_dummies(d["indcode"], prefix="ind", drop_first=True, dtype=float)
year_dum = pd.get_dummies(d["year"], prefix="yr", drop_first=True, dtype=float)
X3 = pd.concat([X_base, ind_dum, year_dum], axis=1)
m3 = sm.OLS(y, sm.add_constant(X3)).fit(cov_type="HC1")
print("\n[M3] 混合 OLS + 行业、年度固定效应")
print(f"  {CORE_X}: {m3.params[CORE_X]:.4f} (se={m3.bse[CORE_X]:.4f}, p={m3.pvalues[CORE_X]:.3f})  N={int(m3.nobs):,}  R2={m3.rsquared:.4f}")

# ---------- M4 公司 + 年度双向固定效应 ----------
# 注意：SOE（产权性质）为时不变量，会被公司固定效应完全吸收，
#       故设置 drop_absorbed=True 自动剔除；如需保留其效应，请改用 M3 或随机效应。
panel = d.set_index(["stkcd", "year"])
X4 = panel[[CORE_X] + CONTROLS]
m4 = PanelOLS(panel[DEPVAR], X4, entity_effects=True, time_effects=True,
              drop_absorbed=True)
r4 = m4.fit(cov_type="clustered", cluster_entity=True)
print("\n[M4] 公司 + 年度双向固定效应（聚类到公司）")
print(f"  {CORE_X}: {r4.params[CORE_X]:.4f} (se={r4.std_errors[CORE_X]:.4f}, p={r4.pvalues[CORE_X]:.3f})")
print(f"  N={int(r4.nobs):,}  within-R2={r4.rsquared_within:.4f}  R2={r4.rsquared:.4f}")

# ---------- 汇总表 ----------
def stars(p):
    return "***" if p < 0.01 else ("**" if p < 0.05 else ("*" if p < 0.1 else ""))


rows = []
for v in [CORE_X] + CONTROLS:
    row = {"变量": v}
    for tag, res, prefix in [("M1", m1, ""), ("M2", m2, ""), ("M3", m3, "")]:
        if v in res.params.index:
            row[f"{tag}_系数"] = f"{res.params[v]:.4f}{stars(res.pvalues[v])}"
            row[f"{tag}_标准误"] = f"({res.bse[v]:.4f})"
        else:
            row[f"{tag}_系数"] = ""
            row[f"{tag}_标准误"] = ""
    if v in r4.params.index:
        row["M4_系数"] = f"{r4.params[v]:.4f}{stars(r4.pvalues[v])}"
        row["M4_标准误"] = f"({r4.std_errors[v]:.4f})"
    else:
        row["M4_系数"] = ""
        row["M4_标准误"] = ""
    rows.append(row)

summary = pd.DataFrame(rows)
fit = pd.DataFrame([
    {"变量": "观测数 N", "M1_系数": f"{int(m1.nobs):,}", "M2_系数": f"{int(m2.nobs):,}",
     "M3_系数": f"{int(m3.nobs):,}", "M4_系数": f"{int(r4.nobs):,}"},
    {"变量": "R²", "M1_系数": f"{m1.rsquared:.4f}", "M2_系数": f"{m2.rsquared:.4f}",
     "M3_系数": f"{m3.rsquared:.4f}", "M4_系数": f"{r4.rsquared:.4f}"},
    {"变量": "控制变量", "M1_系数": "否", "M2_系数": "是", "M3_系数": "是", "M4_系数": "是"},
    {"变量": "行业固定效应", "M1_系数": "否", "M2_系数": "否", "M3_系数": "是", "M4_系数": "—"},
    {"变量": "年度固定效应", "M1_系数": "否", "M2_系数": "否", "M3_系数": "是", "M4_系数": "是"},
    {"变量": "公司固定效应", "M1_系数": "否", "M2_系数": "否", "M3_系数": "否", "M4_系数": "是"},
])
out_tbl = pd.concat([summary, fit], ignore_index=True)

with pd.ExcelWriter(OUT, engine="openpyxl") as w:
    out_tbl.to_excel(w, sheet_name="回归结果", index=False)
print("\n回归汇总表：")
print(out_tbl[["变量", "M1_系数", "M2_系数", "M3_系数", "M4_系数"]].to_string(index=False))
print("\n已导出:", OUT)
print("提示：把 DEPVAR / CORE_X / CONTROLS 换成你的设定即可复用；M4 为论文常用基准模型。")
