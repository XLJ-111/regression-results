# -*- coding: utf-8 -*-
"""双向固定效应基准回归结果表 —— 严格按用户提供的论文表格（三线表）样式排版

参考图格式要点：
  1. 三线表：只有顶线 / 表头线 / 底线，无竖线、无内部横线
  2. 表标题居中；被解释变量分组表头跨列；列号 (1)…(5)
  3. 系数带星号，下一行括号内为「企业层面聚类的稳健标准误」（不是 t 值）
  4. 未纳入该列的变量用「—」占位
  5. 所有列均控制年份 + 企业固定效应（即全部为双向固定效应）
  6. 底部：控制变量 / 年份固定效应 / 企业固定效应 / 样本量 / R²（组内）
  7. 表注说明显著性水平、括号内内容、R² 含义

五变量模型：ROA = Lev + Size + Growth + Cashflow（1 被解释 + 1 核心解释 + 3 控制）
五列递进（每列各自 dropna，因此样本量不同，与参考图一致）：
  (1) 仅核心解释变量 Lev，无控制变量
  (2) + Size
  (3) + Growth
  (4) + Cashflow  ← 主模型
  (5) 替换被解释变量为 TobinQ，全变量（稳健性）

产出：双向固定效应回归结果表.html / 双向固定效应回归结果表.xlsx
"""
import sys
import os
import hashlib

sys.stdout.reconfigure(encoding="utf-8")

import numpy as np
import pandas as pd
import pyreadstat
from linearmodels.panel import PanelOLS

BASE = r"C:/Users/20928/WorkBuddy/2026-11-13-16-40-46"
DATA = r"D:/人工智能/上市公司 控制变量_剔除金融剔除ST或PT已缩尾.dta"
if not os.path.exists(DATA):
    DATA = r"D:/cxdownload/上市公司 控制变量_剔除金融剔除ST或PT已缩尾(2).dta"

# ---------------- 变量与列设定 ----------------
Y_MAIN, Y_ALT = "ROA", "TobinQ"
X = "Lev"
CTRL = ["Size", "Growth", "Cashflow"]
ROW_VARS = [X] + CTRL
CN = {
    "ROA": "总资产净利润率",
    "TobinQ": "托宾 Q（企业价值）",
    "Lev": "资产负债率",
    "Size": "公司规模",
    "Growth": "营业收入增长率",
    "Cashflow": "现金流比率",
}
# (列号, 被解释变量, 该列解释变量, 控制变量是否=是)
SPECS = [
    ("(1)", Y_MAIN,   [X],                              "否"),
    ("(2)", Y_MAIN,   [X, "Size"],                     "是"),
    ("(3)", Y_MAIN,   [X, "Size", "Growth"],           "是"),
    ("(4)", Y_MAIN,   [X, "Size", "Growth", "Cashflow"], "是"),
    ("(5)", Y_ALT,    [X, "Size", "Growth", "Cashflow"], "是"),
]
# ----------------------------------------------

print("读取数据:", DATA)
with open(DATA, "rb") as f:
    MD5 = hashlib.md5(f.read()).hexdigest()
df, meta = pyreadstat.read_dta(DATA, apply_value_formats=False)
NFIRM = df["stkcd"].nunique()
Y0, Y1 = int(df["year"].min()), int(df["year"].max())
print(f"  {len(df):,} 行 × {df.shape[1]} 列 | {NFIRM:,} 家公司 | {Y0}-{Y1} | md5={MD5}")


def stars(p):
    return "***" if p < 0.01 else ("**" if p < 0.05 else ("*" if p < 0.1 else ""))


def two_way_within_r2(res, y):
    """双向固定效应的组内 R² = 1 - SSR / TSS(双向去均值)

    linearmodels 的 rsquared_within 只做了个体去均值，在同时含
    entity + time effects 时会严重偏小甚至为负，不能用于论文表。
    这里按标准定义：y_dm = y - 个体均值 - 时间均值 + 总均值。
    """
    y_dm = (y - y.groupby(level=0).transform("mean")
              - y.groupby(level=1).transform("mean") + y.mean())
    return 1.0 - float((res.resids ** 2).sum()) / float((y_dm ** 2).sum())


# ---------------- 逐列估计（全部为公司 + 年份双向固定效应） ----------------
results = []
for tag, yvar, xv, ctrl in SPECS:
    d = df.dropna(subset=[yvar] + xv).copy()
    p = d.set_index(["stkcd", "year"])
    mod = PanelOLS(p[yvar], p[xv], entity_effects=True, time_effects=True,
                   drop_absorbed=True)
    r = mod.fit(cov_type="clustered", cluster_entity=True)
    r2 = two_way_within_r2(r, p[yvar])
    results.append({"tag": tag, "yvar": yvar, "xvars": xv, "ctrl": ctrl,
                    "res": r, "n": int(r.nobs), "r2": r2})
    print(f"  {tag} Y={yvar:<8} N={int(r.nobs):,}  within-R2={r2:.4f}  "
          f"{X}={r.params[X]:.4f}{stars(r.pvalues[X])} (se={r.std_errors[X]:.4f})")

MAIN = results[3]["res"]


def pair(rec, v):
    """返回 (系数行单元格, 标准误行单元格)"""
    if v not in rec["xvars"] or v not in rec["res"].params.index:
        return "—", ""
    r = rec["res"]
    b, se, pv = r.params[v], r.std_errors[v], r.pvalues[v]
    return f"{b:.4f}{stars(pv)}", f"({se:.4f})"


# ---------------- 组装表格（HTML 与 Excel 共用） ----------------
table_rows = []          # [变量, (1)…(5)]
for v in ROW_VARS:
    cells = [pair(rec, v) for rec in results]
    table_rows.append([v] + [c[0] for c in cells])
    table_rows.append([""] + [c[1] for c in cells])

table_rows.append(["控制变量"] + [rec["ctrl"] for rec in results])
table_rows.append(["年份固定效应"] + ["是"] * 5)
table_rows.append(["企业固定效应"] + ["是"] * 5)
table_rows.append(["样本量"] + [f"{rec['n']:,}" for rec in results])
table_rows.append(["R²"] + [f"{rec['r2']:.4f}" for rec in results])

# ---------------- HTML：论文三线表 ----------------
CSS = """
*{box-sizing:border-box}
body{margin:0;padding:44px 18px 70px;background:#ffffff;color:#000000;
 font-family:"Times New Roman","SimSun","Songti SC",serif;
 font-size:15px;line-height:1.6}
.wrap{max-width:820px;margin:0 auto}
.cap{text-align:center;font-size:16px;font-weight:700;margin:0 0 16px;
 font-family:"SimSun","Songti SC",serif;letter-spacing:1px}
table{width:100%;border-collapse:collapse;margin:0 auto;
 font-family:"Times New Roman","SimSun",serif;font-size:14.5px;
 font-variant-numeric:tabular-nums}
thead tr.grp th{border-top:1.6px solid #000;border-bottom:none;
 padding:5px 6px 4px;font-weight:400;text-align:center;white-space:nowrap}
thead tr.grp th.blank{border-top:1.6px solid #000}
thead tr.grp span.g{display:inline-block;min-width:52px;padding:0 10px 2px;
 border-bottom:1px solid #000}
thead tr.no th{border-bottom:1.3px solid #000;padding:5px 6px 6px;
 font-weight:400;text-align:center;white-space:nowrap}
thead tr.no th.blank{text-align:left}
tbody td{padding:4px 6px;border:none;text-align:center;white-space:nowrap}
tbody td.lb{text-align:left;padding-left:2px}
tbody tr.coef td.lb{font-weight:400}
tbody tr.se td{padding-top:0;padding-bottom:5px;font-size:14px}
tbody tr.fit td{font-size:14px;padding:3px 6px}
tbody tr.last td{border-bottom:1.6px solid #000;padding-bottom:7px}
.notes{margin:11px 0 0;font-size:12.5px;line-height:1.8;text-align:left;
 font-family:"SimSun","Songti SC",serif;color:#000}
@media print{
 body{padding:0;font-size:12pt}
 @page{size:A4;margin:2.4cm}
}
"""

# 分组表头：ROA 跨 (1)-(4)，TobinQ 在 (5)
head = ("<thead>"
        "<tr class='grp'><th class='blank'></th>"
        "<th colspan='4'><span class='g'>ROA</span></th>"
        "<th><span class='g'>TobinQ</span></th></tr>"
        "<tr class='no'><th class='blank'>变量</th>" +
        "".join(f"<th>{rec['tag']}</th>" for rec in results) +
        "</tr></thead>")

body = ""
for v in ROW_VARS:
    cells = [pair(rec, v) for rec in results]
    body += (f"<tr class='coef'><td class='lb'>{v}</td>" +
             "".join(f"<td>{c[0]}</td>" for c in cells) + "</tr>")
    body += ("<tr class='se'><td class='lb'></td>" +
             "".join(f"<td>{c[1]}</td>" for c in cells) + "</tr>")

fit_rows = [r for r in table_rows if r[0] in
            ("控制变量", "年份固定效应", "企业固定效应", "样本量", "R²")]
for i, row in enumerate(fit_rows):
    cls = "fit last" if i == len(fit_rows) - 1 else "fit"
    body += (f"<tr class='{cls}'><td class='lb'>{row[0]}</td>" +
             "".join(f"<td>{c}</td>" for c in row[1:]) + "</tr>")

b4, p4, se4 = MAIN.params[X], MAIN.pvalues[X], MAIN.std_errors[X]
NOTE = ("注：***、**、* 分别表示在 1%、5%、10% 的水平上显著；括号内为企业层面聚类的"
        "稳健标准误；所有列均控制年份与企业固定效应（双向固定效应模型）；"
        "R² 为双向固定效应模型的组内 R²。")

HTML = f"""<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>表1 双向固定效应基准回归结果</title><style>{CSS}</style></head>
<body><div class="wrap">
<p class="cap">表 1　双向固定效应基准回归结果</p>
<table>{head}<tbody>{body}</tbody></table>
<p class="notes">{NOTE}</p>
</div></body></html>"""

out_html = os.path.join(BASE, "双向固定效应回归结果表.html")
with open(out_html, "w", encoding="utf-8") as f:
    f.write(HTML)
print("HTML 已生成:", out_html)

# ---------------- Excel ----------------
xlsx = os.path.join(BASE, "双向固定效应回归结果表.xlsx")
tbl_df = pd.DataFrame(table_rows, columns=["变量"] + [r["tag"] for r in results])

detail = []
for v in ROW_VARS:
    r = MAIN
    if v in r.params.index:
        detail.append({"变量": v, "中文含义": CN[v], "系数": r.params[v],
                       "聚类稳健标准误": r.std_errors[v], "t 值": r.tstats[v],
                       "p 值": r.pvalues[v], "显著性": stars(r.pvalues[v]) or "不显著",
                       "95%CI 下限": r.params[v] - 1.96 * r.std_errors[v],
                       "95%CI 上限": r.params[v] + 1.96 * r.std_errors[v]})

setup = pd.DataFrame([
    {"项目": "数据路径", "内容": DATA},
    {"项目": "文件 MD5", "内容": MD5},
    {"项目": "公司数", "内容": f"{NFIRM:,}"},
    {"项目": "年份范围", "内容": f"{Y0}-{Y1}"},
    {"项目": "估计方法", "内容": "公司 + 年份双向固定效应（Two-way FE），企业层面聚类稳健标准误"},
    {"项目": "回归方程(4)", "内容": "ROA_it = b1*Lev_it + b2*Size_it + b3*Growth_it + b4*Cashflow_it + u_i + v_t + e_it"},
    {"项目": "被解释变量", "内容": f"列(1)-(4)：{Y_MAIN}（{CN[Y_MAIN]}）；列(5)：{Y_ALT}（{CN[Y_ALT]}）"},
    {"项目": "核心解释变量", "内容": f"{X}（{CN[X]}）"},
    {"项目": "控制变量", "内容": "、".join(CTRL)},
    {"项目": "列递进", "内容": "(1)仅Lev；(2)+Size；(3)+Growth；(4)+Cashflow 主模型；(5)换Y为TobinQ"},
    {"项目": "主模型(4) 结论", "内容": f"{X} 系数 = {b4:.4f}{stars(p4)}，聚类稳健标准误 = {se4:.4f}，t = {MAIN.tstats[X]:.2f}，N = {results[3]['n']:,}，组内 R² = {results[3]['r2']:.4f}"},
])

with pd.ExcelWriter(xlsx, engine="openpyxl") as w:
    tbl_df.to_excel(w, sheet_name="回归结果表", index=False)
    pd.DataFrame(detail).to_excel(w, sheet_name="主模型明细", index=False)
    setup.to_excel(w, sheet_name="模型设定", index=False)
print("Excel 已生成:", xlsx)

print("\n回归结果表（论文三线表内容）：")
print(tbl_df.to_string(index=False))
