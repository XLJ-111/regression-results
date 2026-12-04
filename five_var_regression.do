*==============================================================
* 五变量回归：ROA = b0 + b1*Lev + b2*Size + b3*Growth + b4*Cashflow + e
*   被解释变量 Y : ROA      总资产净利润率
*   核心解释变量 X: Lev      资产负债率
*   控制变量      : Size / Growth / Cashflow
* 数据：D:/人工智能/上市公司 控制变量_剔除金融剔除ST或PT已缩尾.dta
* 环境：Stata 15+（本文件以 UTF-8 保存）
*==============================================================
version 15
clear all
set more off
set linesize 120
capture log close

global root "D:/人工智能"
global out  "C:/Users/20928/WorkBuddy/2026-11-13-16-40-46"
cd "$root"
log using "$out/五变量_stata.log", replace text

* 依赖包（首次运行取消注释）
* ssc install reghdfe, replace
* ssc install ftools, replace
* ssc install estout, replace

*--------------------------------------------------------------
* 1. 读入数据
*--------------------------------------------------------------
use "上市公司 控制变量_剔除金融剔除ST或PT已缩尾.dta", clear
rename 行业代码 indcode
encode indcode, gen(ind_id)
xtset stkcd year

global Y    ROA
global X    Lev
global C    Size Growth Cashflow
global VARS $Y $X $C

*--------------------------------------------------------------
* 2. 描述性统计（表1）
*--------------------------------------------------------------
sum $VARS, detail

estpost sum $VARS
esttab using "$out/五变量_描述统计.rtf", replace ///
    cells("count(fmt(%9.0fc)) mean(fmt(%9.4f)) sd(fmt(%9.4f)) min(fmt(%9.4f)) p25(fmt(%9.4f)) p50(fmt(%9.4f)) p75(fmt(%9.4f)) max(fmt(%9.4f))") ///
    noobs nonumber nomtitle label ///
    title("表1  五变量描述性统计") ///
    addnotes("注：数据已剔除金融业与 ST/PT，连续变量已缩尾。")

* 相关系数
pwcorr $VARS, sig star(0.05)

*--------------------------------------------------------------
* 3. 回归（表2）
*--------------------------------------------------------------
* M1 主模型：混合 OLS + 异方差稳健标准误
reg ROA Lev Size Growth Cashflow, robust
est store m1

* M2 稳健性：同样五个变量，加行业与年份固定效应
reg ROA Lev Size Growth Cashflow i.ind_id i.year, robust
est store m2

* M3 加强版：公司 + 年度双向固定效应，聚类到公司
reghdfe ROA Lev Size Growth Cashflow, absorb(stkcd year) vce(cluster stkcd)
est store m3

*--------------------------------------------------------------
* 4. 导出回归表
*--------------------------------------------------------------
esttab m1 m2 m3 using "$out/五变量_回归结果.rtf", replace ///
    b(%9.4f) se(%9.4f) star(* 0.1 ** 0.05 *** 0.01) ///
    order(Lev Size Growth Cashflow) ///
    keep(Lev Size Growth Cashflow) ///
    stats(N r2 r2_a, fmt(%9.0fc %9.4f %9.4f) labels("观测数" "R2" "调整R2")) ///
    indicate("行业固定效应 = *.ind_id" "年度固定效应 = *.year") ///
    title("表2  五变量回归结果") ///
    addnotes("注：括号内为稳健标准误（M3 为公司层面聚类标准误）；*** p<0.01，** p<0.05，* p<0.1。")

esttab m1 m2 m3, b(%9.4f) se(%9.4f) star(* 0.1 ** 0.05 *** 0.01) ///
    keep(Lev Size Growth Cashflow) stats(N r2, labels("N" "R2")) nogap

log close
*==============================================================
* 想换模型：把上面 ROA / Lev / Size Growth Cashflow 换成你的五个变量即可
* 边际效应：margins, dydx(Lev) atmeans
*==============================================================
