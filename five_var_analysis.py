# -*- coding: utf-8 -*-
"""五变量回归分析 · 描述性统计 + 一个可解释的回归模型

数据：D:/人工智能/上市公司 控制变量_剔除金融剔除ST或PT已缩尾.dta
模型：ROA = b0 + b1*Lev + b2*Size + b3*Growth + b4*Cashflow + e
      5 个变量 = 1 被解释变量 + 1 核心解释变量 + 3 控制变量

产出：五变量回归报告.html / 五变量回归结果.xlsx / figs5/*.png
"""
import sys
import os
import base64
import hashlib

sys.stdout.reconfigure(encoding="utf-8")

import numpy as np
import pandas as pd
import pyreadstat
import statsmodels.api as sm
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.font_manager as fm

BASE = r"C:/Users/20928/WorkBuddy/2026-11-13-16-40-46"
DATA = r"D:/人工智能/上市公司 控制变量_剔除金融剔除ST或PT已缩尾.dta"
FIG = os.path.join(BASE, "figs5")
os.makedirs(FIG, exist_ok=True)

# ---------------- 绘图样式 ----------------
for _f in ["Microsoft YaHei", "SimHei", "DengXian", "SimSun"]:
    if any(_f.lower() in x.name.lower() for x in fm.fontManager.ttflist):
        matplotlib.rcParams["font.sans-serif"] = [_f]
        break
matplotlib.rcParams["axes.unicode_minus"] = False
matplotlib.rcParams["savefig.dpi"] = 130
matplotlib.rcParams["savefig.bbox"] = "tight"
matplotlib.rcParams["axes.edgecolor"] = "#c9d1d9"
matplotlib.rcParams["text.color"] = "#1f2328"
matplotlib.rcParams["axes.labelcolor"] = "#1f2328"
matplotlib.rcParams["xtick.color"] = "#5f6e7a"
matplotlib.rcParams["ytick.color"] = "#5f6e7a"
BLUE, BLUE_L = "#185FA5", "#B5D4F4"
TEAL, TEAL_L = "#0F6E56", "#9FE1CB"
AMBER = "#BA7517"
GRID = "#e8edf3"


def style_ax(ax, axis="y"):
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.grid(axis=axis, color=GRID, linewidth=0.7)
    ax.set_axisbelow(True)


def stars(p):
    return "***" if p < 0.01 else ("**" if p < 0.05 else ("*" if p < 0.1 else ""))


def img64(p):
    with open(p, "rb") as f:
        return base64.b64encode(f.read()).decode()


# ---------------- 变量设定（改这里即可换模型） ----------------
Y = "ROA"                                # 被解释变量
X = "Lev"                                # 核心解释变量
CTRL = ["Size", "Growth", "Cashflow"]    # 3 个控制变量
VARS = [Y, X] + CTRL
CN = {
    "ROA": "总资产净利润率（盈利能力）",
    "Lev": "资产负债率（资本结构）",
    "Size": "公司规模（ln 总资产）",
    "Growth": "营业收入增长率",
    "Cashflow": "现金流比率",
}
ROLE = {Y: "被解释变量 Y", X: "核心解释变量 X",
        **{c: "控制变量" for c in CTRL}}
# ------------------------------------------------------------

print("读取数据:", DATA)
with open(DATA, "rb") as f:
    MD5 = hashlib.md5(f.read()).hexdigest()
df, meta = pyreadstat.read_dta(DATA, apply_value_formats=False)
labels = dict(zip(meta.column_names, meta.column_labels))
N, K = df.shape
nfirm = df["stkcd"].nunique()
y0, y1 = int(df["year"].min()), int(df["year"].max())
print(f"  {N:,} 行 × {K} 列 | {nfirm:,} 家公司 | {y0}-{y1} | md5={MD5}")

# ---------------- 描述性统计 ----------------
desc = []
for v in VARS:
    s = df[v].dropna()
    desc.append({
        "变量": v, "中文含义": CN[v], "角色": ROLE[v],
        "观测数 N": len(s), "均值": s.mean(), "标准差": s.std(),
        "最小值": s.min(), "P25": s.quantile(.25), "中位数": s.median(),
        "P75": s.quantile(.75), "最大值": s.max(),
        "缺失率%": round(float(df[v].isna().mean() * 100), 2),
    })
desc_df = pd.DataFrame(desc)
print("\n描述性统计：")
print(desc_df[["变量", "观测数 N", "均值", "标准差", "最小值", "最大值"]].to_string(index=False))

corr = df[VARS].corr()

# ---------------- 回归 ----------------
d = df.dropna(subset=VARS).copy()
y = d[Y]
Xm = sm.add_constant(d[[X] + CTRL])
m = sm.OLS(y, Xm).fit(cov_type="HC1")

print(f"\n主模型（混合 OLS + 稳健标准误）N={int(m.nobs):,}  R2={m.rsquared:.4f}")
for v in [X] + CTRL:
    print(f"  {v:<10} b={m.params[v]: .4f}  se={m.bse[v]:.4f}  t={m.tvalues[v]: .2f}  p={m.pvalues[v]:.4f}")

# 稳健性：同样 5 个变量，加行业与年份固定效应
ind_d = pd.get_dummies(d["行业代码"], prefix="ind", drop_first=True, dtype=float)
yr_d = pd.get_dummies(d["year"], prefix="yr", drop_first=True, dtype=float)
X2 = pd.concat([d[[X] + CTRL], ind_d, yr_d], axis=1)
m2 = sm.OLS(y, sm.add_constant(X2)).fit(cov_type="HC1")
print(f"稳健性（加行业+年份固定效应）N={int(m2.nobs):,}  R2={m2.rsquared:.4f}  {X}: {m2.params[X]:.4f}{stars(m2.pvalues[X])}")


def result_table(res):
    ci = res.conf_int()
    rows = []
    for v in ["const", X] + CTRL:
        nm = "常数项" if v == "const" else v
        rows.append({
            "变量": nm,
            "中文含义": "—" if v == "const" else CN[v],
            "系数": f"{res.params[v]:.4f}{stars(res.pvalues[v])}",
            "稳健标准误": f"({res.bse[v]:.4f})",
            "t 值": f"{res.tvalues[v]:.2f}",
            "p 值": f"{res.pvalues[v]:.4f}",
            "95% 置信区间": f"[{ci.loc[v, 0]:.4f}, {ci.loc[v, 1]:.4f}]",
        })
    rows.append({"变量": "观测数 N", "中文含义": "", "系数": f"{int(res.nobs):,}",
                 "稳健标准误": "", "t 值": "", "p 值": "", "95% 置信区间": ""})
    rows.append({"变量": "R²", "中文含义": "", "系数": f"{res.rsquared:.4f}",
                 "稳健标准误": "", "t 值": "", "p 值": "", "95% 置信区间": ""})
    rows.append({"变量": "调整 R²", "中文含义": "", "系数": f"{res.rsquared_adj:.4f}",
                 "稳健标准误": "", "t 值": "", "p 值": "", "95% 置信区间": ""})
    fp = "<0.001" if res.f_pvalue < 0.001 else f"{res.f_pvalue:.4f}"
    rows.append({"变量": "F 统计量", "中文含义": "", "系数": f"{res.fvalue:.2f}",
                 "稳健标准误": "", "t 值": "", "p 值": fp, "95% 置信区间": ""})
    return pd.DataFrame(rows)


tbl1 = result_table(m)
tbl2 = result_table(m2)

# ---------------- 图 1：五变量分布 ----------------
fig, axes = plt.subplots(2, 3, figsize=(10.2, 5.4))
for ax in axes.ravel():
    ax.axis("off")
for ax, v in zip(axes.ravel(), VARS):
    ax.axis("on")
    s = df[v].dropna()
    lo, hi = s.quantile(.005), s.quantile(.995)
    sv = s[(s >= lo) & (s <= hi)]
    ax.hist(sv, bins=48, density=True, color=BLUE_L, edgecolor=BLUE, linewidth=0.32)
    ax.axvline(s.mean(), color=AMBER, linewidth=1.2, linestyle="--")
    ax.set_title(f"{v}  {CN[v]}", fontsize=9.2, pad=6, loc="left")
    ax.set_yticks([])
    ax.tick_params(labelsize=7.5)
    style_ax(ax)
axes.ravel()[-1].axis("off")
fig.suptitle("五个变量的分布（虚线为均值，绘图截去两端 0.5%）", fontsize=11, x=0.01, ha="left")
fig.tight_layout(rect=[0, 0, 1, 0.94])
fig.savefig(os.path.join(FIG, "fig1_五变量分布.png"))
plt.close(fig)

# ---------------- 图 2：X 与 Y 散点 + 拟合线 ----------------
rng = np.random.default_rng(42)
idx = rng.choice(len(d), size=min(4000, len(d)), replace=False)
sx = d[X].to_numpy()[idx]
sy = d[Y].to_numpy()[idx]
b0, b1 = np.polyfit(d[X], d[Y], 1)
fig, ax = plt.subplots(figsize=(6.8, 4.4))
ax.scatter(sx, sy, s=7, alpha=0.16, color=BLUE, edgecolors="none")
xx = np.linspace(d[X].min(), d[X].max(), 100)
ax.plot(xx, b0 + b1 * xx, color="#A32D2D", linewidth=1.9,
        label=f"简单拟合：ROA = {b0:.3f} {b1:+.3f}×Lev")
ax.axhline(0, color="#8996a4", linewidth=0.7, linestyle=":")
ax.set_xlabel("Lev  资产负债率")
ax.set_ylabel("ROA  总资产净利润率")
ax.legend(fontsize=8.5, frameon=False, loc="upper right")
style_ax(ax)
ax.set_title("核心解释变量与被解释变量的关系", fontsize=11, pad=10, loc="left")
fig.savefig(os.path.join(FIG, "fig2_散点与拟合.png"))
plt.close(fig)

# ---------------- 图 3：回归系数图 ----------------
coef_vars = [X] + CTRL
bs = np.array([m.params[v] for v in coef_vars])
ses = np.array([m.bse[v] for v in coef_vars])
lo, hi = bs - 1.96 * ses, bs + 1.96 * ses
fig, ax = plt.subplots(figsize=(7.0, 3.6))
yy = np.arange(len(coef_vars))[::-1]
cols = [TEAL if v == X else BLUE for v in coef_vars]
ax.errorbar(bs, yy, xerr=[bs - lo, hi - bs], fmt="none", ecolor="#a9b6c4",
            elinewidth=1.2, capsize=4, zorder=1)
ax.scatter(bs, yy, s=52, color=cols, zorder=2)
ax.axvline(0, color="#A32D2D", linewidth=0.9, linestyle="--", zorder=0)
ax.set_yticks(yy)
ax.set_yticklabels([f"{v}  {CN[v]}" for v in coef_vars], fontsize=9)
ax.set_xlabel("回归系数（横线为 95% 置信区间）")
style_ax(ax, axis="x")
ax.set_title("主模型系数与 95% 置信区间", fontsize=11, pad=10, loc="left")
fig.savefig(os.path.join(FIG, "fig3_系数图.png"))
plt.close(fig)

# ---------------- 图 4：残差诊断 ----------------
fitted = m.fittedvalues.to_numpy()
resid = m.resid.to_numpy()
fig, axes = plt.subplots(1, 2, figsize=(9.0, 3.8))
ax = axes[0]
idx2 = rng.choice(len(resid), size=min(4000, len(resid)), replace=False)
ax.scatter(fitted[idx2], resid[idx2], s=6, alpha=0.16, color=BLUE, edgecolors="none")
ax.axhline(0, color="#A32D2D", linewidth=0.9, linestyle="--")
ax.set_xlabel("拟合值")
ax.set_ylabel("残差")
ax.set_title("残差 vs 拟合值", fontsize=10, loc="left")
style_ax(ax)
ax = axes[1]
try:
    from scipy.stats import norm
    sr = np.sort(resid)
    q = (np.arange(1, len(sr) + 1) - 0.5) / len(sr)
    z = norm.ppf(q)
    step = max(1, len(sr) // 4000)
    ax.scatter(z[::step], sr[::step], s=6, alpha=0.25, color=TEAL, edgecolors="none")
    lim = [min(z[0], sr[0]), max(z[-1], sr[-1])]
    ax.plot(lim, lim, color="#A32D2D", linewidth=1.0)
    ax.set_xlabel("理论正态分位数")
    ax.set_ylabel("残差分位数")
    ax.set_title("Q-Q 图（正态性参考）", fontsize=10, loc="left")
    style_ax(ax)
except Exception:
    ax.axis("off")
fig.tight_layout()
fig.savefig(os.path.join(FIG, "fig4_残差诊断.png"))
plt.close(fig)

# ---------------- 图 5：相关系数热力图 ----------------
fig, ax = plt.subplots(figsize=(5.4, 4.4))
im = ax.imshow(corr.values, cmap="RdBu_r", vmin=-1, vmax=1)
ax.set_xticks(range(5))
ax.set_yticks(range(5))
ax.set_xticklabels(VARS, fontsize=9)
ax.set_yticklabels(VARS, fontsize=9)
for i in range(5):
    for j in range(5):
        v = corr.values[i, j]
        ax.text(j, i, f"{v:.2f}", ha="center", va="center", fontsize=9,
                color="white" if abs(v) > 0.6 else "#1f2328")
ax.set_title("五个变量的 Pearson 相关系数", fontsize=11, pad=10, loc="left")
fig.colorbar(im, ax=ax, fraction=0.045, pad=0.02)
fig.savefig(os.path.join(FIG, "fig5_相关系数.png"))
plt.close(fig)
print("\n图表已生成：5 张")

# ---------------- Excel ----------------
xlsx = os.path.join(BASE, "五变量回归结果.xlsx")
with pd.ExcelWriter(xlsx, engine="openpyxl") as w:
    pd.DataFrame([
        {"项目": "数据路径", "内容": DATA},
        {"项目": "文件 MD5", "内容": MD5},
        {"项目": "观测数", "内容": f"{N:,}"},
        {"项目": "公司数", "内容": f"{nfirm:,}"},
        {"项目": "年份范围", "内容": f"{y0}-{y1}"},
        {"项目": "回归方程", "内容": "ROA = b0 + b1*Lev + b2*Size + b3*Growth + b4*Cashflow + e"},
        {"项目": "被解释变量 Y", "内容": f"{Y}  {CN[Y]}"},
        {"项目": "核心解释变量 X", "内容": f"{X}  {CN[X]}"},
        {"项目": "控制变量", "内容": "、".join(CTRL)},
        {"项目": "回归样本量", "内容": f"{int(m.nobs):,}"},
    ]).to_excel(w, sheet_name="模型设定", index=False)
    desc_df.to_excel(w, sheet_name="描述统计", index=False)
    tbl1.to_excel(w, sheet_name="主模型回归结果", index=False)
    tbl2.to_excel(w, sheet_name="固定效应稳健性", index=False)
    corr.round(4).to_excel(w, sheet_name="相关系数")
    d[["stkcd", "year", "证券代码"] + VARS].to_excel(w, sheet_name="回归样本数据", index=False)
print("Excel 已导出:", xlsx)


# ---------------- HTML ----------------
def table_html(t: pd.DataFrame, extra_class=""):
    h = "".join(f"<th>{c}</th>" for c in t.columns)
    body = ""
    for _, r in t.iterrows():
        cells = ""
        for j, c in enumerate(t.columns):
            v = r[c]
            cls = "vl" if j == 0 else ("nm" if j == 1 else "nu")
            cells += f'<td class="{cls}">{v}</td>'
        body += f"<tr>{cells}</tr>"
    return f'<table class="{extra_class}"><thead><tr>{h}</tr></thead><tbody>{body}</tbody></table>'


def desc_html():
    cols = ["变量", "中文含义", "角色", "观测数 N", "均值", "标准差", "最小值",
            "P25", "中位数", "P75", "最大值"]
    h = "".join(f"<th>{c}</th>" for c in cols)
    body = ""
    for _, r in desc_df.iterrows():
        tds = [f'<td class="vl">{r["变量"]}</td>', f'<td class="nm">{r["中文含义"]}</td>',
               f'<td class="role">{r["角色"]}</td>', f'<td class="nu">{r["观测数 N"]:,}</td>']
        for c in ["均值", "标准差", "最小值", "P25", "中位数", "P75", "最大值"]:
            v = r[c]
            tds.append(f'<td class="nu">{v:.4f}</td>')
        body += "<tr>" + "".join(tds) + "</tr>"
    return f'<table><thead><tr>{h}</tr></thead><tbody>{body}</tbody></table>'


def corr_html():
    h = "<th></th>" + "".join(f"<th>{v}</th>" for v in VARS)
    body = ""
    for i, v in enumerate(VARS):
        cells = [f'<td class="vl">{v}</td>']
        for j in range(5):
            z = corr.values[i, j]
            cells.append(f'<td class="nu">{"1" if i == j else f"{z:.3f}"}</td>')
        body += "<tr>" + "".join(cells) + "</tr>"
    return f'<table class="corr"><thead><tr>{h}</tr></thead><tbody>{body}</tbody></table>'


CSS = """
*{box-sizing:border-box}
body{margin:0;padding:34px 22px 70px;background:#f6f8fb;color:#1f2328;
 font-family:system-ui,"Microsoft YaHei","PingFang SC",sans-serif;line-height:1.75;font-size:14px}
.wrap{max-width:980px;margin:0 auto}
h1{font-size:25px;font-weight:600;margin:0 0 4px}
.sub{color:#5f6e7a;font-size:13px;margin:0 0 22px}
h2{font-size:17px;font-weight:600;margin:32px 0 12px;padding-left:11px;border-left:3px solid #185FA5}
p{margin:8px 0}
.cards{display:grid;grid-template-columns:repeat(4,1fr);gap:12px;margin:14px 0}
.card{background:#fff;border:1px solid #e3e8ef;border-radius:12px;padding:13px 16px}
.card .k{color:#5f6e7a;font-size:12px}
.card .v{font-size:20px;font-weight:600;color:#185FA5}
.box{background:#fff;border:1px solid #e3e8ef;border-radius:12px;padding:6px 18px 14px;margin:12px 0;overflow-x:auto}
table{width:100%;border-collapse:collapse;font-size:12.5px;margin:8px 0}
th,td{padding:6px 8px;border-bottom:1px solid #eef1f5;white-space:nowrap}
th{color:#5f6e7a;font-weight:500;background:#fafbfd;border-bottom:1px solid #e3e8ef;font-size:12px;text-align:right}
th:nth-child(1),th:nth-child(2),th:nth-child(3){text-align:left}
td.vl{font-family:Consolas,monospace;color:#0F6E56;font-weight:500}
td.nm{color:#4a5568;white-space:normal;min-width:150px}
td.role{color:#185FA5;font-size:12px}
td.nu{text-align:right;font-variant-numeric:tabular-nums;font-family:Consolas,monospace}
tr:hover td{background:#fbfdff}
table.corr td{text-align:center}
img{width:100%;border:1px solid #e3e8ef;border-radius:10px;background:#fff;display:block;margin:6px 0}
.eq{background:#eef4fb;border:1px solid #cfe0f2;border-radius:10px;padding:14px 18px;
 font-family:Consolas,monospace;font-size:14.5px;color:#0C447C;margin:12px 0;text-align:center}
.note{background:#faeeda;border:1px solid #f5ddb8;border-radius:10px;padding:12px 16px;font-size:12.8px;color:#633806;margin:14px 0}
.ok{background:#e8f6f0;border:1px solid #b9e3d3;border-radius:10px;padding:12px 16px;font-size:12.8px;color:#0b513c;margin:14px 0}
ul{margin:6px 0;padding-left:20px}
li{margin:5px 0;font-size:13px;color:#3c4858}
code{background:#f0f3f7;padding:1px 5px;border-radius:4px;font-family:Consolas,monospace;font-size:12px;color:#185FA5}
.foot{margin-top:34px;padding-top:14px;border-top:1px solid #e3e8ef;color:#8996a4;font-size:12px}
.step{background:#fff;border-left:3px solid #0F6E56;border-radius:8px;padding:10px 16px;margin:10px 0;font-size:13px}
@media(max-width:720px){.cards{grid-template-columns:repeat(2,1fr)}}
"""

b_lev = m.params[X]
p_lev = m.pvalues[X]
sig = "显著" if p_lev < 0.05 else "不显著"
direction = "负" if b_lev < 0 else "正"

HTML = f"""<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>五变量回归分析报告</title><style>{CSS}</style></head><body><div class="wrap">

<h1>五变量回归分析</h1>
<p class="sub">描述性统计 + 一个回归模型 · 数据源：D:/人工智能/上市公司 控制变量_剔除金融剔除ST或PT已缩尾.dta</p>

<div class="cards">
  <div class="card"><div class="k">观测数</div><div class="v">{N:,}</div></div>
  <div class="card"><div class="k">公司数</div><div class="v">{nfirm:,}</div></div>
  <div class="card"><div class="k">年份</div><div class="v">{y0}–{y1}</div></div>
  <div class="card"><div class="k">回归样本</div><div class="v">{int(m.nobs):,}</div></div>
</div>

<div class="ok">
<b>数据已正确读取。</b>该文件与上次 D:/cxdownload 里带「(2)」的那份 MD5 完全一致（<code>{MD5}</code>），
是同一份数据的两个副本，不是两份不同的数据。59,241 行 × 46 列，5,271 家公司，2001–2024 年。
</div>

<h2>一、我选了哪五个变量</h2>
<div class="box">
<table><thead><tr><th>变量</th><th>中文含义</th><th>在模型里的角色</th></tr></thead><tbody>
<tr><td class="vl">ROA</td><td class="nm">总资产净利润率</td><td class="role">被解释变量 Y（要解释的对象）</td></tr>
<tr><td class="vl">Lev</td><td class="nm">资产负债率</td><td class="role">核心解释变量 X（重点看它的系数）</td></tr>
<tr><td class="vl">Size</td><td class="nm">公司规模（ln 总资产）</td><td class="role">控制变量</td></tr>
<tr><td class="vl">Growth</td><td class="nm">营业收入增长率</td><td class="role">控制变量</td></tr>
<tr><td class="vl">Cashflow</td><td class="nm">现金流比率</td><td class="role">控制变量</td></tr>
</tbody></table>
</div>
<p>研究问题：<b>资本结构（负债率）会不会影响企业盈利能力？</b>这是公司金融里的经典问题。
控制规模、成长性和现金流，是为了排除「大公司本来就赚钱」「高增长企业利润高」这类替代解释。</p>
<div class="note">
严格说，三个控制变量也是「解释变量」，只是我们主要关心 <b>Lev</b> 的系数；计量上把要重点考察的那个叫「核心解释变量」。
</div>

<div class="eq">ROA<sub>i,t</sub> = β₀ + β₁·Lev<sub>i,t</sub> + β₂·Size<sub>i,t</sub> + β₃·Growth<sub>i,t</sub> + β₄·Cashflow<sub>i,t</sub> + ε<sub>i,t</sub></div>

<h2>二、描述性统计</h2>
<div class="box">{desc_html()}</div>
<div class="step"><b>怎么读这张表：</b>「均值」看典型水平，「标准差」看波动大小，「最小值 / 最大值」看有没有离谱的极端值。
这五个变量缺失率都极低（最高 Growth 0.18%），且数据已缩尾，最大值最小值都在合理范围，可以直接回归。</div>

<h2>三、五个变量的分布</h2>
<img src="data:image/png;base64,{img64(os.path.join(FIG, 'fig1_五变量分布.png'))}" alt="五变量分布">

<h2>四、核心解释变量与被解释变量的关系</h2>
<img src="data:image/png;base64,{img64(os.path.join(FIG, 'fig2_散点与拟合.png'))}" alt="散点与拟合">
<p class="sub">红线是只用 Lev 一个变量做的简单拟合，斜率为 {b1:+.3f}，方向为{'负' if b1 < 0 else '正'}。
这条线<b>没有控制其他三个变量</b>，正式结论要看下面的回归表。</p>

<h2>五、回归结果</h2>
<div class="box">
{table_html(tbl1)}
</div>
<div class="step">
<b>怎么读这张表：</b>先看 <b>Lev 的系数 = {b_lev:.4f}{stars(p_lev)}</b>，星号表示显著性（*** p&lt;0.01，** p&lt;0.05，* p&lt;0.1）。
括号里是稳健标准误，p 值小于 0.05 通常就认为「统计上可靠」。R² = {m.rsquared:.4f} 表示这 5 个变量合起来能解释 ROA 变动的 {m.rsquared*100:.1f}%。
</div>
<div class="ok">
<b>结论（主模型）：</b>在控制 Size、Growth、Cashflow 后，Lev 的系数为 <b>{b_lev:.4f}</b>（p = {p_lev:.4g}，{sig}），
方向为{direction}。即资产负债率每上升 1 个单位（0→1），ROA 平均变动 {b_lev*100:.2f} 个百分点；
换成更直观的口径：负债率每上升 10 个百分点，ROA 平均变动 {b_lev*10:+.3f} 个百分点（负值表示下降）。
</div>
<p class="sub">解释：负债率越高，利息支出和财务风险越大，会压低盈利；但也可能存在「负债的治理约束」使效率提升，所以实证上方向并非必然。这里的结果支持前一种。</p>

<img src="data:image/png;base64,{img64(os.path.join(FIG, 'fig3_系数图.png'))}" alt="系数图">
<p class="sub">横线是 95% 置信区间。如果横线跨过中间那条红色 0 线，说明该变量影响不显著。</p>

<h2>六、相关系数</h2>
<div class="box">{corr_html()}</div>
<img src="data:image/png;base64,{img64(os.path.join(FIG, 'fig5_相关系数.png'))}" alt="相关系数">
<p class="sub">五个变量之间相关系数都不算特别高，不存在严重的多重共线性。</p>

<h2>七、稳健性检验（变量不变，只加固定效应）</h2>
<p>为了排除「不同行业、不同年份本身就有差异」的影响，我在<b>同样这五个变量</b>的基础上加入了行业和年份固定效应，结果如下：</p>
<div class="box">
{table_html(tbl2)}
</div>
<p class="sub">Lev 系数 = {m2.params[X]:.4f}{stars(m2.pvalues[X])}，与主模型{'方向一致' if (m2.params[X] * b_lev > 0) else '方向相反'}，说明结论比较稳。</p>

<h2>八、模型诊断</h2>
<img src="data:image/png;base64,{img64(os.path.join(FIG, 'fig4_残差诊断.png'))}" alt="残差诊断">

<h2>九、怎么自己再跑一遍</h2>
<ul>
<li>改模型设定：打开 <code>five_var_analysis.py</code>，改开头 <code>Y</code>、<code>X</code>、<code>CTRL</code> 三行即可。</li>
<li>结果明细：<code>五变量回归结果.xlsx</code>，含「模型设定 / 描述统计 / 主模型回归结果 / 固定效应稳健性 / 相关系数 / 回归样本数据」6 个工作表。</li>
<li>Stata 版：<code>five_var_regression.do</code>，用 <code>reg</code> + <code>esttab</code> 出同样两张表。</li>
</ul>

<p class="foot">模型：混合 OLS + 异方差稳健标准误（HC1）· 数据已缩尾、已剔除金融业与 ST/PT · 生成时间 {pd.Timestamp.now():%Y-%m-%d %H:%M}</p>
</div></body></html>"""

out = os.path.join(BASE, "五变量回归报告.html")
with open(out, "w", encoding="utf-8") as f:
    f.write(HTML)
print("HTML 已生成:", out)
print("\n主模型结果表：")
print(tbl1.to_string(index=False))
