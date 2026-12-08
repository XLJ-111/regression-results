*==============================================================
* 上市公司面板数据：描述性统计 + 回归模型
* 数据：上市公司 控制变量_剔除金融剔除ST或PT已缩尾(2).dta
* 环境：Stata 15 及以上（本文件请以 UTF-8 编码保存）
* 用法：改下面三处路径后整段运行（Ctrl+D）
*==============================================================
version 15
clear all
set more off
set linesize 120
capture log close

global root "D:/cxdownload"
global out  "C:/Users/20928/WorkBuddy/2026-11-13-16-40-46"

cd "$root"
log using "$out/stata_run.log", replace text

*--------------------------------------------------------------
* 0. 依赖包（首次运行取消注释，装一次即可）
*--------------------------------------------------------------
* ssc install reghdfe, replace
* ssc install ftools, replace
* ssc install estout, replace
* ssc install winsor2, replace
* ssc install corrplot, replace

*--------------------------------------------------------------
* 1. 导入与面板设定
*--------------------------------------------------------------
use "上市公司 控制变量_剔除金融剔除ST或PT已缩尾(2).dta", clear

rename 证券代码 firmcode
rename 行业代码 indcode
encode indcode, gen(ind_id)

xtset stkcd year
xtdescribe

global ylist   AgC1_1 AgC1_2 AgC1_3 AgC2
global xlist   Size Lev ROA Growth Cashflow ATO INV FIXED Board Indep Dual Top1 Balance1 SOE ListAge FirmAge INST Mshare Big4 Loss
global allvars $ylist $xlist

* 数据已缩尾；若要重新缩尾，取消下一行注释
* winsor2 $allvars, replace cuts(1 99)

*--------------------------------------------------------------
* 2. 描述性统计
*--------------------------------------------------------------
sum $allvars, detail

* 表1：标准描述统计（N / mean / sd / min / p25 / p50 / p75 / max）
estpost sum $allvars
esttab using "$out/表1_描述性统计.rtf", replace ///
    cells("count(fmt(%9.0fc)) mean(fmt(%9.4f)) sd(fmt(%9.4f)) min(fmt(%9.4f)) p25(fmt(%9.4f)) p50(fmt(%9.4f)) p75(fmt(%9.4f)) max(fmt(%9.4f))") ///
    noobs nonumber nomtitle label ///
    title("表1  描述性统计") ///
    addnotes("注：连续变量已做 1%/99% 缩尾。")

* 表1b：按产权性质分组
estpost tabstat $allvars, by(SOE) statistics(n mean sd min p50 max) columns(statistics)
esttab using "$out/表1b_分组描述.rtf", replace ///
    cells("mean(fmt(%9.4f)) sd(fmt(%9.4f))") noobs nonumber label ///
    title("表1b  按产权性质（SOE）分组")

* 分年度均值
tabstat $allvars, by(year) statistics(mean) columns(statistics) format(%9.3f)

*--------------------------------------------------------------
* 3. 相关系数
*--------------------------------------------------------------
pwcorr $allvars, star(0.05) sig
* corrplot $allvars, half lower format(%9.1f) mlab(##)  // 需要 corrplot

*--------------------------------------------------------------
* 4. 回归模型
*--------------------------------------------------------------
* --- M1：仅核心解释变量 ---
reg AgC1_1 Top1, robust
est store m1

* --- M2：加入控制变量 ---
reg AgC1_1 Top1 Size Lev ROA Growth Cashflow ATO INV FIXED Board Indep Dual ///
    Balance1 SOE ListAge FirmAge INST Big4 Loss, robust
est store m2

* --- M3：行业 + 年度固定效应（哑变量法） ---
reg AgC1_1 Top1 Size Lev ROA Growth Cashflow ATO INV FIXED Board Indep Dual ///
    Balance1 SOE ListAge FirmAge INST Big4 Loss i.ind_id i.year, robust
est store m3

* --- M4：公司 + 年度双向固定效应（聚类到公司） ---
reghdfe AgC1_1 Top1 Size Lev ROA Growth Cashflow ATO INV FIXED Board Indep Dual ///
    Balance1 SOE ListAge FirmAge INST Big4 Loss, ///
    absorb(stkcd year) vce(cluster stkcd)
est store m4

*--------------------------------------------------------------
* 5. 导出回归表
*--------------------------------------------------------------
esttab m1 m2 m3 m4 using "$out/表2_回归结果.rtf", replace ///
    b(%9.4f) se(%9.4f) star(* 0.1 ** 0.05 *** 0.01) ///
    order(Top1) ///
    keep(Top1 Size Lev ROA Growth Cashflow ATO INV FIXED Board Indep Dual ///
         Balance1 SOE ListAge FirmAge INST Big4 Loss) ///
    stats(N r2 r2_a, fmt(%9.0fc %9.4f %9.4f) labels("观测数" "R²" "调整R²")) ///
    indicate("行业固定效应 = *.ind_id" "年度固定效应 = *.year") ///
    title("表2  基准回归结果") ///
    addnotes("注：括号内为稳健标准误（M4 为公司层面聚类标准误）；*** p<0.01，** p<0.05，* p<0.1。")

* 屏幕预览
esttab m1 m2 m3 m4, b(%9.4f) se(%9.4f) star(* 0.1 ** 0.05 *** 0.01) ///
    keep(Top1 Size Lev ROA Growth Cashflow) ///
    stats(N r2, labels("N" "R2")) nogap

log close
*==============================================================
* 换被解释变量：把上面的 AgC1_1 改成 AgC1_2 / AgC1_3 / AgC2 即可
* 加交互项：reg AgC1_1 c.Top1##c.SOE ... 
* 中介/调节：可用 sgmediation、medeff 或手动三步法
*==============================================================
