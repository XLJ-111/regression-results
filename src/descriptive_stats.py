# -*- coding: utf-8 -*-
"""上市公司面板数据 · 描述性统计与可视化

输入：D:/cxdownload/上市公司 控制变量_剔除金融剔除ST或PT已缩尾(2).dta
输出：描述性统计报告.html / 描述性统计.xlsx / figs/*.png
"""
import sys
import os
import io
import base64

sys.stdout.reconfigure(encoding="utf-8")

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.font_manager as fm
import pyreadstat

BASE = r"C:/Users/20928/WorkBuddy/2026-11-13-16-40-46"
DATA = r"D:/cxdownload/上市公司 控制变量_剔除金融剔除ST或PT已缩尾(2).dta"
FIG = os.path.join(BASE, "figs")
os.makedirs(FIG, exist_ok=True)

# ---------- 字体与绘图风格 ----------
for _f in ["Microsoft YaHei", "SimHei", "DengXian", "SimSun"]:
    if any(_f.lower() in x.name.lower() for x in fm.fontManager.ttflist):
        matplotlib.rcParams["font.sans-serif"] = [_f]
        break
matplotlib.rcParams["axes.unicode_minus"] = False
matplotlib.rcParams["figure.dpi"] = 130
matplotlib.rcParams["savefig.dpi"] = 130
matplotlib.rcParams["savefig.bbox"] = "tight"
matplotlib.rcParams["axes.edgecolor"] = "#c9d1d9"
matplotlib.rcParams["axes.linewidth"] = 0.8
matplotlib.rcParams["text.color"] = "#1f2328"
matplotlib.rcParams["axes.labelcolor"] = "#1f2328"
matplotlib.rcParams["xtick.color"] = "#5f6e7a"
matplotlib.rcParams["ytick.color"] = "#5f6e7a"

BLUE, BLUE_L = "#185FA5", "#B5D4F4"
TEAL, TEAL_L = "#0F6E56", "#9FE1CB"
AMBER, AMBER_L = "#BA7517", "#FAC775"
GRAY, GRID = "#5f6e7a", "#e8edf3"


def style_ax(ax, grid_axis="y"):
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.grid(axis=grid_axis, color=GRID, linewidth=0.7, zorder=0)
    ax.set_axisbelow(True)


def kde(x, grid=220):
    x = np.asarray(x, dtype=float)
    x = x[np.isfinite(x)]
    n = len(x)
    if n < 20:
        return None, None
    s = x.std(ddof=1)
    if s == 0:
        return None, None
    iqr = np.subtract(*np.percentile(x, [75, 25]))
    scale = min(s, iqr / 1.34) if iqr > 0 else s
    h = 0.9 * scale * n ** (-0.2)
    g = np.linspace(x.min(), x.max(), grid)
    dens = np.zeros(grid)
    for i in range(0, n, 4000):
        xx = x[i:i + 4000]
        dens += np.exp(-0.5 * ((g[:, None] - xx[None, :]) / h) ** 2).sum(axis=1)
    dens /= (n * h * np.sqrt(2 * np.pi))
    return g, dens


# ---------- 变量定义 ----------
Y_VARS = [
    ("AgC1_1", "第一类代理成本 · 管理费用率"),
    ("AgC1_2", "第一类代理成本 · 经营费用率"),
    ("AgC1_3", "第一类代理成本 · 总资产周转率"),
    ("AgC2", "第二类代理成本 · 大股东资金占用"),
]
CTRL_VARS = [
    ("Size", "公司规模（ln 总资产）"),
    ("Lev", "资产负债率"),
    ("ROA", "总资产净利润率"),
    ("ROE", "净资产收益率"),
    ("Growth", "营业收入增长率"),
    ("Cashflow", "现金流比率"),
    ("ATO", "总资产周转率"),
    ("INV", "存货占比"),
    ("FIXED", "固定资产占比"),
    ("TobinQ", "托宾 Q 值"),
    ("Board", "董事会规模（ln 董事人数）"),
    ("Indep", "独立董事占比（%）"),
    ("Dual", "两职合一"),
    ("Top1", "第一大股东持股比例"),
    ("Balance1", "股权制衡度"),
    ("SOE", "产权性质（国有=1）"),
    ("ListAge", "上市年限（ln）"),
    ("FirmAge", "成立年限（ln）"),
    ("INST", "机构投资者持股比例"),
    ("Mshare", "管理层持股比例（%）"),
    ("Big4", "是否四大审计"),
    ("Loss", "是否亏损"),
]
CORE = Y_VARS + CTRL_VARS
CORR_VARS = ["AgC1_1", "AgC1_2", "AgC1_3", "AgC2", "Size", "Lev", "ROA",
             "Growth", "Cashflow", "Top1", "Balance1", "SOE", "INST",
             "Mshare", "Board", "TobinQ"]

print("读取数据 ...")
df, meta = pyreadstat.read_dta(DATA, apply_value_formats=False)
labels = dict(zip(meta.column_names, meta.column_labels))
N, K = df.shape
per_year = df.groupby("year").agg(观测数=("stkcd", "size"), 公司数=("stkcd", "nunique"))
y0, y1 = int(df["year"].min()), int(df["year"].max())
n_firm = df["stkcd"].nunique()
print(f"  {N:,} 行 × {K} 列 | {n_firm} 家公司 | {y0}-{y1}")

fin = df[df["行业代码"].astype(str).str.upper().str.startswith("J")]
st_val = df["是否发生ST或ST或PT"].dropna().unique().tolist()[:3]
print("  金融业样本:", len(fin), "| ST 标记取值:", st_val)

# ---------- 描述统计 ----------
def fmt(v, mean_ref=None):
    if pd.isna(v):
        return "—"
    ref = abs(mean_ref) if mean_ref is not None else abs(v)
    if ref >= 1000:
        return f"{v:,.0f}"
    if ref >= 100:
        return f"{v:,.2f}"
    if ref >= 1:
        return f"{v:,.3f}"
    return f"{v:,.4f}"


def desc_table(cols):
    rows, raw = [], []
    for c, name in cols:
        s = df[c].dropna()
        rec = dict(变量=c, 含义=name, N=len(s), 均值=s.mean(), 标准差=s.std(),
                   最小值=s.min(), P25=s.quantile(.25), 中位数=s.median(),
                   P75=s.quantile(.75), 最大值=s.max(),
                   缺失率=round(float(df[c].isna().mean() * 100), 2))
        rows.append(rec)
        raw.append(rec)
    return rows, pd.DataFrame(raw)


core_rows, core_df = desc_table(CORE)
print("\n核心变量描述性统计已计算：", len(core_rows), "个变量")

num_cols = [c for c in df.select_dtypes(include="number").columns
            if c not in ("stkcd", "year")]
all_rows, all_df = desc_table([(c, labels.get(c) or c) for c in num_cols])

# 相关系数
corr = df[CORR_VARS].corr(method="pearson")

# 分年度均值
trend_vars = ["Lev", "ROA", "AgC1_1", "TobinQ"]
trend = df.groupby("year")[trend_vars].mean()

# ---------- 图 1 年份分布 ----------
fig, ax = plt.subplots(figsize=(7.6, 3.6))
ax.bar(per_year.index, per_year["观测数"], color=BLUE_L, edgecolor=BLUE,
       linewidth=0.6, width=0.68, label="观测数", zorder=3)
ax.set_ylabel("观测数（条）")
ax.set_xlabel("年份")
style_ax(ax)
ax2 = ax.twinx()
ax2.plot(per_year.index, per_year["公司数"], color=TEAL, linewidth=1.6,
         marker="o", markersize=3.4, label="公司数", zorder=4)
ax2.set_ylabel("公司数（家）", color=TEAL)
ax2.tick_params(axis="y", colors=TEAL)
for s in ("top",):
    ax2.spines[s].set_visible(False)
ax2.spines["right"].set_color("#c9d1d9")
ax.set_title("样本的年份分布与公司数量", fontsize=11, pad=10, loc="left")
fig.savefig(os.path.join(FIG, "fig1_年份分布.png"))
plt.close(fig)

# ---------- 图 2 被解释变量分布 ----------
fig, axes = plt.subplots(2, 2, figsize=(8.4, 5.6))
for ax, (c, name) in zip(axes.ravel(), Y_VARS):
    s = df[c].dropna()
    lo, hi = s.quantile(.005), s.quantile(.995)
    sv = s[(s >= lo) & (s <= hi)]
    ax.hist(sv, bins=60, density=True, color=BLUE_L, edgecolor=BLUE,
            linewidth=0.35, zorder=2)
    g, d = kde(sv)
    if g is not None:
        ax.plot(g, d, color=AMBER, linewidth=1.5, zorder=3)
    ax.axvline(s.mean(), color=TEAL, linewidth=1.1, linestyle="--", zorder=4)
    ax.set_title(f"{c}  {name.split('·')[-1].strip()}", fontsize=9.5, pad=6, loc="left")
    ax.set_yticks([])
    style_ax(ax)
fig.suptitle("被解释变量分布（直方图 + 核密度，已截去两端 0.5%）", fontsize=11, x=0.01, ha="left")
fig.tight_layout(rect=[0, 0, 1, 0.95])
fig.savefig(os.path.join(FIG, "fig2_被解释变量分布.png"))
plt.close(fig)

# ---------- 图 3 控制变量分布 ----------
show = ["Size", "Lev", "ROA", "Growth", "Cashflow", "ATO",
        "INV", "FIXED", "TobinQ", "Top1", "INST", "Board"]
fig, axes = plt.subplots(3, 4, figsize=(10.4, 6.6))
for ax, c in zip(axes.ravel(), show):
    s = df[c].dropna()
    if s.nunique() <= 25:
        vc = s.value_counts().sort_index()
        w = float(np.diff(vc.index).min()) * 0.72 if len(vc) > 1 else 0.4
        ax.bar(vc.index, vc.values / vc.values.sum(), width=w,
               color=TEAL_L, edgecolor=TEAL, linewidth=0.5, zorder=2)
    else:
        lo, hi = s.quantile(.005), s.quantile(.995)
        sv = s[(s >= lo) & (s <= hi)]
        ax.hist(sv, bins=45, density=True, color=TEAL_L, edgecolor=TEAL,
                linewidth=0.32, zorder=2)
        g, d = kde(sv)
        if g is not None:
            ax.plot(g, d, color=BLUE, linewidth=1.3, zorder=3)
    ax.set_title(c, fontsize=9, pad=5)
    ax.set_yticks([])
    ax.tick_params(labelsize=7.5)
    style_ax(ax)
fig.suptitle("主要控制变量分布（截去两端 0.5%）", fontsize=11, x=0.01, ha="left")
fig.tight_layout(rect=[0, 0, 1, 0.95])
fig.savefig(os.path.join(FIG, "fig3_控制变量分布.png"))
plt.close(fig)

# ---------- 图 4 相关系数热力图 ----------
fig, ax = plt.subplots(figsize=(7.4, 6.2))
m = corr.values
im = ax.imshow(m, cmap="RdBu_r", vmin=-1, vmax=1)
ax.set_xticks(range(len(CORR_VARS)))
ax.set_yticks(range(len(CORR_VARS)))
ax.set_xticklabels(CORR_VARS, rotation=45, ha="right", fontsize=7.6)
ax.set_yticklabels(CORR_VARS, fontsize=7.6)
for i in range(len(CORR_VARS)):
    for j in range(len(CORR_VARS)):
        v = m[i, j]
        ax.text(j, i, f"{v:.2f}", ha="center", va="center", fontsize=6.2,
                color="white" if abs(v) > 0.62 else "#1f2328")
ax.set_title("核心变量 Pearson 相关系数", fontsize=11, pad=10, loc="left")
ax.set_xticks(np.arange(-.5, len(CORR_VARS), 1), minor=True)
ax.set_yticks(np.arange(-.5, len(CORR_VARS), 1), minor=True)
ax.grid(which="minor", color="white", linewidth=0.8)
ax.tick_params(which="minor", length=0)
cb = fig.colorbar(im, ax=ax, fraction=0.045, pad=0.02)
cb.ax.tick_params(labelsize=7.5)
fig.savefig(os.path.join(FIG, "fig4_相关系数.png"))
plt.close(fig)

# ---------- 图 5 缺失率 ----------
miss = (df[num_cols].isna().mean() * 100).sort_values(ascending=True)
miss = miss[miss > 0]
fig, ax = plt.subplots(figsize=(7.2, max(2.4, 0.28 * len(miss) + 1.2)))
colors = [AMBER if v > 5 else BLUE_L for v in miss.values]
ax.barh(miss.index, miss.values, color=colors, edgecolor=[AMBER if v > 5 else BLUE for v in miss.values],
        linewidth=0.5, height=0.66)
for y, v in enumerate(miss.values):
    ax.text(v + 0.08, y, f"{v:.2f}%", va="center", fontsize=7.4, color=GRAY)
ax.set_xlabel("缺失率（%）")
ax.tick_params(labelsize=8)
style_ax(ax, grid_axis="x")
ax.set_title("各变量缺失率（仅列出存在缺失的变量）", fontsize=11, pad=10, loc="left")
fig.savefig(os.path.join(FIG, "fig5_缺失率.png"))
plt.close(fig)

# ---------- 图 6 分年度均值趋势 ----------
fig, axes = plt.subplots(2, 2, figsize=(8.4, 5.2))
titles = {"Lev": "资产负债率", "ROA": "总资产净利润率",
          "AgC1_1": "第一类代理成本（管理费用率）", "TobinQ": "托宾 Q 值"}
for ax, c in zip(axes.ravel(), trend_vars):
    s = trend[c].dropna()
    ax.plot(s.index, s.values, color=BLUE, linewidth=1.7, marker="o", markersize=2.8)
    ax.fill_between(s.index, s.values, s.min() * 0.98, color=BLUE_L, alpha=0.45, zorder=1)
    ax.set_title(titles[c], fontsize=9.5, pad=6, loc="left")
    ax.tick_params(labelsize=7.5)
    style_ax(ax)
fig.suptitle("主要变量的年度均值走势", fontsize=11, x=0.01, ha="left")
fig.tight_layout(rect=[0, 0, 1, 0.94])
fig.savefig(os.path.join(FIG, "fig6_年度趋势.png"))
plt.close(fig)
print("图表已生成：6 张")

# ---------- Excel ----------
xlsx = os.path.join(BASE, "描述性统计.xlsx")
with pd.ExcelWriter(xlsx, engine="openpyxl") as w:
    core_df.to_excel(w, sheet_name="核心变量", index=False)
    all_df.to_excel(w, sheet_name="全部数值变量", index=False)
    corr.round(4).to_excel(w, sheet_name="相关系数")
    trend.round(4).to_excel(w, sheet_name="分年度均值")
    per_year.to_excel(w, sheet_name="样本结构")
print("Excel 已导出:", xlsx)


# ---------- HTML ----------
def img64(name):
    with open(os.path.join(FIG, name), "rb") as f:
        return base64.b64encode(f.read()).decode()


def table_html(rows, split_after=None):
    cols = ["变量", "含义", "N", "均值", "标准差", "最小值", "P25", "中位数", "P75", "最大值"]
    out = ["<table><thead><tr>" + "".join(f"<th>{c}</th>" for c in cols) + "</tr></thead><tbody>"]
    for i, r in enumerate(rows):
        if split_after is not None and i == split_after:
            out.append(f'<tr class="sep"><td colspan="10">{rows[i]["__group"]}</td></tr>')
        tds = [f'<td class="vl">{r["变量"]}</td>', f'<td class="nm">{r["含义"]}</td>',
               f'<td class="nu">{r["N"]:,}</td>']
        for k in ["均值", "标准差", "最小值", "P25", "中位数", "P75", "最大值"]:
            tds.append(f'<td class="nu">{fmt(r[k], r["均值"])}</td>')
        out.append("<tr>" + "".join(tds) + "</tr>")
        if split_after is not None and i == split_after - 1:
            pass
    out.append("</tbody></table>")
    return "".join(out)


# 分组行：把被解释变量与控制变量分开
y_rows = core_rows[:len(Y_VARS)]
c_rows = core_rows[len(Y_VARS):]

def table_two_groups():
    cols = ["变量", "含义", "N", "均值", "标准差", "最小值", "P25", "中位数", "P75", "最大值"]
    out = ['<table><thead><tr>' + "".join(f"<th>{c}</th>" for c in cols) + "</tr></thead><tbody>"]
    out.append('<tr class="sep"><td colspan="10">被解释变量</td></tr>')
    for r in y_rows:
        tds = [f'<td class="vl">{r["变量"]}</td>', f'<td class="nm">{r["含义"]}</td>',
               f'<td class="nu">{r["N"]:,}</td>']
        tds += [f'<td class="nu">{fmt(r[k], r["均值"])}</td>'
                for k in ["均值", "标准差", "最小值", "P25", "中位数", "P75", "最大值"]]
        out.append("<tr>" + "".join(tds) + "</tr>")
    out.append('<tr class="sep"><td colspan="10">控制变量</td></tr>')
    for r in c_rows:
        tds = [f'<td class="vl">{r["变量"]}</td>', f'<td class="nm">{r["含义"]}</td>',
               f'<td class="nu">{r["N"]:,}</td>']
        tds += [f'<td class="nu">{fmt(r[k], r["均值"])}</td>'
                for k in ["均值", "标准差", "最小值", "P25", "中位数", "P75", "最大值"]]
        out.append("<tr>" + "".join(tds) + "</tr>")
    out.append("</tbody></table>")
    return "".join(out)


miss_top = (df[num_cols].isna().mean() * 100).sort_values(ascending=False)
miss_top = miss_top[miss_top > 0].head(12)

corr_html = ['<table class="corr"><thead><tr><th></th>' +
             "".join(f"<th>{c}</th>" for c in CORR_VARS) + "</tr></thead><tbody>"]
for i, c in enumerate(CORR_VARS):
    cells = [f'<td class="vl">{c}</td>']
    for j in range(len(CORR_VARS)):
        v = corr.values[i, j]
        if i == j:
            cells.append('<td class="dg">1</td>')
        else:
            tone = "pos" if v > 0.3 else ("neg" if v < -0.3 else "")
            cells.append(f'<td class="nu {tone}">{v:.2f}</td>')
    corr_html.append("<tr>" + "".join(cells) + "</tr>")
corr_html.append("</tbody></table>")
corr_html = "".join(corr_html)

CSS = """
*{box-sizing:border-box}
body{margin:0;padding:36px 22px 70px;background:#f6f8fb;color:#1f2328;
 font-family:system-ui,"Microsoft YaHei","PingFang SC",sans-serif;line-height:1.72;font-size:14px}
.wrap{max-width:1000px;margin:0 auto}
h1{font-size:25px;font-weight:600;margin:0 0 4px;letter-spacing:-.2px}
.sub{color:#5f6e7a;font-size:13px;margin:0 0 24px}
h2{font-size:17px;font-weight:600;margin:34px 0 12px;padding-left:11px;border-left:3px solid #185FA5}
h3{font-size:14.5px;font-weight:600;margin:20px 0 8px;color:#2c3e50}
p{margin:8px 0}
.cards{display:grid;grid-template-columns:repeat(4,1fr);gap:12px;margin:16px 0 8px}
.card{background:#fff;border:1px solid #e3e8ef;border-radius:12px;padding:14px 16px}
.card .k{color:#5f6e7a;font-size:12px;margin-bottom:2px}
.card .v{font-size:21px;font-weight:600;color:#185FA5;letter-spacing:-.3px}
.card .u{font-size:12px;color:#5f6e7a;font-weight:400;margin-left:3px}
.box{background:#fff;border:1px solid #e3e8ef;border-radius:12px;padding:6px 18px 14px;margin:12px 0;overflow-x:auto}
table{width:100%;border-collapse:collapse;font-size:12.5px;margin:8px 0}
th,td{padding:6px 8px;border-bottom:1px solid #eef1f5;white-space:nowrap}
th{color:#5f6e7a;font-weight:500;background:#fafbfd;border-bottom:1px solid #e3e8ef;font-size:12px;text-align:right}
th:nth-child(1),th:nth-child(2){text-align:left}
td.vl{font-family:Consolas,monospace;color:#0F6E56;font-weight:500;font-size:12px}
td.nm{color:#4a5568;white-space:normal;min-width:190px}
td.nu{text-align:right;font-variant-numeric:tabular-nums;font-family:Consolas,monospace}
tr.sep td{background:#f2f6fb;color:#185FA5;font-weight:500;font-size:12px;padding:7px 8px;border-bottom:1px solid #dbe6f2}
tr:hover td{background:#fbfdff}
table.corr{font-size:11px}
table.corr th{padding:5px 4px;font-size:10.5px}
table.corr td{padding:4px;text-align:center;font-family:Consolas,monospace}
table.corr td.dg{background:#eef1f5;color:#9aa5b1}
td.pos{color:#a32d2d}
td.neg{color:#0f6e56}
img{width:100%;border:1px solid #e3e8ef;border-radius:10px;background:#fff;display:block;margin:6px 0}
.note{background:#faeeda;border:1px solid #f5ddb8;border-radius:10px;padding:12px 16px;font-size:12.5px;color:#633806;margin:14px 0}
.note b{color:#854f0b}
ul{margin:6px 0;padding-left:20px}
li{margin:4px 0;font-size:13px;color:#3c4858}
code{background:#f0f3f7;padding:1px 5px;border-radius:4px;font-family:Consolas,monospace;font-size:12px;color:#185FA5}
.foot{margin-top:36px;padding-top:14px;border-top:1px solid #e3e8ef;color:#8996a4;font-size:12px}
@media(max-width:720px){.cards{grid-template-columns:repeat(2,1fr)}}
"""

HTML = f"""<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>描述性统计报告 · 上市公司面板数据</title>
<style>{CSS}</style></head><body><div class="wrap">

<h1>描述性统计报告</h1>
<p class="sub">上市公司控制变量面板 · {y0}–{y1} 年 · 已剔除金融业与 ST/PT · 连续变量已缩尾</p>

<div class="cards">
  <div class="card"><div class="k">观测数</div><div class="v">{N:,}<span class="u">条</span></div></div>
  <div class="card"><div class="k">公司数</div><div class="v">{n_firm:,}<span class="u">家</span></div></div>
  <div class="card"><div class="k">字段数</div><div class="v">{K}<span class="u">个</span></div></div>
  <div class="card"><div class="k">平均年份跨度</div><div class="v">{len(per_year)}<span class="u">年</span></div></div>
</div>

<div class="note">
<b>口径提示：</b>Board、ListAge、FirmAge、Cap1、Pay 已是自然对数值；Indep、Mshare 为百分数（0–100）；
AgC1_1 与 Mfee 数值完全一致，AgC2 与 Occupy 数值完全一致，属同一指标的两种命名，回归时勿重复放入。
本文件「是否发生 ST 或 ST 或 PT」列仅有一个取值（{("、".join(map(str, st_val))) }），说明 ST/PT 样本已剔除。
</div>

<h2>一、核心变量描述性统计</h2>
<div class="box">
{table_two_groups()}
</div>
<p class="sub" style="margin-top:6px">注：N 为有效观测数；标准差为样本标准差（ddof=1）；P25/P75 为四分位数。</p>

<h2>二、样本的年份结构</h2>
<img src="data:image/png;base64,{img64('fig1_年份分布.png')}" alt="年份分布">
<p class="sub">柱形为当年观测数，折线为当年上市公司数量。样本自 {y0} 年起逐步扩容，2010 年后趋于稳定。</p>

<h2>三、被解释变量的分布形态</h2>
<img src="data:image/png;base64,{img64('fig2_被解释变量分布.png')}" alt="被解释变量分布">
<p class="sub">直方图叠加高斯核密度曲线，虚线为均值。为避免极端值压缩横轴，绘图时截去了两端各 0.5% 的观测（统计表仍基于全样本）。</p>

<h2>四、主要控制变量的分布</h2>
<img src="data:image/png;base64,{img64('fig3_控制变量分布.png')}" alt="控制变量分布">
<p class="sub">Size、Board 等已取对数的变量接近对称；Lev、INV、FIXED、Top1 呈右偏，符合财务比率的典型形态。</p>

<h2>五、相关系数矩阵</h2>
<img src="data:image/png;base64,{img64('fig4_相关系数.png')}" alt="相关系数热力图">
<div class="box" style="overflow-x:auto">
{corr_html}
</div>
<p class="sub">红色表示正相关（&gt;0.30），绿色表示负相关（&lt;−0.30）。AgC1_1 与 AgC1_2 同属第一类代理成本，相关系数较高属预期之内；若同时作为解释变量需注意共线性。</p>

<h2>六、缺失情况</h2>
<img src="data:image/png;base64,{img64('fig5_缺失率.png')}" alt="缺失率">
<p class="sub">整体缺失率很低，最高的 AgC1_3（总资产周转率口径）为 {float(df['AgC1_3'].isna().mean()*100):.2f}%，其次 Pay 为 {float(df['Pay'].isna().mean()*100):.2f}%。回归时按变量逐一删除缺失即可，无需插补。</p>

<h2>七、关键变量的年度走势</h2>
<img src="data:image/png;base64,{img64('fig6_年度趋势.png')}" alt="年度趋势">
<p class="sub">用于判断是否存在明显的时间趋势，若存在应在回归中加入年份固定效应。</p>

<h2>八、复现方式</h2>
<ul>
<li>统计与绘图脚本：<code>descriptive_stats.py</code>（本报告即由该脚本一次生成）</li>
<li>回归模型代码：<code>regression_python.py</code>（statsmodels + linearmodels 双向固定效应）</li>
<li>Stata 代码：<code>regression_stata.do</code>（含 reghdfe 与 esttab 出表）</li>
<li>明细数据：<code>描述性统计.xlsx</code>（5 个工作表：核心变量 / 全部数值变量 / 相关系数 / 分年度均值 / 样本结构）</li>
</ul>

<p class="foot">数据源：{os.path.basename(DATA)} · 报告生成时间 {pd.Timestamp.now():%Y-%m-%d %H:%M}</p>
</div></body></html>"""

out_html = os.path.join(BASE, "描述性统计报告.html")
with open(out_html, "w", encoding="utf-8") as f:
    f.write(HTML)
print("HTML 已生成:", out_html)
print("\n核心变量前 5 行预览:")
print(core_df.head(5)[["变量", "N", "均值", "标准差", "最小值", "最大值"]].to_string(index=False))
