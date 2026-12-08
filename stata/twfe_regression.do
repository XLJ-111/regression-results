*==============================================================
* 表 1　双向固定效应基准回归结果（按论文三线表格式）
*
* 五变量：ROA = Lev + Size + Growth + Cashflow
*   (1)-(4) 被解释变量 ROA；(5) 替换为 TobinQ
*   每一列均为「公司 + 年份」双向固定效应，企业层面聚类稳健标准误
*
* 列递进（各自 dropna，故样本量不同，与参考图一致）：
*   (1) 仅 Lev，无控制变量
*   (2) + Size
*   (3) + Growth
*   (4) + Cashflow          ← 主模型
*   (5) 被解释变量换成 TobinQ，全变量
*
* 数据：D:/人工智能/上市公司 控制变量_剔除金融剔除ST或PT已缩尾.dta
* 环境：Stata 15+（UTF-8 保存）
*==============================================================
version 15
clear all
set more off
set linesize 140
capture log close

global root "D:/人工智能"
global out  "C:/Users/20928/WorkBuddy/2026-11-13-16-40-46"
cd "$root"
log using "$out/双向固定效应_stata.log", replace text

* 依赖包（首次运行取消注释）
* ssc install reghdfe, replace
* ssc install ftools, replace
* ssc install estout, replace

*--------------------------------------------------------------
* 1. 读入数据
*--------------------------------------------------------------
use "上市公司 控制变量_剔除金融剔除ST或PT已缩尾.dta", clear
xtset stkcd year

*--------------------------------------------------------------
* 2. 五个模型（全部 reghdfe absorb(stkcd year) vce(cluster stkcd)）
*--------------------------------------------------------------
* (1) 仅核心解释变量，无控制变量
reghdfe ROA Lev, absorb(stkcd year) vce(cluster stkcd)
estadd scalar r2_w = e(r2_within)
est store m1

* (2) + Size
reghdfe ROA Lev Size, absorb(stkcd year) vce(cluster stkcd)
estadd scalar r2_w = e(r2_within)
est store m2

* (3) + Growth
reghdfe ROA Lev Size Growth, absorb(stkcd year) vce(cluster stkcd)
estadd scalar r2_w = e(r2_within)
est store m3

* (4) + Cashflow  ← 主模型
reghdfe ROA Lev Size Growth Cashflow, absorb(stkcd year) vce(cluster stkcd)
estadd scalar r2_w = e(r2_within)
est store m4

* (5) 替换被解释变量为 TobinQ
reghdfe TobinQ Lev Size Growth Cashflow, absorb(stkcd year) vce(cluster stkcd)
estadd scalar r2_w = e(r2_within)
est store m5

*--------------------------------------------------------------
* 3. 导出三线表（RTF，可直接贴进 Word）
*    b=系数 / se=括号内聚类稳健标准误（对应图片格式，不是 t 值）
*--------------------------------------------------------------
esttab m1 m2 m3 m4 m5 using "$out/双向固定效应回归结果表.rtf", replace ///
    b(%9.4f) se(%9.4f) star(* 0.1 ** 0.05 *** 0.01) ///
    keep(Lev Size Growth Cashflow) order(Lev Size Growth Cashflow) ///
    mtitles("(1)" "(2)" "(3)" "(4)" "(5)") ///
    stats(N r2_w, fmt(%9.0fc %9.4f) labels("样本量" "R2")) ///
    title("表 1  双向固定效应基准回归结果") ///
    addnotes("注：***、**、* 分别表示在 1%、5%、10% 的水平上显著；" ///
             "括号内为企业层面聚类的稳健标准误；" ///
             "所有列均控制年份与企业固定效应（双向固定效应模型）；" ///
             "控制变量：第(1)列否，第(2)-(5)列是；" ///
             "R2 为双向固定效应模型的组内 R2。") ///
    nogap

* 屏幕输出一份对照
esttab m1 m2 m3 m4 m5, b(%9.4f) se(%9.4f) star(* 0.1 ** 0.05 *** 0.01) ///
    keep(Lev Size Growth Cashflow) stats(N r2_w, labels("N" "R2")) nogap

*--------------------------------------------------------------
* 4. 只跑主模型（如果只要第 (4) 列）
*--------------------------------------------------------------
reghdfe ROA Lev Size Growth Cashflow, absorb(stkcd year) vce(cluster stkcd)

log close
*==============================================================
* 换五个变量：改上面 ROA / Lev / Size Growth Cashflow
* 说明：reghdfe 存的是 e(r2_within)，已用 estadd 存成 r2_w 供 esttab 输出
*==============================================================
