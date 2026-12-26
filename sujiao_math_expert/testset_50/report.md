# 50 道应用题算法检测报告（基线）

知识库规则数：107　题量：50

| 判定 | 题数 | 占比 | 含义 |
|---|---|---|---|
| PASS | 50 | 100% | 命中且答案正确、书写规范、π策略正确 |
| NORM | 0 | 0% | 答案正确但书写规范或π策略有问题 |
| WRONG | 0 | 0% | 命中规则但答案错误（错配，最危险） |
| MISS | 0 | 0% | 未覆盖，系统诚实给出思路提示 |

- **规则覆盖率**：50/50 = 100%
- **覆盖题答案正确率**：50/50 = 100%
- **错配数（错误解答被输出）**：0

## 按题型统计

| 题型 | 题数 | PASS | NORM | WRONG | MISS |
|---|---|---|---|---|---|
| 圆·保留π | 13 | 13 | 0 | 0 | 0 |
| 圆·题目有要求 | 5 | 5 | 0 | 0 | 0 |
| 分数·百分数·比 | 11 | 11 | 0 | 0 | 0 |
| 典型问题 | 7 | 7 | 0 | 0 | 0 |
| 平面与立体图形 | 7 | 7 | 0 | 0 | 0 |
| 两步混合运算 | 7 | 7 | 0 | 0 | 0 |

## 未通过题目明细

| 题号 | 判定 | 命中规则 | 题目 | 应得 | 系统答句 | 问题 |
|---|---|---|---|---|---|---|

## 逐题结果

| 题号 | 判定 | 规则 | 结果 | 应得 |
|---|---|---|---|---|
| 1 | PASS | circle_C_from_r | 6π | 6π |
| 2 | PASS | circle_S_from_r | 16π | 16π |
| 3 | PASS | circle_S_from_d | 16π | 16π |
| 4 | PASS | circle_C_from_d | 10π | 10π |
| 5 | PASS | ring_S | 16π | 16π |
| 6 | PASS | ring_road_r | 20π | 20π |
| 7 | PASS | ring_road_r | 28π | 28π |
| 8 | PASS | semicircle_C | 3π+6 | 3π+6 |
| 9 | PASS | semicircle_S | 8π | 8π |
| 10 | PASS | cylinder_V | 20π | 20π |
| 11 | PASS | cylinder_S_total | 154π | 154π |
| 12 | PASS | cone_V | 112π | 112π |
| 13 | PASS | circle_d_from_C_pi | 12 | 12 |
| 14 | PASS | circle_C_from_d | 31.4 | 31.4 |
| 15 | PASS | circle_C_from_r | 18.84 | 18.84 |
| 16 | PASS | circle_S_from_r | 28.26 | 28.26 |
| 17 | PASS | ring_road_d | 138.16 | 138.16 |
| 18 | PASS | semicircle_C_from_d | 20.56 | 20.56 |
| 19 | PASS | fraction_occupy | 15 | 15 |
| 20 | PASS | fraction_occupy | 60 | 60 |
| 21 | PASS | fraction_occupy | 480 | 480 |
| 22 | PASS | fraction_occupy | 150 | 150 |
| 23 | PASS | fraction_occupy | 150 | 150 |
| 24 | PASS | fraction_occupy | 15 | 15 |
| 25 | PASS | discount | 64 | 64 |
| 26 | PASS | discount | 1200 | 1200 |
| 27 | PASS | percent_rate_before | 950 | 950 |
| 28 | PASS | ratio_share | 24 | 24|36 |
| 29 | PASS | ratio_share_one | 9 | 9 |
| 30 | PASS | equation_sum_multiple | 30 | 30|60 |
| 31 | PASS | chicken_rabbit_v2 | 12 | 12|23 |
| 32 | PASS | chicken_rabbit_v2 | 14 | 14|16 |
| 33 | PASS | meet | 2 | 2 |
| 34 | PASS | meet | 4 | 4 |
| 35 | PASS | chicken_rabbit_v3 | 24 | 24|12 |
| 36 | PASS | meet_midpoint | 642 | 642 |
| 37 | PASS | rect_area | 40 | 40 |
| 38 | PASS | rect_perimeter | 26 | 26 |
| 39 | PASS | square_area | 36 | 36 |
| 40 | PASS | square_perimeter | 24 | 24 |
| 41 | PASS | triangle_area | 20 | 20 |
| 42 | PASS | trapezoid_area | 16 | 16 |
| 43 | PASS | cuboid_volume | 140 | 140 |
| 44 | PASS | two_step_bracket_mul | 360 | 360 |
| 45 | PASS | two_step_remain_div | 150 | 150 |
| 46 | PASS | two_step_remain_div | 9 | 9 |
| 47 | PASS | mul_add_general | 438 | 438 |
| 48 | PASS | two_step_remain_div | 40 | 40 |
| 49 | PASS | mul_add_general | 93 | 93 |
| 50 | PASS | triple_sub | 387 | 387 |

> 说明：`expect` 为按题目条件人工核算的应得结果；圆题按用户指定默认保留 π，仅题目写明取近似值时才代入。多量题用 `a|b` 表示两个量。

## 题目来源

- S1：苏教版六年级上册数学第五单元圆的周长和面积(含答案)｜二一教育 zy.21cnjy.com/27146006
- S2：苏教版(新教材)六上第五单元圆的周长和面积(圆环的面积)分层练习｜二一教育 zy.21cnjy.com/26472345
- S4：部编版(六三制)小学六年级数学应用题专项练习(50道含解析)｜人人文库
- S5：(易错精选系列)第1单元混合运算与数量关系(一)应用题｜三上苏教版(2024)｜二一教育 zy.21cnjy.com/23900333
- S6：应用专题:混合运算与数量关系(一)｜三上苏教版(2024)｜二一教育 zy.21cnjy.com/26523043
- S8：小升初应用题特训 圆柱和圆锥｜六下苏教版｜二一教育 zy.21cnjy.com/16269991
- S10：小学数学经典应用题口诀及例题｜奥数网 gz.aoshu.com
- S11：方程应用题专项分析｜东明县智慧教育公共服务平台
- S12：小学六年级数学上册应用题专项训练(分数+百分数)含答案解析｜人人文库
- S13：比应用题专项训练(拔高篇)｜二一教育 zy.21cnjy.com/21055529
- S15：苏教版三年级下册第四单元《混合运算》两步计算培优卷｜二一教育
- S16：六年级下册百分数应用题专项80题｜百度文库
- S17：小学六年级税率与利率计算题｜百度文库
- S18：苏教版(2024)五年级下册 六 长方体和正方体一课一练｜教习网
- S19：新苏教版六年级数学上册第五单元圆综合训练练习题｜二一教育
- S23：【学生课程】数学小讲师 第十九期｜岑溪市思湖小学（苏教版三上90页第6题）
- S24：新苏教版六上圆综合训练 半圆刮痧板｜二一教育
- S28：第1单元混合运算与数量关系(一)追梦综合演练卷｜三上苏教版(2024)｜学科网
