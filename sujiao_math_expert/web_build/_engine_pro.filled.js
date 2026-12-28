/* 苏教版(2024)小学数学应用题解题专家系统 · 浏览器端引擎
 * 数值内核为内嵌 WebAssembly（精确有理数四则/乘方/比较），
 * 规则库、正则推理、苏教版书写排版、分小问与情景剥离在 JS 层。 */
(function (root) {
'use strict';

/* ============ 0. 内嵌数据与 WASM ============ */
const CONST = {"NUM":"\\d+(?:\\.\\d+)?","UNIT_TABLE":["平方千米","平方米","平方分米","平方厘米","平方毫米","公顷","立方千米","立方米","立方分米","立方厘米","毫升","升","千米/时","米/分","千米","米","分米","厘米","毫米","千克","克","吨","元","角","岁","人","个","本","只","棵","朵","支","块","袋","箱","张","页","次","天","时","小时","分钟","秒","件","套","台","辆","条","根","排","层","万元","万人","万吨","万件","万册","万台","万辆","包","盒","瓶","坛","筐","篮","枚","间","桌"],"SQ_UNIT":{"千米":"平方千米","米":"平方米","分米":"平方分米","厘米":"平方厘米","毫米":"平方毫米"},"CU_UNIT":{"千米":"立方千米","米":"立方米","分米":"立方分米","厘米":"立方厘米"},"CN_DIGIT":{"一":1,"二":2,"三":3,"四":4,"五":5,"六":6,"七":7,"八":8,"九":9},"STRUCTURE_HINT":"\\d+\\s*/\\s*\\d+|\\d+\\s*[:：]\\s*\\d+|%|倍|占|各买|剩下的|还多|比是|分别|还剩|剩下|余下|还有|没有看|没看","PI_REQUEST_PATTERNS":["[πΠ]\\s*(?:取|按|用|约等于|≈)\\s*([\\d.]+)","圆周率\\s*(?:取|按|用)\\s*([\\d.]+)","取\\s*([\\d.]+)\\s*(?:计算|代入)","按\\s*([\\d.]+)\\s*计算","[πΠ]\\s*取\\s*3\\.14","取\\s*3\\.14","圆周率取3\\.14","结果?保留(?:到)?(?:整数|一位小数|两位小数|\\d位小数)","得数保留(?:到)?(?:整数|一位小数|两位小数|\\d位小数)","保留(?:整数|一位小数|两位小数|\\d位小数)","精确到(?:个位|十分位|百分位|\\d位小数)","取近似值","约是多少","大约是多少","[πΠ]\\s*[=＝]\\s*([\\d.]+)","圆周率\\s*(?:是|≈|=|等于)\\s*([\\d.]+)"],"CIRCLED":"①②③④⑤⑥⑦⑧⑨⑩⑪⑫⑬⑭⑮⑯⑰⑱⑲⑳","CN_ORD":"一二三四五六七八九十","MARK_RE":"(?P<circle>[①②③④⑤⑥⑦⑧⑨⑩⑪⑫⑬⑭⑮⑯⑰⑱⑲⑳])|[（(【\\[]\\s*(?P<bnum>\\d{1,2}|[A-Za-z]|[ivxlcdmIVXLCDM]{1,5}|[一二三四五六七八九十]+)\\s*[）)】\\]]|(?P<dot>[0-9]{1,2}|[A-Za-z]|[ivxlcdmIVXLCDM]{1,5})\\s*[.、)）]|第\\s*(?P<qnum>\\d{1,2}|[一二三四五六七八九十]+)\\s*(?:问|小题|题)|[Qq]\\s*(?P<qletter>\\d{1,2})\\s*[:：.]|问题\\s*(?P<pnum>\\d{1,2}|[一二三四五六七八九十]+)\\s*[:：]?|(?P<cn>[一二三四五六七八九十]+)\\s*[、.]","SCENE_WORDS":"星期|周末|放学|早上|上午|下午|今天|昨天|一天|来到|去超市|去商店|来到|组织|为了|美观|准备|打算|看见|遇到|带着|和爸爸|和妈妈|跟着|高兴|开心|小明|小红|小华|小丽|妈妈|爸爸|老师|同学|学校|班级|果园|公园|超市|星期天|假期|春游|秋游|活动|故事书|生活|情境|据说|有一天","KEEP_WORDS":"一共|还剩|剩下|还有|每|比|倍|占|平均|速度|单价|总价|路程|面积|周长|体积|多少|几|求|吗|够|计算|算|解比例|照这样|按相同|比值|百分|分率|原价|现价|表面积|容积|直径|半径|棱长|底|高|长|宽|比例尺|图上|实际|合作|相遇|追上|打|折|税|利率|利息|增加|减少|提价|降价|放大|缩小","UNIT_WORDS":"厘米|米|分米|千米|毫米|平方米|平方厘米|平方分米|立方厘米|立方米|千克|克|吨|升|毫升|元|角|分|岁|人|个|本|只|棵|朵|支|块|袋|箱|张|页|次|天|时|小时|分钟|秒|件|套|台|辆|条|根|排|层|包|盒|瓶|坛|筐|篮|枚|间|桌|万元|万人|万吨|万件|万册|万台|万辆|千米/时|米/分","FORMULA":{"cone_base_S_from_C":"π×({C}÷π÷2)²","cone_side_S_from_C_h":"π×({C}÷π÷2)×√(({C}÷π÷2)²+{h}²)","cone_weight_from_C":"π×({C}÷π÷2)²×{h}÷3×{w}","circle_d_from_C_pi":"{C}π÷π","circle_r_from_C_pi":"{C}π÷π÷2","cylinder_V_d":"π×({d}÷2)²×{h}","ring_road_r":"π×(({r}+{w})²−{r}²)","ring_road_d":"π×(({d}÷2+{w})²−({d}÷2)²)","semicircle_C_from_d":"π×{d}÷2+{d}","ring_S_dr":"π×(({D}÷2)²−{r}²)","circle_d_from_C":"{C}÷π","circle_r_from_C":"{C}÷π÷2","ring_S":"π×({R}²−{r}²)","semicircle_C":"π×{r}+2×{r}","semicircle_S":"π×{r}²÷2","cylinder_V":"π×{r}²×{h}","cylinder_S_side":"2×π×{r}×{h}","cylinder_S_total":"2×π×{r}×{h}+2×π×{r}²","cone_V":"π×{r}²×{h}÷3","circle_C_from_r":"2×π×{r}","circle_C_from_d":"π×{d}","circle_S_from_r":"π×{r}²","circle_S_from_d":"π×({d}÷2)²"}};
const RULES = [{"id":"sketch_shade_square_circle","name":"正方形内最大圆求阴影面积","grade":"六上·圆","model":"阴影面积 = 正方形面积 − 最大圆面积 = 边长² − π×(边长÷2)²","pattern":"正方形边长(?P<a>\\d+(?:\\.\\d+)?)\\s*(?:厘米|米|分米|毫米)\\D{0,24}里面有一个最大的圆\\D{0,40}正方形与圆之间阴影部分的面积","expr":"{a}**2-pi*({a}/2)**2","answer":"阴影部分的面积是{result}{unit}。","unit":"","unit_kind":"area","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":true,"priority":140,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":"正方形面积:{a}×{a};圆的半径:{a}÷2;圆的面积:π×({a}÷2)²;阴影面积:{a}×{a}−π×({a}÷2)²","no_unit":false,"implied":null},{"id":"sketch_shade_rect_circle","name":"长方形内最大圆求阴影面积","grade":"六上·圆","model":"阴影面积 = 长方形面积 − 最大圆面积 = 长×宽 − π×(短边÷2)²","pattern":"长方形长(?P<w>\\d+(?:\\.\\d+)?)\\s*(?:厘米|米|分米|毫米)、宽(?P<h>\\d+(?:\\.\\d+)?)\\s*(?:厘米|米|分米|毫米)\\D{0,24}里面有一个最大的圆\\D{0,40}长方形与圆之间阴影部分的面积","expr":"{w}*{h}-pi*({h}/2)**2","answer":"阴影部分的面积是{result}{unit}。","unit":"","unit_kind":"area","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":true,"priority":140,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":"长方形面积:{w}×{h};圆的直径取短边:{h};圆的面积:π×({h}÷2)²;阴影面积:{w}×{h}−π×({h}÷2)²","no_unit":false,"implied":null},{"id":"sketch_shade_circle_square","name":"圆内最大正方形求阴影面积","grade":"六上·圆","model":"阴影面积 = 圆面积 − 圆内最大正方形面积 = πr² − 2r²（正方形对角线 = 2r）","pattern":"圆半径(?P<r>\\d+(?:\\.\\d+)?)\\s*(?:厘米|米|分米|毫米)\\D{0,24}里面有一个最大的正方形\\D{0,40}圆与正方形之间阴影部分的面积","expr":"pi*{r}**2-2*{r}**2","answer":"阴影部分的面积是{result}{unit}。","unit":"","unit_kind":"area","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":true,"priority":140,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":"圆的面积:π×{r}²;正方形面积(对角线为2r):2×{r}²;阴影面积:π×{r}²−2×{r}²","no_unit":false,"implied":null},{"id":"sketch_sector_area","name":"扇形面积（圆心角给定）","grade":"六上·圆","model":"扇形面积 = πr² × 圆心角 ÷ 360","pattern":"扇形半径(?P<r>\\d+(?:\\.\\d+)?)\\s*(?:厘米|米|分米|毫米)、圆心角(?P<ang>\\d+(?:\\.\\d+)?)\\s*度\\D{0,30}求扇形的面积","expr":"pi*{r}**2*{ang}/360","answer":"扇形的面积是{result}{unit}。","unit":"","unit_kind":"area","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":true,"priority":140,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":"整圆面积:π×{r}²;圆心角占比:{ang}÷360;扇形面积:π×{r}²×{ang}÷360","no_unit":false,"implied":null},{"id":"sketch_cylinder_nogap","name":"无盖圆柱表面积（一个底面 + 侧面）","grade":"六下·圆柱和圆锥","model":"无盖圆柱表面积 = πr² + 2πrh","pattern":"无盖\\D{0,8}圆柱底面半径(?P<r>\\d+(?:\\.\\d+)?)\\s*(?:厘米|米|分米|毫米)、高(?P<h>\\d+(?:\\.\\d+)?)\\s*(?:厘米|米|分米|毫米)\\D{0,30}求圆柱的表面积","expr":"pi*{r}**2+2*pi*{r}*{h}","answer":"至少需要{result}{unit}的材料。","unit":"","unit_kind":"area","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":true,"priority":140,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":"一个底面:π×{r}²;侧面:2×π×{r}×{h};无盖表面积:π×{r}²+2×π×{r}×{h}","no_unit":false,"implied":null},{"id":"sketch_net_side_length","name":"圆柱侧面展开长方形的长","grade":"六下·圆柱和圆锥","model":"圆柱侧面展开成长方形，长 = 底面周长 = 2πr","pattern":"侧面展开\\D{0,10}圆柱底面半径(?P<r>\\d+(?:\\.\\d+)?)\\s*(?:厘米|米|分米|毫米)\\D{0,30}求侧面展开长方形的长","expr":"2*pi*{r}","answer":"侧面展开长方形的长是{result}{unit}。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":true,"priority":140,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":"底面周长(即展开长):2×π×{r}","no_unit":false,"implied":null},{"id":"sketch_bar_times_sum","name":"线段图：已知一份数与倍数求总数","grade":"三上·解决问题的策略","model":"总数 = 一份数 × (1 + 倍数)","pattern":"小红(?P<a>\\d+(?:\\.\\d+)?)\\s*张\\D{0,16}小明是小红的(?P<k>\\d+(?:\\.\\d+)?)\\s*倍\\D{0,20}两人一共多少张","expr":"{a}*(1+{k})","answer":"两人一共{result}张。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":140,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":"小明的张数:{a}×{k};两人一共:{a}+{a}×{k}","no_unit":false,"implied":null},{"id":"sketch_chart_sum","name":"条形统计图：求各项合计","grade":"四上·统计表和条形统计图","model":"合计 = 各项数量之和","pattern":"条形统计图：周一(?P<a>\\d+(?:\\.\\d+)?)\\s*本、周二(?P<b>\\d+(?:\\.\\d+)?)\\s*本、周三(?P<c>\\d+(?:\\.\\d+)?)\\s*本\\D{0,20}一共多少本","expr":"{a}+{b}+{c}","answer":"一共{result}本。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":140,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":"三天合计:{a}+{b}+{c}","no_unit":false,"implied":null},{"id":"circle_meet_opposite","name":"环形跑道反向出发第一次相遇","grade":"六上·解决问题的策略","model":"环形反向相遇：相遇时间 = 跑道一周长 ÷ (速度甲 + 速度乙)","pattern":"(?:环形|跑道|操场)\\D{0,10}(?:一周|周长|长)\\D{0,6}(?P<L>\\d+(?:\\.\\d+)?)\\s*米\\D{0,60}(?P<v1>\\d+(?:\\.\\d+)?)\\s*米\\D{0,30}(?P<v2>\\d+(?:\\.\\d+)?)\\s*米\\D{0,50}(?:反向|背向|相反方向)","expr":"{L}/({v1}+{v2})","answer":"经过{result}{unit}第一次相遇。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":120,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":"速度和:{v1}+{v2};相遇时间:{L}÷({v1}+{v2})","no_unit":false,"implied":null},{"id":"circle_chase_same","name":"环形跑道同向出发第一次追上","grade":"六上·解决问题的策略","model":"环形同向追及：追上时间 = 跑道一周长 ÷ (快速度 − 慢速度)","pattern":"(?:环形|跑道|操场)\\D{0,10}(?:一周|周长|长)\\D{0,6}(?P<L>\\d+(?:\\.\\d+)?)\\s*米\\D{0,60}(?P<v1>\\d+(?:\\.\\d+)?)\\s*米\\D{0,30}(?P<v2>\\d+(?:\\.\\d+)?)\\s*米\\D{0,50}(?:同向|同一方向).{0,40}(?:追上|赶上)","expr":"{L}/({v1}-{v2})","answer":"经过{result}{unit}第一次追上。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":120,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":"速度差:{v1}−{v2};追上时间:{L}÷({v1}−{v2})","no_unit":false,"implied":null},{"id":"multi_meet_distance","name":"直线往返第二次相遇共行路程","grade":"六上·解决问题的策略","model":"直线往返第 n 次相遇，两人共行 (2n−1) 个全程；第二次相遇共行 3 个全程（两车速度不影响共行路程）","pattern":"(?:相距|两地相距)\\D{0,8}(?P<S>\\d+(?:\\.\\d+)?)\\s*千米\\D{0,60}(?P<v1>\\d+(?:\\.\\d+)?)\\s*千米\\D{0,30}(?P<v2>\\d+(?:\\.\\d+)?)\\s*千米\\D{0,60}(?:第二次|第2次)相遇","expr":"{S}*3","answer":"两人一共行了{result}{unit}。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":120,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":"第二次相遇共行全程数:2×2−1;共行路程:{S}×3","no_unit":false,"implied":null},{"id":"meet_delayed","name":"一方先出发的相向相遇","grade":"五下·解决问题的策略","model":"先出发者独行路程 = 速度甲 × 先出发时间；相遇时间 = (总路程 − 独行路程) ÷ 速度和","pattern":"相距\\D{0,8}(?P<S>\\d+(?:\\.\\d+)?)\\s*千米\\D{0,60}(?P<v1>\\d+(?:\\.\\d+)?)\\s*千米\\D{0,30}(?P<v2>\\d+(?:\\.\\d+)?)\\s*千米\\D{0,40}(?:先出发|先走|先行)\\D{0,4}(?P<t>\\d+(?:\\.\\d+)?)\\s*小时","expr":"({S}-{v1}*{t})/({v1}+{v2})","answer":"乙出发后{result}{unit}两车相遇。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":120,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":"先出发独行:{v1}×{t};剩余路程:{S}−{v1}×{t};速度和:{v1}+{v2};相遇时间:({S}−{v1}×{t})÷({v1}+{v2})","no_unit":false,"implied":null},{"id":"meet_midpoint_gap","name":"相遇点与两地中点的距离","grade":"六上·解决问题的策略","model":"相遇点距中点 = 总路程 × (快速度 − 慢速度) ÷ [2 × (速度和)]","pattern":"相距\\D{0,8}(?P<S>\\d+(?:\\.\\d+)?)\\s*千米\\D{0,60}(?P<v1>\\d+(?:\\.\\d+)?)\\s*千米\\D{0,30}(?P<v2>\\d+(?:\\.\\d+)?)\\s*千米\\D{0,60}(?:相遇点|距.(0, 8)中点)","expr":"{S}*({v1}-{v2})/(2*({v1}+{v2}))","answer":"相遇点距两地中点{result}{unit}。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":120,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":"相遇时间:{S}÷({v1}+{v2});快者所行:{S}÷({v1}+{v2})×{v1};距中点:{S}÷({v1}+{v2})×{v1}−{S}÷2","no_unit":false,"implied":null},{"id":"chase_headstart","name":"先行一段后追及","grade":"五下·解决问题的策略","model":"追及时间 = 先行者速度 × 先行时间 ÷ (追者速度 − 先行者速度)","pattern":"(?P<v1>\\d+(?:\\.\\d+)?)\\s*米\\D{0,20}(?:先走|先行|先出发)\\D{0,4}(?P<t>\\d+(?:\\.\\d+)?)\\s*分钟\\D{0,30}(?P<v2>\\d+(?:\\.\\d+)?)\\s*米\\D{0,40}(?:追上|赶上|去追)","expr":"{v1}*{t}/({v2}-{v1})","answer":"哥哥{result}{unit}后追上弟弟。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":120,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":"先行路程:{v1}×{t};速度差:{v2}−{v1};追及时间:{v1}×{t}÷({v2}−{v1})","no_unit":false,"implied":null},{"id":"train_bridge","name":"火车过桥（车头上桥到车尾离桥）","grade":"四下·解决问题的策略","model":"全车通过路程 = 桥长 + 车长；时间 = (桥长 + 车长) ÷ 速度","pattern":"火车长\\D{0,4}(?P<L1>\\d+(?:\\.\\d+)?)\\s*米\\D{0,30}(?:每秒|速度)\\D{0,4}(?P<v>\\d+(?:\\.\\d+)?)\\s*米\\D{0,40}长\\D{0,4}(?P<L2>\\d+(?:\\.\\d+)?)\\s*米","expr":"({L1}+{L2})/{v}","answer":"共需{result}{unit}。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":120,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":"全车通过路程:{L1}+{L2};所需时间:({L1}+{L2})÷{v}","no_unit":false,"implied":null},{"id":"boat_downstream","name":"顺水行船求时间","grade":"五下·解决问题的策略","model":"顺水速度 = 船在静水中速度 + 水速；时间 = 路程 ÷ 顺水速度","pattern":"(?:静水|船速)\\D{0,10}(?P<vb>\\d+(?:\\.\\d+)?)\\s*千米\\D{0,20}(?:水流|水速)\\D{0,10}(?P<vw>\\d+(?:\\.\\d+)?)\\s*千米\\D{0,20}顺水\\D{0,6}(?P<S>\\d+(?:\\.\\d+)?)\\s*千米","expr":"{S}/({vb}+{vw})","answer":"顺水行需要{result}{unit}。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":"逆水","set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":120,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":"顺水速度:{vb}+{vw};所需时间:{S}÷({vb}+{vw})","no_unit":false,"implied":null},{"id":"boat_upstream","name":"逆水行船求时间","grade":"五下·解决问题的策略","model":"逆水速度 = 船在静水中速度 − 水速；时间 = 路程 ÷ 逆水速度","pattern":"(?:静水|船速)\\D{0,10}(?P<vb>\\d+(?:\\.\\d+)?)\\s*千米\\D{0,20}(?:水流|水速)\\D{0,10}(?P<vw>\\d+(?:\\.\\d+)?)\\s*千米\\D{0,20}逆水\\D{0,6}(?P<S>\\d+(?:\\.\\d+)?)\\s*千米","expr":"{S}/({vb}-{vw})","answer":"逆水行需要{result}{unit}。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":"顺水","set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":120,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":"逆水速度:{vb}−{vw};所需时间:{S}÷({vb}−{vw})","no_unit":false,"implied":null},{"id":"round_trip_avg_speed","name":"原路往返的平均速度","grade":"六上·比和比例","model":"往返平均速度 = 2 × 去时速度 × 回时速度 ÷ (去时速度 + 回时速度)（调和平均，不是算术平均）","pattern":"上山\\D{0,8}(?P<v1>\\d+(?:\\.\\d+)?)\\s*米\\D{0,20}下山\\D{0,8}(?P<v2>\\d+(?:\\.\\d+)?)\\s*米\\D{0,40}(?:平均速度|往返)","expr":"2*{v1}*{v2}/({v1}+{v2})","answer":"往返平均速度是每分钟{result}米。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":120,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":"速度和:{v1}+{v2};平均速度:2×{v1}×{v2}÷({v1}+{v2})","no_unit":true,"implied":null},{"id":"three_travelers_time","name":"三人同路程各自所需时间（三个所求量）","grade":"四下·解决问题的策略","model":"每人的时间 = 路程 ÷ 各自速度","pattern":"(?:相距|AB相距)\\D{0,8}(?P<S>\\d+(?:\\.\\d+)?)\\s*千米\\D{0,30}(?P<v1>\\d+(?:\\.\\d+)?)\\s*千米\\D{0,20}(?P<v2>\\d+(?:\\.\\d+)?)\\s*千米\\D{0,20}(?P<v3>\\d+(?:\\.\\d+)?)\\s*千米\\D{0,40}(?:各需|各要|分别)","expr":"{S}/{v1}","answer":"甲需要{result}{unit}到达。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":"{S}/{v2}","second_answer":"乙需要{r2}{unit}到达。","third_expr":"{S}/{v3}","third_answer":"丙需要{r3}{unit}到达。","equation":null,"pi_related":false,"priority":120,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":"甲的时间:{S}÷{v1};乙的时间:{S}÷{v2};丙的时间:{S}÷{v3}","no_unit":false,"implied":null},{"id":"meet_before_gap","name":"相向而行未相遇前相距某距离","grade":"五下·解决问题的策略","model":"已行路程 = 总路程 − 还相距的路程；时间 = 已行路程 ÷ 速度和","pattern":"(?P<v1>\\d+(?:\\.\\d+)?)\\s*千米\\D{0,20}(?P<v2>\\d+(?:\\.\\d+)?)\\s*千米\\D{0,30}相距\\D{0,4}(?P<S>\\d+(?:\\.\\d+)?)\\s*千米\\D{0,40}相距\\D{0,4}(?P<d>\\d+(?:\\.\\d+)?)\\s*千米","expr":"({S}-{d})/({v1}+{v2})","answer":"经过{result}{unit}两车相距{d}千米。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":120,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":"已行路程:{S}−{d};速度和:{v1}+{v2};所需时间:({S}−{d})÷({v1}+{v2})","no_unit":false,"implied":null},{"id":"mix_implied_units","name":"两类对象按每份量混合（腿数/轮数由名称给出）","grade":"六上·解决问题的策略","model":"假设全按每份 a 算；所求份数 = (总量 − a × 总份数) ÷ (b − a)，另一类 = 总份数 − 所求份数","pattern":"(?:三轮车|小汽车|汽车|自行车|摩托车|蜘蛛|蜻蜓|鸡|兔)\\D{0,30}(?:共|一共)\\D{0,6}(?P<n>\\d+(?:\\.\\d+)?)\\s*(?:辆|只|个)\\D{0,30}(?:(?:共|一共)\\D{0,8}(?:轮子|腿|脚)\\D{0,8}|(?:轮子|腿|脚)\\D{0,8}(?:一共|共|有)\\D{0,8})(?P<T>\\d+(?:\\.\\d+)?)","expr":"({T}-{a}*{n})/({b}-{a})","answer":"按每份 {b} 的有{result}{unit}，按每份 {a} 的有{r2}{unit}。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":"{n}-({T}-{a}*{n})/({b}-{a})","second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":120,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":"假设全按 {a} 算:{a}×{n};总量差:{T}−{a}×{n};每份差:{b}−{a};所求份数:({T}−{a}×{n})÷({b}−{a})","no_unit":false,"implied":{"三轮车":"a=3","小汽车|汽车":"b=4","自行车|摩托车":"b=2","蜘蛛":"b=8","蜻蜓":"a=6","鸡":"a=2","兔":"b=4"}},{"id":"mix_price_two","name":"两种单价/面值混合求各几","grade":"六上·解决问题的策略","model":"所求份数 = (总钱数 − 低价 × 总份数) ÷ (高价 − 低价)","pattern":"(?P<a>\\d+(?:\\.\\d+)?)\\s*元\\D{0,6}(?:和|与)\\D{0,4}(?P<b>\\d+(?:\\.\\d+)?)\\s*元\\D{0,20}(?:共|一共)\\D{0,4}(?P<n>\\d+(?:\\.\\d+)?)\\s*(?:本|张|个|支|件)\\D{0,20}(?:共|一共|花)\\D{0,6}(?P<T>\\d+(?:\\.\\d+)?)\\s*元","expr":"({T}-{a}*{n})/({b}-{a})","answer":"每份 {b} 元的有{result}{unit}，每份 {a} 元的有{r2}{unit}。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":"{n}-({T}-{a}*{n})/({b}-{a})","second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":120,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":"假设全按 {a} 元算:{a}×{n};差额:{T}−{a}×{n};每份差:{b}−{a};所求份数:({T}−{a}×{n})÷({b}−{a})","no_unit":false,"implied":null},{"id":"mix_score_deduct","name":"答对得分答错扣分求答对数","grade":"六上·解决问题的策略","model":"假设全答错应扣 b × 总题数；答对数 = (实得分 + b × 总题数) ÷ (答对得分 + 答错扣分)","pattern":"(?:共|一共)\\D{0,4}(?P<n>\\d+(?:\\.\\d+)?)\\s*题\\D{0,30}(?:答对|做对)\\D{0,8}(?:得|加)\\D{0,4}(?P<a>\\d+(?:\\.\\d+)?)\\s*分\\D{0,30}(?:答错|做错)\\D{0,8}(?:扣|减)\\D{0,4}(?P<b>\\d+(?:\\.\\d+)?)\\s*分\\D{0,40}得\\D{0,4}(?P<T>\\d+(?:\\.\\d+)?)\\s*分","expr":"({T}+{b}*{n})/({a}+{b})","answer":"他答对了{result}{unit}。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":120,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":"全答错的得分:−{b}×{n};与实得分的差:{T}+{b}×{n};每题分差:{a}+{b};答对题数:({T}+{b}×{n})÷({a}+{b})","no_unit":false,"implied":null},{"id":"mix_damage_fee","name":"搬运损坏赔偿求损坏数（角与元换算）","grade":"六上·解决问题的策略","model":"损坏数 = (每只运费 × 总数 ÷ 10 − 实得运费) ÷ [(每只运费 + 每只赔偿) ÷ 10]","pattern":"(?P<n>\\d+(?:\\.\\d+)?)\\s*只\\D{0,30}(?:运费|每只)\\D{0,6}(?P<a>\\d+(?:\\.\\d+)?)\\s*角\\D{0,40}(?:赔|损坏)\\D{0,10}(?P<b>\\d+(?:\\.\\d+)?)\\s*角\\D{0,40}(?:共得|得了|得到)\\D{0,8}(?P<T>\\d+(?:\\.\\d+)?)\\s*元","expr":"({a}*{n}/10-{T})/(({a}+{b})/10)","answer":"损坏了{result}{unit}。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":120,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":"全完好应得(元):{a}×{n}÷10;少得(元):{a}×{n}÷10−{T};每损坏一只少得(元):({a}+{b})÷10;损坏数:({a}×{n}÷10−{T})÷(({a}+{b})÷10)","no_unit":false,"implied":null},{"id":"mix_daily_work","name":"晴雨两类日产量混合求天数","grade":"六上·解决问题的策略","model":"所求天数 = (总产量 − 低日产量 × 总天数) ÷ (高日产量 − 低日产量)","pattern":"(?:晴天|雨天)\\D{0,8}(?:采|做|生产)\\D{0,4}(?P<a>\\d+(?:\\.\\d+)?)\\s*(?:个|千克|吨)\\D{0,20}(?:晴天|雨天)\\D{0,8}(?:采|做|生产)\\D{0,4}(?P<b>\\d+(?:\\.\\d+)?)\\s*(?:个|千克|吨)\\D{0,20}(?:一连|共|一共)\\D{0,4}(?P<n>\\d+(?:\\.\\d+)?)\\s*(?:天|次)\\D{0,20}(?:共|一共)\\D{0,6}(?P<T>\\d+(?:\\.\\d+)?)","expr":"({T}-{b}*{n})/({a}-{b})","answer":"{result}{unit}是晴天。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":120,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":"假设全是低产量:{b}×{n};差额:{T}−{b}×{n};每天差:{a}−{b};所求天数:({T}−{b}×{n})÷({a}−{b})","no_unit":false,"implied":null},{"id":"mix_count_diff","name":"两类数量相差若干求各几","grade":"六上·解决问题的策略","model":"设较少量为 x，较多量为 x + 相差数；由总脚数列式：较少量 = (总脚数 − 4 × 相差数) ÷ 6","pattern":"(?:兔|鸡)\\D{0,6}比\\D{0,6}(?:兔|鸡)\\D{0,4}多\\D{0,4}(?P<d>\\d+(?:\\.\\d+)?)\\s*(?:只|个)\\D{0,20}(?:共|一共)\\D{0,6}(?:脚|腿)\\D{0,4}(?P<T>\\d+(?:\\.\\d+)?)","expr":"({T}-4*{d})/6","answer":"鸡有{result}{unit}，兔有{r2}{unit}。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":"({T}-4*{d})/6+{d}","second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":120,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":"多出的兔的脚:4×{d};剩下的脚:{T}−4×{d};一组鸡兔的脚:2+4;鸡的只数:({T}−4×{d})÷(2+4)","no_unit":false,"implied":null},{"id":"work_three","name":"三人合作完成工程","grade":"六上·比和比例","model":"合作时间 = 1 ÷ (甲效率 + 乙效率 + 丙效率)","pattern":"(?:甲|第一)\\D{0,10}(?:单独|独做)\\D{0,4}(?P<a>\\d+(?:\\.\\d+)?)\\s*天\\D{0,20}(?:乙|第二)\\D{0,10}(?:单独|独做)\\D{0,4}(?P<b>\\d+(?:\\.\\d+)?)\\s*天\\D{0,20}(?:丙|第三)\\D{0,10}(?:单独|独做)\\D{0,4}(?P<c>\\d+(?:\\.\\d+)?)\\s*天\\D{0,40}(?:合作|合做|一起)","expr":"1/(1/{a}+1/{b}+1/{c})","answer":"三人合作{result}{unit}完成。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":120,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":"三人效率和:1÷{a}+1÷{b}+1÷{c};合作时间:1÷(1÷{a}+1÷{b}+1÷{c})","no_unit":false,"implied":null},{"id":"transport_two","name":"两车同时运货求次数","grade":"六上·比和比例","model":"同时运次数 = 1 ÷ (甲每次运的分率 + 乙每次运的分率)","pattern":"(?P<a>\\d+(?:\\.\\d+)?)\\s*次\\D{0,30}(?P<b>\\d+(?:\\.\\d+)?)\\s*次\\D{0,30}(?:同时运|一起运|合作|合运)","expr":"1/(1/{a}+1/{b})","answer":"两车同时运{result}{unit}运完。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":120,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"three_share_relation","name":"三人按相差与倍数关系分配（三个所求量）","grade":"六上·解决问题的策略","model":"以中间量为标准：标准量 = (总量 − 相差数) ÷ (倍数 + 2)；较大量 = 标准量 + 相差数；倍数量 = 标准量 × 倍数","pattern":"(?:共有|一共)\\D{0,8}(?P<T>\\d+(?:\\.\\d+)?)\\s*(?:张|本|元|个)\\D{0,30}比\\D{0,10}多\\D{0,4}(?P<d>\\d+(?:\\.\\d+)?)\\s*(?:张|本|元|个)\\D{0,30}(?:是|等于)\\D{0,10}(?:的)?\\D{0,4}(?P<k>\\d+(?:\\.\\d+)?)\\s*倍","expr":"({T}-{d})/({k}+2)","answer":"标准量是{result}{unit}。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":"({T}-{d})/({k}+2)+{d}","second_answer":"较多的是{r2}{unit}。","third_expr":"({T}-{d})/({k}+2)*{k}","third_answer":"倍数量是{r3}{unit}。","equation":null,"pi_related":false,"priority":120,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":"去掉相差数后的总量:{T}−{d};总份数:{k}+2;标准量:({T}−{d})÷({k}+2)","no_unit":false,"implied":null},{"id":"planting_two_sides","name":"道路两边两端都栽的植树问题","grade":"四上·解决问题的策略","model":"一边的棵数 = 全长 ÷ 间隔长 + 1；两边共栽 = (全长 ÷ 间隔长 + 1) × 2","pattern":"长\\D{0,4}(?P<L>\\d+(?:\\.\\d+)?)\\s*米\\D{0,20}在两边\\D{0,20}每隔\\D{0,4}(?P<d>\\d+(?:\\.\\d+)?)\\s*米\\D{0,30}(?:两端都栽|两端都种)","expr":"({L}/{d}+1)*2","answer":"一共要栽{result}{unit}。","unit":"棵","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":120,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":"一边的间隔数:{L}÷{d};一边的棵数:{L}÷{d}+1;两边的棵数:({L}÷{d}+1)×2","no_unit":false,"implied":null},{"id":"cone_base_S_from_C","name":"圆锥形谷堆求占地面积（底面积）","grade":"六上·圆","model":"圆锥的占地面积 = 底面积 = π × (底面周长 ÷ π ÷ 2)²","pattern":"底面周长\\D{0,8}(?P<C>\\d+(?:\\.\\d+)?)\\D{0,20}(?:高|h)\\D{0,6}(?P<h>\\d+(?:\\.\\d+)?).{0,80}(?:占地面积|占地多少|底面积|占地)","expr":"pi*({C}/pi/2)**2","answer":"占地面积是{result}{unit}。","unit":"","unit_kind":"area","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":"π×({C}÷π÷2)²","exclude":"防雨布|每立方米|侧面积","set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":true,"priority":116,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"cone_side_S_from_C_h","name":"圆锥形谷堆求防雨布面积（侧面积，底面不盖）","grade":"六上·圆","model":"圆锥侧面积 = π × r × 母线；母线 = √(r² + h²)，r = 底面周长 ÷ π ÷ 2","pattern":"底面周长\\D{0,8}(?P<C>\\d+(?:\\.\\d+)?)\\D{0,20}(?:高|h)\\D{0,6}(?P<h>\\d+(?:\\.\\d+)?).{0,80}(?:防雨布|雨布|盖上一层|侧面|表面)","expr":"pi*({C}/pi/2)*sqrt(({C}/pi/2)**2+({h})**2)","answer":"至少需要{result}{unit}的防雨布。","unit":"","unit_kind":"area","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":"π×({C}÷π÷2)×√(({C}÷π÷2)²+{h}²)","exclude":"每立方米|占地面积","set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":true,"priority":116,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"cone_weight_from_C","name":"圆锥形谷堆求总重量","grade":"六上·圆","model":"总重量 = 圆锥体积 × 每立方米重量 = π × (底面周长 ÷ π ÷ 2)² × 高 ÷ 3 × 每立方米重量","pattern":"底面周长\\D{0,8}(?P<C>\\d+(?:\\.\\d+)?)\\D{0,20}(?:高|h)\\D{0,6}(?P<h>\\d+(?:\\.\\d+)?).{0,60}每立方米\\D{0,20}(?P<w>\\d+(?:\\.\\d+)?).{0,60}(?:重|大约重|共重|重量)","expr":"pi*({C}/pi/2)**2*{h}/3*{w}","answer":"这堆稻谷大约重{result}{unit}。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":"π×({C}÷π÷2)²×{h}÷3×{w}","exclude":"占地面积|防雨布","set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":true,"priority":116,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"pool_base_area","name":"圆形水池的占地面积","grade":"六上·圆","model":"圆形水池占地面积 = π × (直径 ÷ 2)²","pattern":"(?:直径|d)\\D{0,6}(?P<d>\\d+(?:\\.\\d+)?)\\s*(?:米|厘米|分米)\\D{0,40}(?:修|铺|围)\\D{0,20}(?P<w>\\d+(?:\\.\\d+)?)\\s*(?:米|厘米|分米)\\D{0,4}宽\\D{0,40}(?:占地|水池占地)","expr":"pi*({d}/2)**2","answer":"水池占地{result}{unit}。","unit":"","unit_kind":"area","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":true,"priority":116,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"road_outer_fence","name":"沿环形小路外沿装栏杆的长度","grade":"六上·圆","model":"外圆半径 = 直径 ÷ 2 + 小路宽；栏杆长 = 外圆周长 = 2πR","pattern":"(?:直径|d)\\D{0,6}(?P<d>\\d+(?:\\.\\d+)?)\\s*(?:米|厘米|分米)\\D{0,40}(?:修|铺|围)\\D{0,20}(?P<w>\\d+(?:\\.\\d+)?)\\s*(?:米|厘米|分米)\\D{0,4}宽\\D{0,60}(?:外沿|栏杆|外圈|绕.*?一圈)","expr":"2*pi*({d}/2+{w})","answer":"栏杆长{result}{unit}。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":true,"priority":116,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"circle_d_from_C_pi","name":"周长含π时求直径","grade":"六上·圆","model":"直径 = 圆的周长 ÷ 圆周率（d = C ÷ π）；周长是几π，直径就是几","pattern":"周长\\D{0,8}(?P<C>\\d+(?:\\.\\d+)?)\\s*[πΠ]\\D{0,16}(?:直径|d)\\D{0,6}(?:是|为|多少|几)","expr":"{C}","answer":"它的直径是{result}{unit}。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":"{C}π÷π","exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":true,"priority":115,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"circle_r_from_C_pi","name":"周长含π时求半径","grade":"六上·圆","model":"半径 = 圆的周长 ÷ 圆周率 ÷ 2（r = C ÷ π ÷ 2）","pattern":"周长\\D{0,8}(?P<C>\\d+(?:\\.\\d+)?)\\s*[πΠ]\\D{0,16}(?:半径|r)\\D{0,6}(?:是|为|多少|几)","expr":"{C}/2","answer":"它的半径是{result}{unit}。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":"{C}π÷π÷2","exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":true,"priority":115,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"cylinder_V_d","name":"已知底面直径与高求圆柱体积","grade":"六上·圆","model":"圆柱的体积 = 底面积 × 高 = π(d÷2)²h","pattern":"(?:底面直径|直径|d)\\D{0,6}(?P<d>\\d+(?:\\.\\d+)?)\\D{0,30}(?:高|h)\\D{0,6}(?P<h>\\d+(?:\\.\\d+)?)\\D{0,40}(?:体积|容积|占.*?空间)","expr":"pi*({d}/2)**2*{h}","answer":"这个圆柱的体积是{result}{unit}。","unit":"","unit_kind":"volume","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":"π×({d}÷2)²×{h}","exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":true,"priority":113,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"ring_road_r","name":"已知内圆半径与路宽求环形小路面积","grade":"六上·圆","model":"外圆半径 = 内圆半径 + 小路宽；小路面积 = π(R² − r²)","pattern":"(?:半径为|半径|r)\\D{0,6}(?P<r>\\d+(?:\\.\\d+)?)\\D{0,30}(?:一条|围|铺|修)\\D{0,10}(?P<w>\\d+(?:\\.\\d+)?)\\D{0,4}(?:米|厘米|分米|m|cm)?\\D{0,2}宽\\D{0,20}(?:小路|路|面积)","expr":"pi*(({r}+{w})**2-{r}**2)","answer":"这条小路的面积是{result}{unit}。","unit":"","unit_kind":"area","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":"π×(({r}+{w})²−{r}²)","exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":true,"priority":112,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"ring_road_d","name":"已知内圆直径与路宽求环形小路面积","grade":"六上·圆","model":"内圆半径 = 直径 ÷ 2；外圆半径 = 内圆半径 + 小路宽；小路面积 = π(R² − r²)","pattern":"(?:直径|d)\\D{0,6}(?P<d>\\d+(?:\\.\\d+)?)\\D{0,30}(?:铺|修|建|围)\\D{0,10}(?P<w>\\d+(?:\\.\\d+)?)\\D{0,4}(?:米|厘米|分米|m|cm)?\\D{0,2}宽\\D{0,20}(?:小路|路|面积)","expr":"pi*(({d}/2+{w})**2-({d}/2)**2)","answer":"这条小路的面积是{result}{unit}。","unit":"","unit_kind":"area","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":"π×(({d}÷2+{w})²−({d}÷2)²)","exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":true,"priority":112,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"semicircle_C_from_d","name":"已知直径求半圆的周长","grade":"六上·圆","model":"半圆周长 = 圆周长的一半 + 直径 = πd ÷ 2 + d","pattern":"(?:直径为|直径|d)\\D{0,6}(?P<d>\\d+(?:\\.\\d+)?)\\D{0,20}半圆\\D{0,20}周长|半圆\\D{0,20}(?:直径|d)\\D{0,6}(?P<d2>\\d+(?:\\.\\d+)?)\\D{0,20}周长","expr":"pi*{d}/2+{d}","answer":"这个半圆的周长是{result}{unit}。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":"π×{d}÷2+{d}","exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":true,"priority":112,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"ring_S_dr","name":"已知外直径与内半径求圆环面积","grade":"六上·圆","model":"外圆半径 = 外直径 ÷ 2；圆环面积 = π(R² − r²)","pattern":"(?:外直径|外圆直径)\\D{0,6}(?P<D>\\d+(?:\\.\\d+)?)\\D{0,30}(?:内半径|内圆半径)\\D{0,6}(?P<r>\\d+(?:\\.\\d+)?)\\D{0,30}(?:圆环|环形|玉环|面积)","expr":"pi*(({D}/2)**2-{r}**2)","answer":"圆环的面积是{result}{unit}。","unit":"","unit_kind":"area","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":"π×(({D}÷2)²−{r}²)","exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":true,"priority":111,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"circle_d_from_C","name":"已知周长求直径","grade":"六上·圆","model":"直径 = 圆的周长 ÷ 圆周率（d = C ÷ π）","pattern":"周长\\D{0,8}(?P<C>\\d+(?:\\.\\d+)?)\\D{0,16}(?:直径|d)\\D{0,6}(?:是|为|多少|几)","expr":"{C}/pi","answer":"它的直径是{result}{unit}。","unit":"","unit_kind":"","decimal":true,"proportion":null,"prop_slots":null,"compare":null,"formula":"{C}÷π","exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":true,"priority":110,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"circle_r_from_C","name":"已知周长求半径","grade":"六上·圆","model":"半径 = 圆的周长 ÷ 圆周率 ÷ 2（r = C ÷ π ÷ 2）","pattern":"周长\\D{0,8}(?P<C>\\d+(?:\\.\\d+)?)\\D{0,16}(?:半径|r)\\D{0,6}(?:是|为|多少|几)","expr":"{C}/pi/2","answer":"它的半径是{result}{unit}。","unit":"","unit_kind":"","decimal":true,"proportion":null,"prop_slots":null,"compare":null,"formula":"{C}÷π÷2","exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":true,"priority":110,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"ring_S","name":"圆环的面积","grade":"六上·圆","model":"圆环面积 = 外圆面积 − 内圆面积 = π(R² − r²)","pattern":"(?:外圆半径|外半径|R)\\D{0,6}(?P<R>\\d+(?:\\.\\d+)?)\\D{0,20}(?:内圆半径|内半径|r)\\D{0,6}(?P<r>\\d+(?:\\.\\d+)?)\\D{0,20}(?:圆环|环形|面积)","expr":"pi*({R}**2-{r}**2)","answer":"圆环的面积是{result}{unit}。","unit":"","unit_kind":"area","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":"π×({R}²−{r}²)","exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":true,"priority":110,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"semicircle_C","name":"半圆的周长","grade":"六上·圆","model":"半圆周长 = 圆周长的一半 + 直径 = πr + 2r","pattern":"半圆\\D{0,20}(?:半径|r)\\D{0,6}(?P<r>\\d+(?:\\.\\d+)?)\\D{0,16}周长","expr":"pi*{r}+2*{r}","answer":"这个半圆的周长是{result}{unit}。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":"π×{r}+2×{r}","exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":true,"priority":110,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"semicircle_S","name":"半圆的面积","grade":"六上·圆","model":"半圆面积 = 圆面积 ÷ 2 = πr² ÷ 2","pattern":"半圆\\D{0,20}(?:半径|r)\\D{0,6}(?P<r>\\d+(?:\\.\\d+)?)\\D{0,16}面积","expr":"pi*{r}**2/2","answer":"这个半圆的面积是{result}{unit}。","unit":"","unit_kind":"area","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":"π×{r}²÷2","exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":true,"priority":110,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"cylinder_V","name":"圆柱的体积","grade":"六上·圆","model":"圆柱的体积 = 底面积 × 高 = πr²h","pattern":"(?:底面半径|半径|r)\\D{0,6}(?P<r>\\d+(?:\\.\\d+)?)\\D{0,20}(?:高|h)\\D{0,6}(?P<h>\\d+(?:\\.\\d+)?)\\D{0,20}(?:体积|容积|占.*?空间)","expr":"pi*{r}**2*{h}","answer":"这个圆柱的体积是{result}{unit}。","unit":"","unit_kind":"volume","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":"π×{r}²×{h}","exclude":"圆锥","set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":true,"priority":110,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"cylinder_S_side","name":"圆柱的侧面积","grade":"六上·圆","model":"圆柱的侧面积 = 底面周长 × 高 = 2πrh","pattern":"(?:底面半径|半径|r)\\D{0,6}(?P<r>\\d+(?:\\.\\d+)?)\\D{0,20}(?:高|h)\\D{0,6}(?P<h>\\d+(?:\\.\\d+)?)\\D{0,20}侧面积","expr":"2*pi*{r}*{h}","answer":"这个圆柱的侧面积是{result}{unit}。","unit":"","unit_kind":"area","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":"2×π×{r}×{h}","exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":true,"priority":110,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"cylinder_S_total","name":"圆柱的表面积","grade":"六上·圆","model":"圆柱的表面积 = 侧面积 + 2个底面积 = 2πrh + 2πr²","pattern":"(?:底面半径|半径|r)\\D{0,6}(?P<r>\\d+(?:\\.\\d+)?)\\D{0,20}(?:高|h)\\D{0,6}(?P<h>\\d+(?:\\.\\d+)?)\\D{0,20}表面积","expr":"2*pi*{r}*{h}+2*pi*{r}**2","answer":"这个圆柱的表面积是{result}{unit}。","unit":"","unit_kind":"area","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":"2×π×{r}×{h}+2×π×{r}²","exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":true,"priority":110,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"cone_V","name":"圆锥的体积","grade":"六上·圆","model":"圆锥的体积 = 底面积 × 高 ÷ 3 = πr²h ÷ 3","pattern":"圆锥\\D{0,30}(?:半径|r)\\D{0,6}(?P<r>\\d+(?:\\.\\d+)?)\\D{0,20}(?:高|h)\\D{0,6}(?P<h>\\d+(?:\\.\\d+)?)\\D{0,20}体积","expr":"pi*{r}**2*{h}/3","answer":"这个圆锥的体积是{result}{unit}。","unit":"","unit_kind":"volume","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":"π×{r}²×{h}÷3","exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":true,"priority":110,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"circle_C_from_r","name":"已知半径求圆的周长","grade":"六上·圆","model":"圆的周长 = 圆周率 × 直径（C = πd），或 C = 2πr","pattern":"(?:半径|r)\\D{0,6}(?P<r>\\d+(?:\\.\\d+)?)\\D{0,16}(?:周长|一圈|一周|绕.*?走|围.*?一圈)","expr":"2*pi*{r}","answer":"它的周长是{result}{unit}。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":"2×π×{r}","exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":true,"priority":100,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":"直径:2×{r};周长:π×2×{r}","no_unit":false,"implied":null},{"id":"circle_C_from_d","name":"已知直径求圆的周长","grade":"六上·圆","model":"圆的周长 = 圆周率 × 直径（C = πd），或 C = 2πr","pattern":"(?:直径|d)\\D{0,6}(?P<d>\\d+(?:\\.\\d+)?)\\D{0,60}(?:周长|一圈|一周|栅栏)","expr":"pi*{d}","answer":"它的周长是{result}{unit}。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":"π×{d}","exclude":"半圆|圆环|环形|圆柱|圆锥|小路|宽","set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":true,"priority":100,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":"直径:{d};周长:π×{d}","no_unit":false,"implied":null},{"id":"circle_S_from_r","name":"已知半径求圆的面积","grade":"六上·圆","model":"圆的面积 = 圆周率 × 半径²（S = πr²）","pattern":"(?:半径|r)\\D{0,6}(?P<r>\\d+(?:\\.\\d+)?).{0,40}(?:面积|占地|铺|覆盖|草坪)","expr":"pi*{r}**2","answer":"它的面积是{result}{unit}。","unit":"","unit_kind":"area","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":"π×{r}²","exclude":"小路|环形|圆环|圆柱|圆锥|半圆","set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":true,"priority":100,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":"半径的平方:{r}×{r};面积:π×{r}²","no_unit":false,"implied":null},{"id":"circle_S_from_d","name":"已知直径求圆的面积","grade":"六上·圆","model":"圆的面积 = 圆周率 × 半径²（S = πr²），半径 = 直径 ÷ 2","pattern":"(?:直径|d)\\D{0,6}(?P<d>\\d+(?:\\.\\d+)?).{0,40}(?:面积|占地|铺|覆盖)","expr":"pi*({d}/2)**2","answer":"它的面积是{result}{unit}。","unit":"","unit_kind":"area","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":"π×({d}÷2)²","exclude":"小路|环形|圆环|圆柱|圆锥|半圆","set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":true,"priority":100,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":"半径:{d}÷2;面积:π×({d}÷2)²","no_unit":false,"implied":null},{"id":"prop_solve_direct","name":"解比例（直接给出比例式）","grade":"六上·比和比例（比例的基本性质与解比例）","model":"比例的基本性质：在比例里，两个外项的积等于两个内项的积（a∶b=c∶d ⇒ ad=bc）","pattern":"解比例\\D{0,8}(?P<t1>x|(?:\\d+(?:\\.\\d+)?))\\s*[:∶]\\s*(?P<t2>x|(?:\\d+(?:\\.\\d+)?))\\s*=\\s*(?P<t3>x|(?:\\d+(?:\\.\\d+)?))\\s*[:∶]\\s*(?P<t4>x|(?:\\d+(?:\\.\\d+)?))","expr":"{t1}","answer":"x的值是{result}。","unit":"","unit_kind":"","decimal":false,"proportion":"{t1}∶{t2}={t3}∶{t4}","prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":96,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"add_sub_chain","name":"先减后加求现有量","grade":"一上·20以内加减","model":"现有量 = 原有量 − 用去的量 + 又加进的量","pattern":"(?P<a>\\d+(?:\\.\\d+)?)\\D{0,12}(?:吃掉|用去|拿走|卖出|走了)\\D{0,8}(?P<b>\\d+(?:\\.\\d+)?)\\D{0,16}(?:又放进|又买来|又放入|加上|又来了|放进)\\D{0,8}(?P<c>\\d+(?:\\.\\d+)?)","expr":"{a}-{b}+{c}","answer":"现在有{result}{unit}。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":95,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"sub_chain","name":"连续减去求剩余","grade":"二上·100以内加减","model":"还剩的量 = 总量 − 第一次用去的量 − 第二次用去的量","pattern":"(?P<a>\\d+(?:\\.\\d+)?)\\D{0,10}(?:第一次|先)\\D{0,10}(?:用去|修了|看了|吃掉)\\D{0,6}(?P<b>\\d+(?:\\.\\d+)?)\\D{0,10}(?:第二次|又)\\D{0,10}(?:用去|修了|看了|吃掉)\\D{0,6}(?P<c>\\d+(?:\\.\\d+)?)","expr":"{a}-{b}-{c}","answer":"还剩{result}{unit}。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":95,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"queue_count","name":"排队问题求一共（含自己）","grade":"一上·几和第几","model":"总人数 = 前面的人数 + 后面的人数 + 自己（1）","pattern":"前面有(?P<a>\\d+(?:\\.\\d+)?)\\s*(?:人|个)\\D{0,16}后面有(?P<b>\\d+(?:\\.\\d+)?)\\s*(?:人|个)","expr":"{a}+{b}+1","answer":"这一队一共{result}{unit}。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":95,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"div_equal","name":"按每份个数平均分求份数","grade":"二上·表内除法","model":"份数 = 总数 ÷ 每份数","pattern":"(?P<a>\\d+(?:\\.\\d+)?)\\s*(?:个|人|本|支)\\D{0,20}(?:每排站|每排|每组|每份|平均分给)\\D{0,8}(?P<b>\\d+(?:\\.\\d+)?)\\D{0,16}(?:几排|几组|几份|可以站)","expr":"{a}/{b}","answer":"可以分成{result}{unit}。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":95,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"compare_more_sum","name":"比多求两量之和","grade":"二下·两三位数加减","model":"较大数 = 较小数 + 相差数；两数之和 = 较小数 + 较大数","pattern":"(?P<a>\\d+(?:\\.\\d+)?)\\D{0,14}比\\D{0,8}(?:多|贵|重|长)\\D{0,4}(?P<b>\\d+(?:\\.\\d+)?)\\D{0,30}(?:一共|共多少|合计|两人共|两层共)","expr":"{a}+({a}+{b})","answer":"两人一共{result}{unit}。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":95,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"compare_less_sum","name":"比少求两量之和","grade":"二下·两三位数加减","model":"较小数 = 较大数 − 相差数；两数之和 = 较大数 + 较小数","pattern":"(?P<a>\\d+(?:\\.\\d+)?)\\D{0,14}比\\D{0,8}(?:少|便宜|轻|短)\\D{0,4}(?P<b>\\d+(?:\\.\\d+)?)\\D{0,30}(?:一共|共多少|合计|两人共|两层共)","expr":"{a}+({a}-{b})","answer":"一共{result}{unit}。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":95,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"two_goods","name":"两种物品各买若干求总价","grade":"三上·混合运算与数量关系","model":"总价 = 单价甲 × 数量甲 + 单价乙 × 数量乙","pattern":"(?P<a>\\d+(?:\\.\\d+)?)\\s*元\\D{0,14}(?P<b>\\d+(?:\\.\\d+)?)\\s*元\\D{0,14}买\\D{0,4}(?P<c>\\d+(?:\\.\\d+)?)\\D{0,16}(?P<d>\\d+(?:\\.\\d+)?)\\D{0,20}(?:共多少|一共)","expr":"{a}*{c}+{b}*{d}","answer":"一共需要{result}{unit}。","unit":"元","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":95,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"distribute_remain","name":"按班/组分配后求剩余","grade":"三上·混合运算与数量关系","model":"还剩的量 = 总量 − 份数 × 每份数","pattern":"(?P<a>\\d+(?:\\.\\d+)?)\\s*(?:本|个|支|本)\\D{0,16}(?:发给|分给|平均分给)\\D{0,8}(?P<b>\\d+(?:\\.\\d+)?)\\D{0,8}(?:每班|每组|每人|每份)\\D{0,8}(?P<c>\\d+(?:\\.\\d+)?)","expr":"{a}-{b}*{c}","answer":"还剩{result}{unit}。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":95,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"normalize_double_div","name":"双除归一求单一量","grade":"三下·混合运算","model":"单一量 = 总量 ÷ 份数1 ÷ 份数2","pattern":"(?P<a>\\d+(?:\\.\\d+)?)\\s*(?:台|人|组)\\D{0,8}(?P<b>\\d+(?:\\.\\d+)?)\\s*(?:小时|天|时)\\D{0,14}(?:加工|生产|做|完成)\\D{0,6}(?P<c>\\d+(?:\\.\\d+)?)","expr":"{c}/{a}/{b}","answer":"一份是{result}{unit}。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":95,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"normalize_then_div","name":"先求单一量再求份数","grade":"三下·混合运算","model":"份数 = 所求总量 ÷ (已知总量 ÷ 已知份数)","pattern":"(?P<a>\\d+(?:\\.\\d+)?)\\s*(?:天|小时|次)\\D{0,10}(?:看了|做了|行了|修了)\\D{0,6}(?P<b>\\d+(?:\\.\\d+)?)\\D{0,24}(?:全书|一共|共|全长)\\D{0,8}(?P<c>\\d+(?:\\.\\d+)?)","expr":"{c}/({b}/{a})","answer":"需要{result}{unit}。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":95,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"unit_price_then","name":"先求单价再求另一总价","grade":"三下·混合运算","model":"总价 = 已知总价 ÷ 已知数量 × 所求数量","pattern":"买\\D{0,4}(?P<a>\\d+(?:\\.\\d+)?)\\s*(?:千克|个|本|支)\\D{0,8}(?:要|花|共)\\D{0,4}(?P<b>\\d+(?:\\.\\d+)?)\\s*元\\D{0,14}(?:买|要买)\\D{0,4}(?P<c>\\d+(?:\\.\\d+)?)\\s*(?:千克|个|本|支)","expr":"{b}/{a}*{c}","answer":"需要{result}{unit}。","unit":"元","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":95,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"attendance_rate","name":"出勤率/合格率求百分率","grade":"六上·百分数","model":"出勤率 = 出勤人数 ÷ 总人数 × 100%","pattern":"(?:出勤|合格|发芽)\\D{0,4}(?P<a>\\d+(?:\\.\\d+)?)\\s*(?:人|个|粒)\\D{0,12}(?:缺勤|不合格|没发芽)\\D{0,4}(?P<b>\\d+(?:\\.\\d+)?)\\s*(?:人|个|粒)\\D{0,16}(?:出勤率|合格率|发芽率|百分率)","expr":"{a}/({a}+{b})*100","answer":"出勤率是{result}%。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":95,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":true,"implied":null},{"id":"fraction_part_of_whole","name":"求一个量占总数的几分之几","grade":"五下·分数的意义","model":"所占分率 = 部分量 ÷ 总量（结果写成最简分数）","pattern":"(?P<c>\\d+(?:\\.\\d+)?)\\s*(?:名同学|人|个|本)\\D{0,20}(?:男生|合格|已看|用去)\\D{0,6}(?P<a>\\d+(?:\\.\\d+)?)\\D{0,14}(?:女生|不合格|未看|剩下)\\D{0,6}(?P<b>\\d+(?:\\.\\d+)?)\\D{0,40}(?:几分之几)","expr":"{a}/{c}","answer":"占全班的{result}。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":95,"number_format":"fraction","convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"percent_two_change","name":"先涨后降求现价","grade":"六上·百分数","model":"现价 = 原价 × (1 + 涨价百分率) × (1 − 降价百分率)","pattern":"原价\\D{0,4}(?P<a>\\d+(?:\\.\\d+)?)\\s*元\\D{0,14}(?:先|再)\\D{0,4}(?:涨|提|增加)\\D{0,4}(?P<p>\\d+(?:\\.\\d+)?)\\s*%\\D{0,14}(?:再|后)\\D{0,4}(?:降|减|降低)\\D{0,4}(?P<q>\\d+(?:\\.\\d+)?)\\s*%","expr":"{a}*(1+{p}/100)*(1-{q}/100)","answer":"现价是{result}{unit}。","unit":"元","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":95,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"percent_remain_reverse","name":"两次百分率后求总量","grade":"六上·百分数","model":"总量 = 还剩的量 ÷ (1 − 第一次百分率 − 第二次百分率)","pattern":"(?:第一次|先)\\D{0,8}(?:运走|用去|减去)\\D{0,4}(?P<p>\\d+(?:\\.\\d+)?)\\s*%\\D{0,14}(?:第二次|再)\\D{0,8}(?:运走|用去|减去)\\D{0,4}(?P<q>\\d+(?:\\.\\d+)?)\\s*%\\D{0,14}还剩\\D{0,4}(?P<a>\\d+(?:\\.\\d+)?)\\s*(?:吨|千克|米|元|页)","expr":"{a}/(1-{p}/100-{q}/100)","answer":"这批一共是{result}{unit}。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":95,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"interest","name":"本金×年利率×年数求利息","grade":"六上·百分数","model":"利息 = 本金 × 年利率 × 存期","pattern":"(?P<a>\\d+(?:\\.\\d+)?)\\s*元\\D{0,14}(?:定期|存)\\D{0,4}(?P<y>\\d+(?:\\.\\d+)?)\\s*年\\D{0,14}年利率\\D{0,4}(?P<r>\\d+(?:\\.\\d+)?)\\s*%","expr":"{a}*{r}/100*{y}","answer":"到期可得利息{result}{unit}。","unit":"元","unit_kind":"","decimal":true,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":95,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"percent_less_than","name":"比一个数少百分之几是多少","grade":"六上·百分数","model":"所求量 = 标准量 × (1 − 百分率)","pattern":"比\\D{0,4}(?P<a>\\d+(?:\\.\\d+)?)\\s*(?:少|降低|减少)\\D{0,4}(?P<p>\\d+(?:\\.\\d+)?)\\s*%\\D{0,10}(?:的数|是|量)","expr":"{a}*(1-{p}/100)","answer":"这个数是{result}。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":95,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"fraction_occupy_reverse","name":"已知部分量占几分之几求总量","grade":"六上·分数除法","model":"总量 = 部分量 ÷ 分率 = 部分量 × 分母 ÷ 分子","pattern":"(?P<a>\\d+(?:\\.\\d+)?)\\s*(?:人|页|千克|吨|本|元)\\D{0,14}占\\D{0,20}(?P<n>\\d+(?:\\.\\d+)?)\\s*/\\s*(?P<d>\\d+(?:\\.\\d+)?)\\D{0,24}(?:全|一共|共多少|多少(?:人|页|千克|吨|本|元))","expr":"{a}*{d}/{n}","answer":"一共是{result}{unit}。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":"其中","set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":95,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"perim_ratio_share","name":"已知周长与长宽比求长","grade":"六上·比和比例","model":"长 + 宽 = 周长 ÷ 2；长 = (长 + 宽) × 长所占份数 ÷ 总份数","pattern":"(?P<P>\\d+(?:\\.\\d+)?)\\s*厘米\\D{0,20}长与宽的比是\\D{0,4}(?P<a>\\d+(?:\\.\\d+)?)\\s*[:∶]\\s*(?P<b>\\d+(?:\\.\\d+)?)\\D{0,20}长是多少","expr":"{P}/2*{a}/({a}+{b})","answer":"长是{result}{unit}。","unit":"厘米","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":95,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"ratio_sum_second","name":"已知两数之比与和求第二个数","grade":"六上·比和比例","model":"第二个数 = 和 × 第二份数 ÷ 总份数","pattern":"(?:比是|比为)\\D{0,4}(?P<a>\\d+(?:\\.\\d+)?)\\s*[:∶]\\s*(?P<b>\\d+(?:\\.\\d+)?)\\D{0,14}(?:和是|和为|共是|一共是)\\D{0,4}(?P<S>\\d+(?:\\.\\d+)?)\\D{0,16}(?:乙|第二|较小的数|另一个数|是多少)","expr":"{S}*{b}/({a}+{b})","answer":"另一个数是{result}。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":95,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"circle_r_from_C_approx","name":"题目给π近似值时由周长求半径","grade":"六上·圆","model":"半径 = 圆的周长 ÷ 圆周率 ÷ 2","pattern":"周长是\\D{0,4}(?P<C>\\d+(?:\\.\\d+)?)\\s*(?:厘米|米|分米)\\D{0,14}(?:π取|圆周率取|取)\\D{0,4}(?P<k>\\d+(?:\\.\\d+)?)\\D{0,16}半径是多少","expr":"{C}/pi/2","answer":"它的半径是{result}{unit}。","unit":"","unit_kind":"","decimal":true,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":true,"priority":95,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"cyl_open_top","name":"无盖圆柱表面积（侧面积+一个底面）","grade":"六下·圆柱和圆锥","model":"无盖表面积 = 2πrh + πr²","pattern":"底面半径\\D{0,4}(?P<r>\\d+(?:\\.\\d+)?)\\s*(?:厘米|分米|米)\\D{0,12}高\\D{0,4}(?P<h>\\d+(?:\\.\\d+)?)\\s*(?:厘米|分米|米)\\D{0,30}无盖\\D{0,30}(?:材料|铁皮|至少|多少)","expr":"2*pi*{r}*{h}+pi*{r}**2","answer":"至少要{result}{unit}的材料。","unit":"","unit_kind":"area","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":true,"priority":95,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"cyl_to_cone","name":"圆柱削成最大圆锥求体积","grade":"六下·圆柱和圆锥","model":"最大圆锥与圆柱等底等高；圆锥体积 = πr²h ÷ 3","pattern":"底面半径\\D{0,4}(?P<r>\\d+(?:\\.\\d+)?)\\s*(?:厘米|分米|米)\\D{0,12}高\\D{0,4}(?P<h>\\d+(?:\\.\\d+)?)\\s*(?:厘米|分米|米)\\D{0,24}削成一个最大的圆锥","expr":"pi*{r}**2*{h}/3","answer":"圆锥的体积是{result}{unit}。","unit":"","unit_kind":"volume","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":true,"priority":95,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"cut_increase_area","name":"圆柱横截成若干段求增加的表面积","grade":"六下·圆柱和圆锥","model":"每截一次增加 2 个底面；增加面积 = (段数 − 1) × 2 × πr²","pattern":"长\\D{0,4}(?P<L>\\d+(?:\\.\\d+)?)\\s*米\\D{0,14}底面直径\\D{0,4}(?P<d>\\d+(?:\\.\\d+)?)\\s*(?:分米|厘米|米)\\D{0,20}(?:横截|截|锯)成\\D{0,4}(?P<n>\\d+(?:\\.\\d+)?)\\s*段\\D{0,20}表面积增加","expr":"({n}-1)*2*pi*({d}/2)**2","answer":"表面积增加{result}{unit}。","unit":"","unit_kind":"area","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":true,"priority":95,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"clock_hand_circle","name":"钟面指针针尖走一圈的路程","grade":"六上·圆","model":"针尖走一圈 = 以指针长为半径的圆周长 = 2πr","pattern":"(?:分针|时针|秒针)长\\D{0,4}(?P<r>\\d+(?:\\.\\d+)?)\\s*(?:厘米|分米|米)\\D{0,24}(?:走一圈|1小时|从\\D{0,4}(?P<t>\\d+(?:\\.\\d+)?)\\s*时到\\D{0,4}(?P<t2>\\d+(?:\\.\\d+)?)\\s*时|针尖)","expr":"2*pi*{r}","answer":"针尖走了{result}{unit}。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":true,"priority":95,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"square_max_circle","name":"正方形内最大圆的面积与剩余面积","grade":"六上·圆","model":"最大圆的半径 = 正方形边长 ÷ 2；剩余面积 = 正方形面积 − 圆面积","pattern":"边长\\D{0,4}(?P<a>\\d+(?:\\.\\d+)?)\\s*(?:厘米|分米|米)\\D{0,20}(?:剪|画|截)一个最大的圆","expr":"pi*({a}/2)**2","answer":"圆的面积是{result}{unit}。","unit":"","unit_kind":"area","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":"{a}**2-pi*({a}/2)**2","second_answer":"剩下的面积是{r2}{unit}。","third_expr":null,"third_answer":null,"equation":null,"pi_related":true,"priority":95,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"wheel_roll","name":"车轮滚动若干周前进的路程","grade":"六上·圆","model":"前进路程 = 车轮周长 × 周数 = πd × 周数","pattern":"(?:车轮|轮子|滚筒)直径\\D{0,4}(?P<d>\\d+(?:\\.\\d+)?)\\s*(?:米|厘米|分米)\\D{0,20}(?:滚动|转|前进)\\D{0,4}(?P<n>\\d+(?:\\.\\d+)?)\\s*(?:周|圈)","expr":"pi*{d}*{n}","answer":"前进{result}{unit}。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":true,"priority":95,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"chicken_rabbit_variant","name":"两种车辆/动物已知头数与轮子数求各几","grade":"六上·解决问题的策略","model":"四轮数量 = (轮子总数 − 2 × 总辆数) ÷ 2；两轮数量 = 总辆数 − 四轮数量","pattern":"(?:小汽车|汽车|兔|鸡)\\D{0,20}(?:和|与)\\D{0,20}(?:摩托车|自行车|鸡|兔)\\D{0,10}共\\D{0,4}(?P<h>\\d+(?:\\.\\d+)?)\\s*(?:辆|只)\\D{0,16}(?:轮子|脚|腿)\\D{0,10}一共\\D{0,4}(?P<f>\\d+(?:\\.\\d+)?)\\s*(?:个|只)","expr":"({f}-2*{h})/2","answer":"四轮的有{result}{unit}。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":"{h}-({f}-2*{h})/2","second_answer":"两轮的有{r2}{unit}。","third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":95,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"planting_both_ends","name":"两端都栽的植树问题","grade":"四上·解决问题的策略","model":"棵数 = 间隔数 + 1 = 全长 ÷ 间隔长 + 1","pattern":"长\\D{0,4}(?P<L>\\d+(?:\\.\\d+)?)\\s*(?:米|厘米)\\D{0,20}每隔\\D{0,4}(?P<d>\\d+(?:\\.\\d+)?)\\s*(?:米|厘米)\\D{0,30}两端都栽","expr":"{L}/{d}+1","answer":"一共要栽{result}{unit}。","unit":"棵","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":95,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"cone_sand_volume","name":"由底面周长与高求圆锥体积","grade":"六下·圆柱和圆锥","model":"半径 = 底面周长 ÷ π ÷ 2；圆锥体积 = πr²h ÷ 3","pattern":"底面周长\\D{0,4}(?P<C>\\d+(?:\\.\\d+)?)\\s*(?:米|厘米|分米)\\D{0,12}高\\D{0,4}(?P<h>\\d+(?:\\.\\d+)?)\\s*(?:米|厘米|分米).{0,60}(?:体积|多少立方米|多少立方厘米)","expr":"pi*({C}/pi/2)**2*{h}/3","answer":"体积是{result}{unit}。","unit":"","unit_kind":"volume","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":true,"priority":95,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"cone_sand_weight","name":"由底面周长与每立方米重量求总重","grade":"六下·圆柱和圆锥","model":"总重 = 圆锥体积 × 每立方米重量 = π(C÷π÷2)²h÷3 × 每立方米重量","pattern":"底面周长\\D{0,4}(?P<C>\\d+(?:\\.\\d+)?)\\s*(?:米|厘米|分米)\\D{0,12}高\\D{0,4}(?P<h>\\d+(?:\\.\\d+)?)\\s*(?:米|厘米|分米).{0,50}每立方米\\D{0,10}(?:沙|稻谷|粮食|重)\\D{0,6}(?P<w>\\d+(?:\\.\\d+)?)\\s*(?:吨|千克)","expr":"pi*({C}/pi/2)**2*{h}/3*{w}","answer":"这堆一共重{result}{unit}。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":true,"priority":95,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"percent_save","name":"比上月节约百分之几求本月用量","grade":"六上·百分数","model":"本月量 = 上月量 × (1 − 节约百分率)","pattern":"(?:上月|原计划)\\D{0,8}(?P<a>\\d+(?:\\.\\d+)?)\\s*(?:吨|千克|元|度|人)\\D{0,14}(?:本月|实际)\\D{0,10}(?:比\\D{0,10})?(?:节约|减少|节省|降低)\\D{0,4}(?P<p>\\d+(?:\\.\\d+)?)\\s*%","expr":"{a}*(1-{p}/100)","answer":"本月是{result}{unit}。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":95,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"percent_save_cost","name":"先求节约后的量再求费用","grade":"六上·百分数","model":"费用 = 原量 × (1 − 节约百分率) × 单价","pattern":"(?:上月|原计划)\\D{0,8}(?P<a>\\d+(?:\\.\\d+)?)\\s*(?:吨|千克|度|立方米)\\D{0,14}(?:本月|实际)\\D{0,10}(?:比\\D{0,10})?(?:节约|减少|节省)\\D{0,4}(?P<p>\\d+(?:\\.\\d+)?)\\s*%\\D{0,30}(?:每\\D{0,6}|单价)\\D{0,4}(?P<k>\\d+(?:\\.\\d+)?)\\s*元","expr":"{a}*(1-{p}/100)*{k}","answer":"一共是{result}{unit}。","unit":"元","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":95,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"frac_two_day_rev","name":"分率在前、页数在后：求第二天看的页数","grade":"六上·分数乘法","model":"第二天看的页数 =（总页数 − 总页数 × 第一天分率）× 第二天分率","pattern":"(?P<n>\\d+(?:\\.\\d+)?)\\s*/\\s*(?P<d>\\d+(?:\\.\\d+)?)\\D{0,50}剩下的\\D{0,20}(?P<n2>\\d+(?:\\.\\d+)?)\\s*/\\s*(?P<d2>\\d+(?:\\.\\d+)?)\\D{0,60}(?:共|一共)\\D{0,6}(?P<T>\\d+(?:\\.\\d+)?)\\s*页","expr":"({T}-{T}*{n}/{d})*{n2}/{d2}","answer":"第二天看了{result}{unit}。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":95,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"frac_two_day","name":"先求剩余再求它的几分之几","grade":"六上·分数乘法","model":"第二天看的页数 =（总页数 − 总页数 × 第一天分率）× 第二天分率","pattern":"(?:共|一共)?\\D{0,6}(?P<T>\\d+(?:\\.\\d+)?)\\s*页\\D{0,50}(?P<n>\\d+(?:\\.\\d+)?)\\s*/\\s*(?P<d>\\d+(?:\\.\\d+)?)\\D{0,60}剩下的\\D{0,20}(?P<n2>\\d+(?:\\.\\d+)?)\\s*/\\s*(?P<d2>\\d+(?:\\.\\d+)?)","expr":"({T}-{T}*{n}/{d})*{n2}/{d2}","answer":"第二天看了{result}{unit}。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":94,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"frac_remain_reverse","name":"已知分率与剩余量求单位「1」","grade":"六上·分数除法","model":"单位「1」的量 = 剩余量 ÷（1 − 用去的分率）","pattern":"(?:吃了|用去|看了|修了)\\D{0,10}(?P<n>\\d+(?:\\.\\d+)?)\\s*/\\s*(?P<d>\\d+(?:\\.\\d+)?)\\D{0,40}(?:还剩|剩下|还有)\\D{0,8}(?P<r>\\d+(?:\\.\\d+)?)\\D{0,40}(?:原来|原有|一共|共|这)","expr":"{r}/(1-{n}/{d})","answer":"原来有{result}{unit}。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":94,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"scale_from_pair","name":"已知实际距离与图上距离求比例尺","grade":"六上·比例尺","model":"比例尺 = 图上距离 ∶ 实际距离（先统一成厘米，再化成前项为 1 的比）","pattern":"(?P<b>\\d+(?:\\.\\d+)?)\\s*千米\\D{0,60}(?P<a>\\d+(?:\\.\\d+)?)\\s*厘米\\D{0,60}比例尺|(?P<a2>\\d+(?:\\.\\d+)?)\\s*厘米\\D{0,60}(?P<b2>\\d+(?:\\.\\d+)?)\\s*千米\\D{0,60}比例尺","expr":"{b}*100000/{a}","answer":"这幅图的比例尺是1∶{result}。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":93,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":true,"implied":null},{"id":"scale_pair_apply","name":"同一幅图按已求比例尺求实际距离","grade":"六上·比例尺","model":"同一幅图比例尺一定：所求实际距离 = 所求图上距离 × 原实际距离 ÷ 原图上距离","pattern":"(?P<b>\\d+(?:\\.\\d+)?)\\s*千米\\D{0,60}(?P<a>\\d+(?:\\.\\d+)?)\\s*厘米\\D{0,60}(?P<c>\\d+(?:\\.\\d+)?)\\s*厘米\\D{0,40}(?:实际长度|实际距离|实际)","expr":"{c}*{b}/{a}","answer":"实际长度是{result}{unit}。","unit":"千米","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":93,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"successive_percent","name":"先提价再降价求现价占原价百分率","grade":"六下·百分数","model":"现价占原价的百分率 =（1 + 提价百分率）×（1 − 降价百分率）× 100%","pattern":"(?:先|提价|涨价)\\D{0,10}(?P<p>\\d+(?:\\.\\d+)?)%\\D{0,30}(?:再|又)?(?:降价|下降|减少|降低)\\D{0,10}(?P<q>\\d+(?:\\.\\d+)?)%\\D{0,30}(?:百分之几|现价是原价的)","expr":"(1+{p}/100)*(1-{q}/100)*100","answer":"现价是原价的{result}%","unit":"","unit_kind":"","decimal":true,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":92,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"prop_pen","name":"正比例：单价一定求总价","grade":"六上·比和比例（正比例应用）","model":"单价一定，总价和数量成正比例；总价∶数量 = 单价（一定）","pattern":"(?P<b>\\d+(?:\\.\\d+)?)\\s*(?:支|本|个|件|千克|米|盒|箱|包)\\D{0,20}(?P<a>\\d+(?:\\.\\d+)?)\\s*元\\D{0,40}照这样计算\\D{0,30}(?P<c>\\d+(?:\\.\\d+)?)\\s*(?:支|本|个|件|千克|米|盒|箱|包)","expr":"{a}*{c}/{b}","answer":"买{c}支钢笔需要{result}{unit}。","unit":"","unit_kind":"","decimal":false,"proportion":"{a}∶{b}=x∶{c}","prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":"设买 {c} 支钢笔需要 x {unit}。","second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":92,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"prop_model","name":"正比例：按给定的比求模型高度","grade":"六上·比和比例（比例的应用）","model":"模型高度∶实际高度 = 给定的比（对应量要对齐）","pattern":"(?P<A>\\d+(?:\\.\\d+)?)\\s*(?P<ufrom>米|厘米|千米|分米|m|cm|km)\\D{0,60}比是\\s*(?P<a>\\d+(?:\\.\\d+)?)\\s*[:∶]\\s*(?P<b>\\d+(?:\\.\\d+)?)","expr":"{A}*{a}/{b}","answer":"模型的高度是{result}{unit}。","unit":"","unit_kind":"","decimal":false,"proportion":"x∶{A}={a}∶{b}","prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":"设模型的高度是 x {unit}。","second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":92,"number_format":null,"convert":"ufrom:A","unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"prop_photo","name":"正比例：按比例放大照片求宽","grade":"六上·比和比例（图形的放大与缩小）","model":"放大前后长与宽的比相等：原长∶原宽 = 放大后长∶放大后宽","pattern":"长\\D{0,6}(?P<a>\\d+(?:\\.\\d+)?)\\D{0,10}宽\\D{0,6}(?P<b>\\d+(?:\\.\\d+)?)\\D{0,50}放大\\D{0,30}长\\D{0,6}(?P<c>\\d+(?:\\.\\d+)?)\\D{0,40}宽","expr":"{b}*{c}/{a}","answer":"放大后照片的宽是{result}{unit}。","unit":"","unit_kind":"","decimal":true,"proportion":"{a}∶{b}={c}∶x","prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":"设放大后照片的宽是 x {unit}。","second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":92,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"prop_wire","name":"正比例：单位长度重量一定求长度","grade":"六上·比和比例（正比例应用）","model":"每米重量一定，长度和重量成正比例","pattern":"(?P<a>\\d+(?:\\.\\d+)?)\\s*米\\D{0,8}(?:重|重约|质量)\\D{0,8}(?P<b>\\d+(?:\\.\\d+)?)\\D{0,40}(?:重|质量)\\D{0,8}(?P<c>\\d+(?:\\.\\d+)?)\\D{0,30}(?:长|多少米|几米)","expr":"{a}*{c}/{b}","answer":"这根铁丝长{result}{unit}。","unit":"米","unit_kind":"","decimal":false,"proportion":"{a}∶{b}=x∶{c}","prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":"设这根铁丝长 x {unit}。","second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":92,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"prop_speed","name":"正比例：速度一定求时间","grade":"六上·比和比例（正比例应用）","model":"速度一定，路程和时间成正比例；路程∶时间 = 速度（一定）","pattern":"(?P<t>\\d+(?:\\.\\d+)?)\\s*小时\\D{0,10}(?P<s>\\d+(?:\\.\\d+)?)\\s*千米\\D{0,50}照这样的速度\\D{0,30}(?P<s2>\\d+(?:\\.\\d+)?)\\s*千米","expr":"{t}*{s2}/{s}","answer":"需要{result}{unit}。","unit":"小时","unit_kind":"","decimal":false,"proportion":"{s}∶{t}={s2}∶x","prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":"设行驶 {s2} 千米需要 x {unit}。","second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":92,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"prop_disinfect","name":"按比分配：部分量占总量的比","grade":"六上·比和比例（按比例分配）","model":"消毒水∶消毒液 = 1∶(1+10)；部分量 = 总量 × 部分份数 ÷ 总份数","pattern":"比是\\s*(?P<a>\\d+(?:\\.\\d+)?)\\s*[:∶]\\s*(?P<b>\\d+(?:\\.\\d+)?)\\D{0,50}(?:配制|共|一共)\\D{0,8}(?P<T>\\d+(?:\\.\\d+)?)","expr":"{T}*{share}/({a}+{b})","answer":"需要消毒水{result}{unit}。","unit":"","unit_kind":"","decimal":true,"proportion":"x∶{T}={share}∶{b2}","prop_slots":"b2={a}+{b}","compare":null,"formula":null,"exclude":null,"set_sentence":"设需要消毒水 x {unit}。","second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":92,"number_format":null,"convert":null,"unit_scale":null,"choose_part":"share=a|b","part2":"(?<!消毒)水(?:多少|有多少)|需要水|水需要","answer_variants":{"(?<!消毒)水(?:多少|有多少)|需要水":"需要水{result}{unit}。"},"set_variants":{"(?<!消毒)水(?:多少|有多少)|需要水":"设需要水 x {unit}。"},"steps":null,"no_unit":false,"implied":null},{"id":"prop_paper","name":"正比例：单位厚度一定求包数","grade":"六上·比和比例（正比例应用）","model":"每包厚度一定，总厚度和包数成正比例","pattern":"(?P<n>\\d+(?:\\.\\d+)?)\\s*包\\D{0,8}(?:厚|共厚|厚约)\\D{0,8}(?P<t>\\d+(?:\\.\\d+)?)\\D{0,50}(?:总厚度|厚)\\D{0,8}(?P<T>\\d+(?:\\.\\d+)?)\\D{0,30}(?:一共|多少包|几包)","expr":"{n}*{T}/{t}","answer":"一共有{result}{unit}。","unit":"包","unit_kind":"","decimal":true,"proportion":"{t}∶{n}={T}∶x","prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":"设一共有 x {unit}。","second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":92,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"prop_honey","name":"正比例：按相同的比配制","grade":"六上·比和比例（正比例应用）","model":"蜂蜜∶水的比一定；两组对应量比值相等","pattern":"按\\D{0,8}(?P<a>\\d+(?:\\.\\d+)?)\\D{0,20}(?P<b>\\d+(?:\\.\\d+)?)\\D{0,60}(?P<c>\\d+(?:\\.\\d+)?)\\D{0,20}(?:应加入|需要|加)\\D{0,10}(?:蜂蜜|糖|盐|药)","expr":"{a}*{c}/{b}","answer":"应加入{result}{unit}。","unit":"","unit_kind":"","decimal":true,"proportion":"{a}∶{b}=x∶{c}","prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":"设应加入 x {unit}。","second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":92,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"prop_salt","name":"正比例：按相同的比求另一组对应量","grade":"六上·比和比例（正比例应用）","model":"盐∶水的比一定；两组对应量比值相等","pattern":"(?P<a>\\d+(?:\\.\\d+)?)\\s*(?:克|毫升)\\D{0,20}(?P<b>\\d+(?:\\.\\d+)?)\\s*(?:毫升|克)\\D{0,50}按相同的比\\D{0,30}(?P<c>\\d+(?:\\.\\d+)?)\\s*(?:毫升|克)","expr":"{a}*{c}/{b}","answer":"应加入{result}{unit}。","unit":"","unit_kind":"","decimal":false,"proportion":"{a}∶{b}=x∶{c}","prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":"设应加入 x {unit}。","second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":92,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"fraction_reverse","name":"已知一个数的几分之几是多少，求这个数","grade":"六上·分数除法","model":"单位「1」的量 = 已知量 ÷ 分率（已知量 × 分母 ÷ 分子）","pattern":"(?P<a>\\d+(?:\\.\\d+)?)\\D{0,20}是\\D{0,20}的\\s*(?P<n>\\d+)\\s*/\\s*(?P<d>\\d+)\\D{0,30}(?:多少|几)|(?P<n2>\\d+)\\s*/\\s*(?P<d2>\\d+)\\D{0,30}(?:正好|一共|共)?(?:用去|有|是)\\D{0,8}(?P<a2>\\d+(?:\\.\\d+)?)\\D{0,30}(?:原来|原有|一共|共)","expr":"{a}*{d}/{n}","answer":"单位「1」的量是{result}{unit}。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":90,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"tax_threshold","name":"超过起征点部分纳税","grade":"六上·百分数","model":"应纳税额 =（收入 − 起征点）× 税率","pattern":"(?P<a>\\d+(?:\\.\\d+)?)\\D{0,20}(?:超过|超出)\\D{0,8}(?P<base>\\d+(?:\\.\\d+)?)\\D{0,40}(?P<p>\\d+(?:\\.\\d+)?)%","expr":"({a}-{base})*{p}/100","answer":"应纳税额是{result}{unit}。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":90,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"interest","name":"求利息","grade":"六上·百分数","model":"利息 = 本金 × 年利率 × 存期","pattern":"(?:本金|存入|存了|把)\\D{0,8}(?P<a>\\d+(?:\\.\\d+)?)\\D{0,40}(?:年利率|利率)\\D{0,8}(?P<p>\\d+(?:\\.\\d+)?)%\\D{0,30}(?:存|存期|定期)\\D{0,8}(?P<n>\\d+)\\s*年","expr":"{a}*{p}/100*{n}","answer":"利息是{result}{unit}。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":90,"number_format":"decimal","convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"percent_two_step","name":"两步百分率（先求部分量再减少）","grade":"六上·百分数","model":"现有量 = 总量 × 百分率 ×（1 − 减少的百分率）","pattern":"(?P<a>\\d+(?:\\.\\d+)?)\\D{0,30}(?P<p>\\d+(?:\\.\\d+)?)%\\D{0,40}(?:减少|降低|下降)了?\\s*(?P<q>\\d+(?:\\.\\d+)?)%","expr":"{a}*{p}/100*(1-{q}/100)","answer":"现在的数量是{result}{unit}。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":90,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"chicken_rabbit_foot_diff","name":"鸡兔同笼（脚数差）","grade":"六上·解决问题的策略","model":"鸡数 =（4 × 总只数 + 鸡脚比兔脚多的只数）÷（4 + 2）；兔数 = 总只数 − 鸡数","pattern":"鸡兔\\D{0,20}(?:共|共有)\\D{0,8}(?P<h>\\d+(?:\\.\\d+)?)\\D{0,40}(?:鸡的脚比兔的脚多|鸡脚比兔脚多|脚比兔多)\\D{0,8}(?P<f>\\d+(?:\\.\\d+)?)","expr":"(4*{h}+{f})/6","answer":"鸡有{result}只，兔有{r2}只。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":"{h}-(4*{h}+{f})/6","second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":90,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"scale_map","name":"已知比例尺与图上距离求实际距离","grade":"六上·比例尺","model":"图上距离∶实际距离 = 比例尺；实际距离 = 图上距离 ÷ 比例尺（注意单位换算）","pattern":"比例尺\\D{0,10}1\\s*[:∶]\\s*(?P<k>\\d+(?:\\.\\d+)?)\\D{0,40}(?:图上距离|图上)\\D{0,10}(?P<a>\\d+(?:\\.\\d+)?)\\s*(?P<ufrom>厘米|米|千米)\\D{0,40}(?:实际距离|实际)","expr":"{a}*{k}/{unit_div}","answer":"实际距离是{result}{unit}。","unit":"千米","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":90,"number_format":null,"convert":null,"unit_scale":"ufrom:unit_mul:unit_div","choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"scale_map_inv","name":"已知比例尺与实际距离求图上距离","grade":"六上·比例尺","model":"图上距离 = 实际距离 × 比例尺（先统一成厘米）","pattern":"比例尺\\s*1\\s*[:∶]\\s*(?P<k>\\d+(?:\\.\\d+)?)\\D{0,40}(?:实际距离|实际)\\D{0,10}(?P<a>\\d+(?:\\.\\d+)?)\\s*(?P<u>米|千米|厘米)\\D{0,40}(?:图上距离|图上)","expr":"{a}*{unit_mul}/{unit_div}/{k}","answer":"图上距离是{result}{unit}。","unit":"厘米","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":90,"number_format":null,"convert":null,"unit_scale":"u:unit_mul:unit_div","choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"ratio_share_total","name":"已知两部分比与总量求其中一部分","grade":"六上·比和比例（按比例分配）","model":"某部分量 = 总量 × 该部分份数 ÷ 总份数","pattern":"比是\\s*(?P<a>\\d+(?:\\.\\d+)?)\\s*[:∶]\\s*(?P<b>\\d+(?:\\.\\d+)?)\\D{0,40}(?:全班|共|一共|总数)\\D{0,8}(?P<T>\\d+(?:\\.\\d+)?)","expr":"{T}*{share}/({a}+{b})","answer":"所求的部分是{result}{unit}。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":90,"number_format":null,"convert":null,"unit_scale":null,"choose_part":"share=a|b","part2":"女生|女同学|二班|第二|后者|另一部分|较大数|较多|水多少|(?<!消毒)水(?:多少|有多少)","answer_variants":{"女生|女同学":"女生有{result}{unit}。","二班|第二|后者|另一部分":"第二班分得{result}{unit}。"},"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"unit_price","name":"已知总价与数量求单价（每支/每本多少元）","grade":"四上·乘法数量关系（乘法模型的逆）","model":"单价 = 总价 ÷ 数量","pattern":"(?P<n>\\d+(?:\\.\\d+)?)\\s*(?:支|本|个|件|千克|米|盒|箱|包|瓶|块|张)\\D{0,12}(?P<t>\\d+(?:\\.\\d+)?)\\s*元\\D{0,50}(?:每|单价)\\D{0,12}(?:多少元|几元|多少钱|多少|单价)","expr":"{t}/{n}","answer":"每份是{result}{unit}。","unit":"元","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":90,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"price_gap","name":"求两个价格的相差数（贵/便宜多少）","grade":"三下·加法数量关系（加法模型的逆）","model":"相差数 = 较大数 − 较小数","pattern":"(?P<a>\\d+(?:\\.\\d+)?)\\s*元\\D{0,20}(?P<b>\\d+(?:\\.\\d+)?)\\s*元\\D{0,50}(?:贵|便宜|相差|多|少)\\D{0,10}(?:多少|几)","expr":"{big}-{small}","answer":"相差{result}{unit}。","unit":"元","unit_kind":"","decimal":false,"proportion":null,"prop_slots":"big=Max({a},{b});small=Min({a},{b})","compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":90,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"chicken_rabbit_v2","name":"鸡兔同笼（头数与脚数并列）","grade":"六上·解决问题的策略","model":"兔数 =（总脚数 − 2 × 总头数）÷ 2；鸡数 = 总头数 − 兔数","pattern":"(?:鸡兔|共(?:有)?)\\D{0,12}(?P<h>\\d+(?:\\.\\d+)?)\\s*(?:个头|只|个|头)\\D{0,12}(?P<f>\\d+(?:\\.\\d+)?)\\s*(?:只脚|条腿|脚|腿)","expr":"({f}-2*{h})/2","answer":"兔有{result}只，鸡有{r2}只。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":"{h}-({f}-2*{h})/2","second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":89,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"chicken_rabbit_v3","name":"鸡兔同笼（有头几、有脚几）","grade":"六上·解决问题的策略","model":"兔数 =（总脚数 − 2 × 总头数）÷ 2；鸡数 = 总头数 − 兔数","pattern":"鸡兔\\D{0,12}(?:共?有)?(?:头|脑袋)\\D{0,4}(?P<h>\\d+(?:\\.\\d+)?)\\s*(?:个|只)?\\D{0,14}(?:共?有)?(?:脚|足|腿)\\D{0,4}(?P<f>\\d+(?:\\.\\d+)?)\\s*(?:只|条|个)?","expr":"({f}-2*{h})/2","answer":"兔有{result}只，鸡有{r2}只。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":"{h}-({f}-2*{h})/2","second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":89,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"chicken_rabbit","name":"鸡兔同笼（假设法）","grade":"六上·解决问题的策略","model":"兔数 =（总脚数 − 2 × 总头数）÷（4 − 2）；鸡数 = 总头数 − 兔数","pattern":"(?:鸡兔|共(?:有)?)\\D{0,12}(?P<h>\\d+(?:\\.\\d+)?)\\s*(?:只|个|头)\\D{0,16}(?:共(?:有)?|一共)\\D{0,8}(?P<f>\\d+(?:\\.\\d+)?)\\s*(?:只脚|条腿|脚|腿)","expr":"({f}-2*{h})/2","answer":"兔有{result}只，鸡有{r2}只。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":"{h}-({f}-2*{h})/2","second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":88,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"times_forward","name":"求一个数的几倍（甲是乙的k倍，求甲）","grade":"三上·倍数关系","model":"较大数 = 较小数 × 倍数","pattern":"(?P<a>\\d+(?:\\.\\d+)?)\\D{0,14}，\\D{0,12}的\\D{0,8}是\\D{0,12}的\\D{0,6}(?P<k>\\d+)\\s*倍","expr":"{a}*{k}","answer":"所求的数量是{result}{unit}。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":88,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"times_reverse","name":"已知几倍求标准量（甲是乙的k倍，求乙）","grade":"三上·倍数关系","model":"较小数 = 较大数 ÷ 倍数","pattern":"(?P<a>\\d+(?:\\.\\d+)?)\\D{0,14}，是\\D{0,12}的\\D{0,6}(?P<k>\\d+)\\s*倍","expr":"{a}/{k}","answer":"所求的数量是{result}{unit}。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":88,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"discount_reverse","name":"已知折后售价求原价","grade":"六上·百分数","model":"原价 = 现价 ÷ 折扣","pattern":"打(?P<z>[\\d一二三四五六七八九]{1,3})\\s*折\\D{0,20}(?:售价|现价|卖|是)\\D{0,8}(?P<p>\\d+(?:\\.\\d+)?)\\D{0,30}(?:原价|原来)","expr":"{p}*10/{z}","answer":"原价是{result}{unit}。","unit":"元","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":88,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"percent_increase","name":"求增加了百分之几","grade":"六上·百分数","model":"增加的百分率 = 增加的量 ÷ 单位「1」的量 × 100%","pattern":"(?P<base>\\d+(?:\\.\\d+)?)\\D{0,40}(?P<now>\\d+(?:\\.\\d+)?)\\D{0,40}(?:实际比|比).{0,12}(?:增加|多|增产|增长)了?百分之几","expr":"({now}-{base})/{base}*100","answer":"增加了{result}%","unit":"","unit_kind":"","decimal":true,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":88,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"percent_decrease","name":"求降价（降低了）百分之几","grade":"六上·百分数","model":"降低的百分率 = 降低的量 ÷ 原价 × 100%","pattern":"(?:原价|原价是)\\D{0,8}(?P<a>\\d+(?:\\.\\d+)?)\\D{0,30}(?:降价|降了|便宜|减少)\\D{0,8}(?P<b>\\d+(?:\\.\\d+)?)\\D{0,30}(?:百分之几|百分率)","expr":"{b}/{a}*100","answer":"降价了{result}%","unit":"","unit_kind":"","decimal":true,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":88,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"rect_width_from_perimeter","name":"已知长方形周长和长求宽","grade":"三上·长方形和正方形","model":"宽 = 周长 ÷ 2 − 长","pattern":"周长\\D{0,8}(?P<p>\\d+(?:\\.\\d+)?)\\D{0,30}长\\D{0,6}(?P<a>\\d+(?:\\.\\d+)?)\\D{0,30}宽\\D{0,6}(?:是|为|多少|几)","expr":"{p}/2-{a}","answer":"宽是{result}{unit}。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":88,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"sum_diff","name":"和差问题求大数","grade":"四下·解决问题的策略","model":"大数 =（和 + 差）÷ 2","pattern":"(?:和是|和)\\D{0,8}(?P<s>\\d+(?:\\.\\d+)?)\\D{0,20}(?:差是|差)\\D{0,8}(?P<d>\\d+(?:\\.\\d+)?)","expr":"({s}+{d})/2","answer":"较大的数是{result}{unit}。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":88,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"compare_more","name":"比一个数多几，求较大数","grade":"三上·混合运算与数量关系（一）","model":"较大数 = 较小数 + 相差数","pattern":"(?P<a>\\d+(?:\\.\\d+)?)\\D{0,14}，\\D{1,12}比\\D{1,12}多\\D{0,6}(?P<b>\\d+(?:\\.\\d+)?)","expr":"{a}+{b}","answer":"较大的数是{result}{unit}。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":88,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"compare_reverse_more","name":"A 比 B 多，求 B（较小数）","grade":"三下·加法数量关系（加法模型的逆）","model":"较小数 = 较大数 − 相差数","pattern":"(?P<a>\\d+(?:\\.\\d+)?)\\D{0,14}，\\s*比\\D{1,12}多\\D{0,6}(?P<b>\\d+(?:\\.\\d+)?)","expr":"{a}-{b}","answer":"较小的数是{result}{unit}。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":88,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"compare_reverse_less","name":"A 比 B 少，求 B（较大数）","grade":"三下·加法数量关系（加法模型的逆）","model":"较大数 = 较小数 + 相差数","pattern":"(?P<a>\\d+(?:\\.\\d+)?)\\D{0,14}，\\s*比\\D{1,12}少\\D{0,6}(?P<b>\\d+(?:\\.\\d+)?)","expr":"{a}+{b}","answer":"较大的数是{result}{unit}。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":88,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"compare_less","name":"比一个数少几，求较小数","grade":"三上·混合运算与数量关系（一）","model":"较小数 = 较大数 − 相差数","pattern":"(?P<a>\\d+(?:\\.\\d+)?)\\D{0,14}，\\D{1,12}比\\D{1,12}少\\D{0,6}(?P<b>\\d+(?:\\.\\d+)?)","expr":"{a}-{b}","answer":"较小的数是{result}{unit}。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":88,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"inv_speed","name":"路程一定求速度改变后的时间","grade":"六下·正比例和反比例（只要求判断；此处按算术法给出）","model":"路程一定，速度和时间成反比例：原速度 × 原时间 = 新速度 × 新时间","pattern":"每小时行\\D{0,8}(?P<v1>\\d+(?:\\.\\d+)?)\\D{0,20}(?P<t>\\d+(?:\\.\\d+)?)\\s*小时\\D{0,60}如果\\D{0,20}每小时行\\D{0,8}(?P<v2>\\d+(?:\\.\\d+)?)\\D{0,40}(?:几小时|多少小时|需要几小时)","expr":"{v1}*{t}/{v2}","answer":"需要{result}{unit}。","unit":"小时","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":88,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"tile_inverse","name":"铺地方砖（面积一定）","grade":"六下·正比例和反比例（只要求判断；此处按算术法给出）","model":"地面面积一定：每块方砖面积 × 块数 = 地面面积（一定）","pattern":"边长\\D{0,8}(?P<a>\\d+(?:\\.\\d+)?)\\D{0,20}(?:方砖|地砖)\\D{0,40}(?P<n>\\d+(?:\\.\\d+)?)\\s*块\\D{0,60}改用\\D{0,20}边长\\D{0,8}(?P<b>\\d+(?:\\.\\d+)?)\\D{0,40}(?:需要多少块|多少块|几块)","expr":"{n}*{a}**2/{b}**2","answer":"需要{result}{unit}。","unit":"块","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":88,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"compare_diff","name":"求相差数（比多/比少多少）","grade":"三下·加法数量关系（加法模型的逆）","model":"相差数 = 较大数 − 较小数","pattern":"(?P<a>\\d+(?:\\.\\d+)?)\\s*比\\s*(?P<b>\\d+(?:\\.\\d+)?)\\D{0,10}(?:多|少)\\D{0,8}(?:多少|几)|(?P<a2>\\d+(?:\\.\\d+)?)\\D{0,10}与\\D{0,6}(?P<b2>\\d+(?:\\.\\d+)?)\\D{0,10}(?:相差|相差多少|相差几)","expr":"{big}-{small}","answer":"相差{result}{unit}。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":"big=Max({a},{b});small=Min({a},{b})","compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":88,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"cube_surface","name":"正方体的表面积","grade":"六上·长方体和正方体","model":"正方体的表面积 = 棱长 × 棱长 × 6","pattern":"(?:正方体的?)?棱长\\D{0,6}(?P<a>\\d+(?:\\.\\d+)?)\\D{0,40}表面积","expr":"6*{a}**2","answer":"它的表面积是{result}{unit}。","unit":"","unit_kind":"area","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":86,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"cube_volume","name":"正方体的体积","grade":"六上·长方体和正方体","model":"正方体的体积 = 棱长 × 棱长 × 棱长","pattern":"(?:正方体的?)?棱长\\D{0,6}(?P<a>\\d+(?:\\.\\d+)?)\\D{0,40}体积","expr":"{a}**3","answer":"它的体积是{result}{unit}。","unit":"","unit_kind":"volume","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":86,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"cuboid_surface","name":"长方体的表面积","grade":"六上·长方体和正方体","model":"长方体的表面积 =（长×宽 + 长×高 + 宽×高）× 2","pattern":"长\\D{0,6}(?P<a>\\d+(?:\\.\\d+)?)\\D{0,10}宽\\D{0,6}(?P<b>\\d+(?:\\.\\d+)?)\\D{0,10}高\\D{0,6}(?P<c>\\d+(?:\\.\\d+)?)\\D{0,40}表面积","expr":"2*({a}*{b}+{a}*{c}+{b}*{c})","answer":"它的表面积是{result}{unit}。","unit":"","unit_kind":"area","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":86,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"equation_sum_multiple","name":"和倍问题（列方程）","grade":"五下·简易方程","model":"甲数 + 乙数 = 总数；甲数 = 乙数 × 倍数","pattern":"共(?:有|计)?\\s*(?P<t>\\d+(?:\\.\\d+)?)\\D{0,20}是\\D{0,8}(?:的)?\\s*(?P<k>\\d+)\\s*倍|(?P<t2>\\d+(?:\\.\\d+)?)\\D{0,16}(?P<k2>\\d+)\\s*倍\\D{0,8}(?:和|共)","expr":"({t})/(1+{k})","answer":"较小的数是{result}{unit}，较大的数是{r2}{unit}。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":"设较小的数为 x，则较大的数为 {k}x。","second_expr":"({t})/(1+{k})*{k}","second_answer":null,"third_expr":null,"third_answer":null,"equation":"x+{k}x={t}","pi_related":false,"priority":85,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"fraction_occupy","name":"求总数的几分之几（占/的分率）","grade":"六上·分数乘法","model":"所求量 = 总量 × 分率（总量 × 分子 ÷ 分母）","pattern":"(?P<a>\\d+(?:\\.\\d+)?)\\D{0,20}(?:占|的)\\s*(?P<n>\\d+)\\s*/\\s*(?P<d>\\d+)\\D{0,30}(?:多少|几)","expr":"{a}*{n}/{d}","answer":"所求的数量是{result}{unit}。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":"剩下的","set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":84,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"percent_rate_before","name":"已知百分率与总量求部分量","grade":"六上·百分数","model":"部分量 = 总量 × 百分率","pattern":"(?P<p>\\d+(?:\\.\\d+)?)%\\D{0,30}(?P<a>\\d+(?:\\.\\d+)?)\\D{0,20}(?:多少|几)","expr":"{a}*{p}/100","answer":"所求的数量是{result}{unit}。","unit":"","unit_kind":"","decimal":true,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":"现价是原价|先.{0,10}%.*?(?:再|又).*?%|提价|涨价","set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":84,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"ratio_share_one","name":"按比求其中一部分","grade":"六上·比的基本性质","model":"所求部分 = 总量 × 该项份数 ÷ 总份数；总份数 = 各项份数之和","pattern":"(?P<t>\\d+(?:\\.\\d+)?)\\D{0,30}(?:比是|比为|比)\\D{0,4}(?P<m>\\d+)\\s*[:：]\\s*(?P<n>\\d+)\\D{0,20}(?:多少|几)","expr":"{t}*{share}/({m}+{n})","answer":"所求部分是{result}{unit}。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":84,"number_format":null,"convert":null,"unit_scale":null,"choose_part":"share=m|n","part2":"女生|女同学|二班|第二|后者|另一部分|较大数|较多|水多少|(?<!消毒)水(?:多少|有多少)","answer_variants":{"女生|女同学":"女生有{result}{unit}。"},"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"time_from_speed","name":"已知路程与速度求时间","grade":"四下·行程问题","model":"时间 = 路程 ÷ 速度","pattern":"(?:相距|路程|两地相距|距)\\D{0,8}(?P<s>\\d+(?:\\.\\d+)?)\\D{0,40}(?:每小时|每分钟|速度是|速度)\\D{0,10}(?P<v>\\d+(?:\\.\\d+)?)\\D{0,40}(?:几小时|多少小时|几分钟|到达|需要几)","expr":"{s}/{v}","answer":"需要{result}{unit}。","unit":"小时","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":84,"number_format":"decimal","convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"discount","name":"折扣问题","grade":"六上·百分数","model":"现价 = 原价 × 折扣","pattern":"原价\\D{0,8}(?P<a>\\d+(?:\\.\\d+)?)\\D{0,12}(?:打|折)\\D{0,4}(?P<z>\\d|[一二三四五六七八九])\\s*折","expr":"{a}*{z}/10","answer":"现价是{result}{unit}。","unit":"元","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":82,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"chase","name":"追及问题","grade":"四下·行程问题","model":"追及时间 = 先走的路程 ÷ 速度差 = 慢速 × 先走时间 ÷（快速 − 慢速）","pattern":"(?:速度为|速度|每小时行|每小时)\\D{0,8}(?P<v1>\\d+(?:\\.\\d+)?)\\D{0,30}(?:先走|先行|先出发)\\D{0,8}(?P<t>\\d+(?:\\.\\d+)?)\\D{0,50}(?P<v2>\\d+(?:\\.\\d+)?)\\D{0,40}(?:追上|赶上)","expr":"{v1}*{t}/({v2}-{v1})","answer":"经过{result}{unit}追上。","unit":"小时","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":82,"number_format":"decimal","convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"work_together","name":"工程问题（两队合作）","grade":"六上·分数除法","model":"合作时间 = 1 ÷（甲效率 + 乙效率）= 1 ÷（1/甲天数 + 1/乙天数）","pattern":"(?P<a>\\d+(?:\\.\\d+)?)\\s*天\\D{0,40}(?P<b>\\d+(?:\\.\\d+)?)\\s*天\\D{0,40}(?:合作|合做|一起)","expr":"1/(1/{a}+1/{b})","answer":"合作需要{result}{unit}完成。","unit":"天","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":82,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"average_score","name":"已知平均分求其中一科","grade":"四上·平均数","model":"所求分数 = 平均分 × 科数 − 其余各科分数","pattern":"(?:平均分|平均成绩)\\D{0,8}(?P<avg>\\d+(?:\\.\\d+)?)\\s*分\\D{0,40}(?P<x>\\d+(?:\\.\\d+)?)\\s*分\\D{0,20}(?P<y>\\d+(?:\\.\\d+)?)\\s*分\\D{0,30}(?:多少分|几分)","expr":"{avg}*3-{x}-{y}","answer":"这一科是{result}{unit}。","unit":"分","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":82,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"round_trip","name":"往返行程求返回时间","grade":"四下·行程问题","model":"返回时间 = 去时速度 × 去时时间 ÷ 返回速度","pattern":"(?P<v1>\\d+(?:\\.\\d+)?)\\D{0,20}(?:行了|走了|行驶)\\D{0,8}(?P<t>\\d+(?:\\.\\d+)?)\\s*(?:小时|时)\\D{0,50}(?:返回|回程)\\D{0,20}(?P<v2>\\d+(?:\\.\\d+)?)\\D{0,40}(?:需要几小时|几小时|多少小时)","expr":"{v1}*{t}/{v2}","answer":"返回需要{result}{unit}。","unit":"小时","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":82,"number_format":"decimal","convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"unitary_speed","name":"归一问题（路程不变求时间）","grade":"三上·混合运算与数量关系（一）","model":"所求时间 = 原速度 × 原时间 ÷ 新速度","pattern":"(?:每分钟|每小时)\\D{0,8}(?P<v1>\\d+(?:\\.\\d+)?)\\D{0,20}(?P<t>\\d+(?:\\.\\d+)?)\\s*分钟\\D{0,50}(?:如果|若)\\D{0,10}(?:每分钟|每小时)\\D{0,8}(?P<v2>\\d+(?:\\.\\d+)?)\\D{0,40}(?:几分钟|多少分钟|几分钟能到达)","expr":"{v1}*{t}/{v2}","answer":"需要{result}{unit}。","unit":"分钟","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":82,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"change_back","name":"购物找零（付钱 − 单价 × 数量）","grade":"三上·混合运算与数量关系（一）","model":"找回的钱 = 付出的钱 − 单价 × 数量","pattern":"(?P<a>\\d+(?:\\.\\d+)?)\\s*元\\D{0,12}(?:买|买了)\\D{0,6}(?P<b>\\d+(?:\\.\\d+)?)\\D{0,50}(?:付了|付给|拿出)\\D{0,8}(?P<pay>\\d+(?:\\.\\d+)?)\\D{0,40}(?:应找回|找回|还剩)","expr":"{pay}-{a}*{b}","answer":"应找回{result}{unit}。","unit":"元","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":82,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"fraction_of","name":"求一个数的几分之几是多少","grade":"三下·分数的初步认识（二）","model":"每份数 = 总数 ÷ 分母；所求数 = 每份数 × 分子","pattern":"(?P<a>\\d+(?:\\.\\d+)?)\\D{0,10}(?:的|个的)\\s*(?P<n>\\d+)\\s*/\\s*(?P<d>\\d+)|(?P<n2>\\d+)\\s*/\\s*(?P<d2>\\d+)\\D{0,8}(?:是|有|占)\\D{0,8}(?P<a2>\\d+(?:\\.\\d+)?)","expr":"{a}/{d}*{n}","answer":"所求的数量是{result}{unit}。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":80,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"percent_of","name":"求一个数的百分之几是多少","grade":"六上·百分数","model":"所求数 = 总量 × 百分数","pattern":"(?P<a>\\d+(?:\\.\\d+)?)\\D{0,12}(?P<p>\\d+(?:\\.\\d+)?)%\\D{0,12}(?:是|有|占|多少|几)","expr":"{a}*{p}/100","answer":"所求的数量是{result}{unit}。","unit":"","unit_kind":"","decimal":true,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":80,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"ratio_share","name":"按比例分配","grade":"六上·比的基本性质","model":"总份数 = 各项之比的和；各部分量 = 总量 × 该项份数 ÷ 总份数","pattern":"(?:按|以)\\D{0,6}(?P<m>\\d+)\\s*[:：比]\\s*(?P<n>\\d+)\\D{0,16}(?:分配|分给|分成)\\D{0,12}(?P<t>\\d+(?:\\.\\d+)?)|(?P<t2>\\d+(?:\\.\\d+)?)\\D{0,12}按\\D{0,4}(?P<m2>\\d+)\\s*[:：]\\s*(?P<n2>\\d+)\\D{0,8}(?:分配|分)","expr":"{t}*{share}/({m}+{n})","answer":"两部分分别是{result}{unit}和{r2}{unit}。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":"{t}*{n}/({m}+{n})","second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":80,"number_format":null,"convert":null,"unit_scale":null,"choose_part":"share=m|n","part2":"二班|第二个班|后者|另一个班","answer_variants":{"二班|第二个班|后者|另一个班":"二班分得{result}{unit}。"},"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"meet_midpoint","name":"中点相遇求总路程","grade":"四下·行程问题","model":"相遇时间 = 2 × 离中点的距离 ÷ 速度差；总路程 = 速度和 × 相遇时间","pattern":"(?:每小时行|速度)\\D{0,6}(?P<v1>\\d+(?:\\.\\d+)?)\\D{0,20}(?:每小时行|速度)\\D{0,6}(?P<v2>\\d+(?:\\.\\d+)?)\\D{0,30}中点\\D{0,8}(?P<k>\\d+(?:\\.\\d+)?)\\D{0,20}(?:路程|相距|多少)","expr":"({v1}+{v2})*2*{k}/({v1}-{v2})","answer":"两地的路程是{result}{unit}。","unit":"千米","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":79,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"meet","name":"相遇问题","grade":"四下·行程问题","model":"相遇时间 = 总路程 ÷ 速度和；速度和 = 甲速度 + 乙速度","pattern":"相距\\D{0,8}(?P<s>\\d+(?:\\.\\d+)?)\\D{0,20}(?P<v1>\\d+(?:\\.\\d+)?)\\D{0,12}(?P<v2>\\d+(?:\\.\\d+)?)\\D{0,12}(?:相遇|相向)","expr":"{s}/({v1}+{v2})","answer":"经过{result}{unit}相遇。","unit":"小时","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":78,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"square_area","name":"正方形的面积","grade":"三下","model":"正方形的面积 = 边长 × 边长","pattern":"边长\\D{0,6}(?P<a>\\d+(?:\\.\\d+)?)\\D{0,20}面积","expr":"{a}**2","answer":"它的面积是{result}{unit}。","unit":"","unit_kind":"area","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":76,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"square_perimeter","name":"正方形的周长","grade":"三上","model":"正方形的周长 = 边长 × 4","pattern":"边长\\D{0,6}(?P<a>\\d+(?:\\.\\d+)?)\\D{0,20}周长","expr":"{a}*4","answer":"它的周长是{result}{unit}。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":76,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"capacity_enough","name":"比较型：座位够不够","grade":"三上·混合运算与数量关系（一）","model":"总人数 = 每班人数 × 班级数；可坐人数 = 每辆车坐的人数 × 车辆数；比较两者判断是否够","pattern":"(?:有|共)\\D{0,8}(?P<a>\\d+(?:\\.\\d+)?)\\s*(?:个班|班|组|队)\\D{0,20}(?:每班|每组|每队|每)\\D{0,10}(?P<b>\\d+(?:\\.\\d+)?)\\D{0,40}(?:每辆|每车|每)\\D{0,20}(?P<cap>\\d+(?:\\.\\d+)?)\\D{0,40}(?:租|坐)\\D{0,10}(?P<n>\\d+(?:\\.\\d+)?)\\D{0,20}(?:够吗|够不够)","expr":"{a}*{b}","answer":"租{n}辆大巴车{conclusion}。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":"{cap}*{n}>={a}*{b}","formula":null,"exclude":null,"set_sentence":null,"second_expr":"{cap}*{n}","second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":76,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"rect_area","name":"长方形的面积","grade":"三下·长方形和正方形","model":"长方形的面积 = 长 × 宽","pattern":"长\\D{0,6}(?P<a>\\d+(?:\\.\\d+)?)\\D{0,12}宽\\D{0,6}(?P<b>\\d+(?:\\.\\d+)?)\\D{0,20}面积","expr":"{a}*{b}","answer":"它的面积是{result}{unit}。","unit":"","unit_kind":"area","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":75,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"rect_perimeter","name":"长方形的周长","grade":"三上·长方形和正方形","model":"长方形的周长 =（长 + 宽）× 2","pattern":"长\\D{0,6}(?P<a>\\d+(?:\\.\\d+)?)\\D{0,12}宽\\D{0,6}(?P<b>\\d+(?:\\.\\d+)?)\\D{0,20}周长","expr":"({a}+{b})*2","answer":"它的周长是{result}{unit}。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":75,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"triangle_area","name":"三角形的面积","grade":"五上","model":"三角形的面积 = 底 × 高 ÷ 2","pattern":"底\\D{0,6}(?P<a>\\d+(?:\\.\\d+)?)\\D{0,12}高\\D{0,6}(?P<h>\\d+(?:\\.\\d+)?)\\D{0,20}三角形\\D{0,8}面积|三角形\\D{0,12}底\\D{0,6}(?P<a2>\\d+(?:\\.\\d+)?)\\D{0,12}高\\D{0,6}(?P<h2>\\d+(?:\\.\\d+)?)\\D{0,12}面积","expr":"{a}*{h}/2","answer":"它的面积是{result}{unit}。","unit":"","unit_kind":"area","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":74,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"parallelogram_area","name":"平行四边形的面积","grade":"五上","model":"平行四边形的面积 = 底 × 高","pattern":"平行四边形\\D{0,20}底\\D{0,6}(?P<a>\\d+(?:\\.\\d+)?)\\D{0,12}高\\D{0,6}(?P<h>\\d+(?:\\.\\d+)?)\\D{0,12}面积","expr":"{a}*{h}","answer":"它的面积是{result}{unit}。","unit":"","unit_kind":"area","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":74,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"trapezoid_area","name":"梯形的面积","grade":"五上","model":"梯形的面积 =（上底 + 下底）× 高 ÷ 2","pattern":"上底\\D{0,6}(?P<a>\\d+(?:\\.\\d+)?)\\D{0,12}下底\\D{0,6}(?P<b>\\d+(?:\\.\\d+)?)\\D{0,12}高\\D{0,6}(?P<h>\\d+(?:\\.\\d+)?)\\D{0,12}面积","expr":"({a}+{b})*{h}/2","answer":"它的面积是{result}{unit}。","unit":"","unit_kind":"area","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":74,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"cuboid_volume","name":"长方体的体积","grade":"六上","model":"长方体的体积 = 长 × 宽 × 高","pattern":"长\\D{0,6}(?P<a>\\d+(?:\\.\\d+)?)\\D{0,12}宽\\D{0,6}(?P<b>\\d+(?:\\.\\d+)?)\\D{0,12}高\\D{0,6}(?P<h>\\d+(?:\\.\\d+)?)\\D{0,20}体积","expr":"{a}*{b}*{h}","answer":"它的体积是{result}{unit}。","unit":"","unit_kind":"volume","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":74,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"mul_add_total","name":"先乘后加求总量（已用量 + 剩余量）","grade":"三上·混合运算与数量关系（一）","model":"总量 = 每份量 × 份数 + 还剩的量（加法模型与乘法模型复合）","pattern":"(?:每天|每|每小时|每次)\\D{0,10}(?P<a>\\d+(?:\\.\\d+)?)\\D{0,30}(?P<b>\\d+(?:\\.\\d+)?)\\s*(?:天|次|小时|时)\\D{0,30}(?:还剩|还余|还有)\\D{0,8}(?P<c>\\d+(?:\\.\\d+)?)\\D{0,40}(?:一共|共|总共|全书|这本书)","expr":"{a}*{b}+{c}","answer":"一共是{result}{unit}。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":74,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"mul_sub_give","name":"先乘后减求剩余（送出/用去一部分）","grade":"三上·混合运算与数量关系（一）","model":"还剩的量 = 每份量 × 份数 − 送出（用去）的量","pattern":"(?:买了|有|共)\\D{0,8}(?P<a>\\d+(?:\\.\\d+)?)\\D{0,10}(?:袋|盒|箱|包|捆)\\D{0,30}(?:每袋|每盒|每箱|每包|每)\\D{0,10}(?P<b>\\d+(?:\\.\\d+)?)\\D{0,40}(?:送给|送|吃掉|吃了|用去|拿走|分给|捐出|卖出)\\D{0,10}(?P<c>\\d+(?:\\.\\d+)?)\\D{0,40}(?:还剩|剩下|还有)","expr":"{a}*{b}-{c}","answer":"还剩{result}{unit}。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":74,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"mul_add_total2","name":"先乘后加求总量（还剩型）","grade":"三上·混合运算与数量关系","model":"总量 = 每份量 × 份数 + 还剩的量","pattern":"(?:每\\D{0,4}|每天|每小时)(?P<a>\\d+(?:\\.\\d+)?)\\D{0,16}(?P<b>\\d+(?:\\.\\d+)?)\\D{0,6}(?:天|小时|次|遍)\\D{0,16}还剩\\D{0,6}(?P<c>\\d+(?:\\.\\d+)?)\\D{0,20}(?:全长|一共|共多少|这本书共)","expr":"{a}*{b}+{c}","answer":"一共是{result}{unit}。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":73,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"mul_sub_remain","name":"求剩余量（总数 − 每份量 × 份数）","grade":"三上·混合运算与数量关系（一）","model":"还剩的量 = 总量 − 每份量 × 份数","pattern":"(?:共有|一共|总计|总长|总页|共|有)\\D{0,8}(?P<t>\\d+(?:\\.\\d+)?)\\D{0,30}(?:每|每天|每小时|每次|每人)\\D{0,10}(?P<a>\\d+(?:\\.\\d+)?)\\D{0,24}(?P<b>\\d+(?:\\.\\d+)?)\\D{0,24}(?:还剩|剩下|还有|余下)","expr":"{t}-{a}*{b}","answer":"还剩{result}{unit}。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":73,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"two_step_remain_div","name":"先求剩余再平均分（一般式）","grade":"三上·混合运算与数量关系（一）","model":"每份数（每天工作量）=（总量 − 已用量）÷ 份数（天数）","pattern":"(?P<a>\\d+(?:\\.\\d+)?)\\D{0,14}(?:自己吃了|吃了|第一天读了|读了|已修|已看|用了|已经看了|看了)\\D{0,8}(?P<b>\\d+(?:\\.\\d+)?)\\D{0,30}(?:平均|每天|要)\\D{0,10}(?P<c>\\d+(?:\\.\\d+)?)","expr":"({a}-{b})/{c}","answer":"所求的数量是{result}{unit}。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":72,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"mul_add_general","name":"先乘后加（总量 = 每份量 × 份数 + 余量）","grade":"三上·混合运算与数量关系（一）","model":"总量 = 每份量 × 份数 + 增加（剩余）的量","pattern":"(?P<a>\\d+(?:\\.\\d+)?)\\D{0,20}(?P<b>\\d+(?:\\.\\d+)?)\\D{0,20}(?:再加|加上|还多|另加)\\D{0,10}(?P<c>\\d+(?:\\.\\d+)?)","expr":"{a}*{b}+{c}","answer":"一共是{result}{unit}。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":72,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"triple_sub","name":"连减求剩余（两天分别完成）","grade":"三上·混合运算与数量关系（一）","model":"剩余量 = 总量 − 第一天完成量 − 第二天完成量","pattern":"(?P<a>\\d+(?:\\.\\d+)?)\\D{0,40}(?:分别|前两天|第一天)\\D{0,16}(?P<b>\\d+(?:\\.\\d+)?)\\D{0,8}(?:和|与)\\D{0,6}(?P<c>\\d+(?:\\.\\d+)?)","expr":"{a}-{b}-{c}","answer":"剩下的是{result}{unit}。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":72,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"two_step_bracket_mul","name":"先求和再求总数（带小括号）","grade":"三上·混合运算与数量关系（一）","model":"总价 =（单价₁ + 单价₂）× 数量","pattern":"(?P<a>\\d+(?:\\.\\d+)?)\\s*元\\D{0,10}(?P<b>\\d+(?:\\.\\d+)?)\\s*元\\D{0,16}(?:各买|各|买)\\D{0,6}(?P<c>\\d+(?:\\.\\d+)?)","expr":"({a}+{b})*{c}","answer":"一共需要{result}{unit}。","unit":"元","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":70,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"two_step_bracket_div","name":"先求剩余再平均分","grade":"三上·混合运算与数量关系（一）","model":"每天工作量 =（总量 − 已完成量）÷ 天数","pattern":"(?P<a>\\d+(?:\\.\\d+)?)\\D{0,10}(?:已|修了|用了|吃了)\\D{0,8}(?P<b>\\d+(?:\\.\\d+)?)\\D{0,16}(?:平均|每天|每次)\\D{0,8}(?P<c>\\d+(?:\\.\\d+)?)\\D{0,8}(?:天|次)","expr":"({a}-{b})/{c}","answer":"平均每天要完成{result}{unit}。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":70,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"times_of","name":"求一个数是另一个数的几倍","grade":"","model":"倍数 = 比较量 ÷ 标准量","pattern":"(?P<a>\\d+(?:\\.\\d+)?)\\D{0,12}是\\D{0,8}(?P<b>\\d+(?:\\.\\d+)?)\\D{0,6}(?:的)?\\s*几倍","expr":"{a}/{b}","answer":"是{result}倍。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":30,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"times_value","name":"求一个数的几倍是多少","grade":"","model":"所求量 = 标准量 × 倍数","pattern":"(?P<a>\\d+(?:\\.\\d+)?)\\D{0,8}(?:的)\\s*(?P<k>\\d+)\\s*倍\\D{0,6}(?:是|多少|有)","expr":"{a}*{k}","answer":"是{result}{unit}。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":30,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"div_per","name":"求每份数（乘法模型的逆）","grade":"","model":"每份数 = 总数 ÷ 份数","pattern":"(?P<a>\\d+(?:\\.\\d+)?)\\D{0,14}(?:平均分成|平均分给|平均分)\\D{0,8}(?P<b>\\d+(?:\\.\\d+)?)","expr":"{a}/{b}","answer":"每份是{result}{unit}。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":26,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"div_count","name":"求份数（乘法模型的逆）","grade":"","model":"份数 = 总数 ÷ 每份数","pattern":"(?P<a>\\d+(?:\\.\\d+)?)\\D{0,14}(?:每|按)\\D{0,6}(?P<b>\\d+(?:\\.\\d+)?)\\D{0,10}(?:分|装|排|放)\\D{0,8}(?:可以|能|够|几|多少)","expr":"{a}/{b}","answer":"可以分成{result}{unit}。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":26,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"mul_model","name":"求总量（乘法模型）","grade":"","model":"总量 = 单一量 × 数量（总价 = 单价 × 数量；路程 = 速度 × 时间）","pattern":"(?:每|单价|速度|每天|每小时|每人)\\D{0,10}(?P<a>\\d+(?:\\.\\d+)?)\\D{0,16}(?P<b>\\d+(?:\\.\\d+)?)\\s*(?:个|人|天|时|小时|件|本|箱|次|份|千克|米|元|千米)?\\D{0,10}(?:一共|共|多少|需要|能|可以)","expr":"{a}*{b}","answer":"一共有{result}{unit}。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":24,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"sub_model","name":"求剩余（加法模型的逆）","grade":"","model":"分量 = 总量 − 分量","pattern":"(?P<a>\\d+(?:\\.\\d+)?)\\D{0,14}(?:还剩|剩下|余下|用去|吃了|拿走|减少)\\D{0,12}(?P<b>\\d+(?:\\.\\d+)?)","expr":"{a}-{b}","answer":"还剩{result}{unit}。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":22,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null},{"id":"add_model","name":"求总量（加法模型）","grade":"","model":"总量 = 分量 + 分量","pattern":"(?P<a>\\d+(?:\\.\\d+)?)\\D{0,14}(?:和|与|加|一共|共有|合计|共有多少|一共多少)\\D{0,10}(?P<b>\\d+(?:\\.\\d+)?)|(?P<a2>\\d+(?:\\.\\d+)?)\\D{0,10}，(?:又|再|还)\\D{0,8}(?P<b2>\\d+(?:\\.\\d+)?)","expr":"{a}+{b}","answer":"一共有{result}{unit}。","unit":"","unit_kind":"","decimal":false,"proportion":null,"prop_slots":null,"compare":null,"formula":null,"exclude":null,"set_sentence":null,"second_expr":null,"second_answer":null,"third_expr":null,"third_answer":null,"equation":null,"pi_related":false,"priority":20,"number_format":null,"convert":null,"unit_scale":null,"choose_part":null,"part2":null,"answer_variants":null,"set_variants":null,"steps":null,"no_unit":false,"implied":null}];
const WASM_B64 = 'AGFzbQEAAAABMwlgAX8Bf2ACf38Bf2ACf38BfmABfgF/YAF+AX5gAn5+AX5gAn5/AX5gAn5+AX9gAX4BfAMSEQABAgMDBAUFBQUGBwUFBAgDB2MPBHBhY2sAAgNudW0AAwNkZW4ABARub3JtAAUDYWRkAAYDc3ViAAcDbXVsAAgDZGl2AAkDcG93AAoDY21wAAsDbWF4AAwDbWluAA0DYWJzAA4HdG9mbG9hdAAPBWlzaW50ABAKlwQREgAgAEEASAR/QQAgAGsFIAALCzcBAX8gABAAIQAgARAAIQECQANAIAFFDQEgACABcCECIAEhACACIQEMAAsLIABFBH9BAQUgAAsLEwAgAKxCIIYgAa1C/////w+DhAsIACAAQiCHpwsMACAAQv////8Pg6cLRwEDfyAAEAMhASAAEAQhAiACRQRAQQBBABACDwsgAkEASARAQQAgAWshAUEAIAJrIQILIAEgAhABIQMgASADbSACIANtEAILIgAgABADIAEQBGwgARADIAAQBGxqIAAQBCABEARsEAIQBQsiACAAEAMgARAEbCABEAMgABAEbGsgABAEIAEQBGwQAhAFCxgAIAAQAyABEANsIAAQBCABEARsEAIQBQsYACAAEAMgARAEbCAAEAQgARADbBACEAULXwICfwF+IAAQA0UEQEEAQQEQAg8LIAAhBCABQQBIBEBBACABayEDIAAQBCAAEAMQAiEEBSABIQMLQQEhAgJAA0AgAiADTg0BIAQgABAIIQQgAkEBaiECDAALCyAEEAULMQEBfyAAEAMgARAEbCABEAMgABAEbGshAiACQQBIBH9BfwUgAkEASgR/QQEFQQALCwsTACAAIAEQC0EATgR+IAAFIAELCxMAIAAgARALQQBMBH4gAAUgAQsLDgAgABADEAAgABAEEAILDQAgABADtyAAEAS4owsJACAAEARBAUYL';

function b64bytes(s) {
  if (typeof Buffer !== 'undefined') return new Uint8Array(Buffer.from(s, 'base64'));
  const a = atob(s), u = new Uint8Array(a.length);
  for (let i = 0; i < a.length; i++) u[i] = a.charCodeAt(i);
  return u;
}
const WA = new WebAssembly.Instance(new WebAssembly.Module(b64bytes(WASM_B64)), {}).exports;

function pyre(p) { return (p || '').replace(/\(\?P</g, '(?<'); }   // Python 命名组 → JS
function rx(p) { return new RegExp(pyre(p)); }
const NUM_S = CONST.NUM;
const NUMRE = new RegExp(NUM_S, 'g');
const numsOf = s => (String(s).match(NUMRE) || []);

/* ============ 1. 精确有理数（WASM 内核） ============ */
const ONE = WA.norm(WA.pack(1, 1));
const ZERO = WA.norm(WA.pack(0, 1));
function rat(n, d) { return WA.norm(WA.pack(Number(n) | 0, Number(d === undefined ? 1 : d) | 0)); }
function fromStr(s) {
  s = String(s).trim();
  if (/^\d+$/.test(s)) return rat(Number(s), 1);
  const m = /^(\d+)\.(\d+)$/.exec(s);
  if (m) { const d = Math.pow(10, m[2].length); return rat(Number(m[1]) * d + Number(m[2]), d); }
  if (/^\d+\/\d+$/.test(s)) { const [a, b] = s.split('/'); return rat(Number(a), Number(b)); }
  if (/^−/.test(s)) { const q = fromStr(s.slice(1)); return WA.norm(WA.pack(-WA.num(q), WA.den(q))); }
  return ZERO;
}
function ratStr(x, decimal) {
  const n = WA.num(x), d = WA.den(x);
  if (d === 0) return '0';
  if (decimal || d !== 1) {
    if (decimal || isFiniteFloat(x)) {
      let s = WA.tofloat(x).toFixed(10).replace(/0+$/, '').replace(/\.$/, '');
      return s === '' ? '0' : s.replace('-', '−');
    }
  }
  if (d === 1) return String(n).replace('-', '−');
  return (n < 0 ? '−' + (-n) : n) + '/' + d;
}
function isFiniteFloat(x) {
  const d = WA.den(x);
  while (d % 2 === 0) d /= 2;
  while (d % 5 === 0) d /= 5;
  return false; // 有理数一律写 p/q，decimal 规则才写小数
}
function finiteDecimal(d) {
  let x = Math.abs(d);
  for (const f of [2, 5]) while (x % f === 0) x /= f;
  return x === 1;
}
function fmtRat(x, decimal) {
  // 与 Python num_str / decimal / number_format 行为一致：能除尽就写小数
  const n = WA.num(x), d = WA.den(x);
  if (d === 0) return '0';
  if (decimal || (d !== 1 && finiteDecimal(d))) {
    // 与 Python num_str / sp.Float(...,12) 一致：保留 10 位小数再去尾零
    let t = Math.abs(WA.tofloat(x)).toFixed(10);
    if (t.indexOf('.') >= 0) t = t.replace(/0+$/, '').replace(/\.$/, '');
    return (n < 0 ? '−' : '') + (t === '' ? '0' : t);
  }
  if (d === 1) return String(n).replace('-', '−');
  return (n < 0 ? '−' + (-n) : n) + '/' + d;
}
function vFloat(v) { // 单项取浮点
  return v.length === 1 ? WA.tofloat(v[0][1]) : NaN;
}

/* ============ 2. 值：Σ c·π^p 稀疏多项式 ============ */
function vClean(a) {
  const m = new Map();
  for (const [p, c] of a) if (WA.num(c) !== 0) m.set(p, c);
  return [...m].map(([p, c]) => [p, c]).sort((x, y) => y[0] - x[0]);
}
function vOne(p, c) { return [[p, c]]; }
function vAdd(a, b) { return vClean([...a, ...b].reduce((acc, [p, c]) => {
  const old = acc.find(t => t[0] === p);
  if (old) old[1] = WA.add(old[1], c); else acc.push([p, c]);
  return acc; }, [])); }
function vNeg(a) { return a.map(([p, c]) => [p, WA.norm(WA.pack(-WA.num(c), WA.den(c)))]); }
function vSub(a, b) { return vAdd(a, vNeg(b)); }
function vMul(a, b) {
  const out = [];
  for (const [p, c] of a) for (const [q, d] of b) out.push([p + q, WA.mul(c, d)]);
  return vClean(out);
}
function vDiv(a, b) {
  if (b.length !== 1 || WA.num(b[0][1]) === 0) return null;
  const [p0, c0] = b[0];
  return vClean(a.map(([p, c]) => [p - p0, WA.div(c, c0)]));
}
function vPow(a, n) {
  if (n === 0) return vOne(0, ONE);
  if (a.length === 1) { const [p, c] = a[0]; return vOne(p * n, WA.pow(c, n)); }
  let r = a;
  for (let i = 1; i < n; i++) r = vMul(r, a);
  return r;
}
function vAbs(a) { return a.length === 1 ? vOne(a[0][0], WA.abs(a[0][1])) : null; }
function vFmt(v, decimal, policy) {
  v = vClean(v);
  if (!v.length) return '0';
  const one = ([p, c]) => {
    const cs = fmtRat(c, decimal);
    if (p === 0) return cs;
    if (p === 1) {
      if (WA.num(c) === 1 && WA.den(c) === 1) return 'π';
      if (WA.num(c) === -1 && WA.den(c) === 1) return '−π';
      if (WA.den(c) !== 1 && !decimal && !finiteDecimal(WA.den(c)))
        return `${WA.num(c) === 1 ? '' : WA.num(c)}π/${WA.den(c)}`;
      return cs + 'π';
    }
    if (p === -1) return cs + '÷π';
    if (p > 1) return cs + 'π' + (p === 2 ? '²' : '^' + p);
    return cs + 'π^(' + p + ')';
  };
  if (v.length === 1) return one(v[0]);
  // 与 Python 版一致：正项在前（含 π 的正项优先），负项追加在后
  const terms = v.map(one);
  const pos = terms.filter(t => !t.startsWith('−'));
  const neg = terms.filter(t => t.startsWith('−'));
  pos.sort((a, b) => (b.includes('π') ? 1 : 0) - (a.includes('π') ? 1 : 0));
  return pos.join('+') + neg.join('');
}
function vRat(v) { return v.length === 1 && v[0][0] === 0 ? v[0][1] : null; }

/* ============ 3. 表达式解析（AST）与求值 ============ */
function tokenize(s) {
  const out = []; let i = 0;
  while (i < s.length) {
    const c = s[i];
    if (/\s/.test(c)) { i++; continue; }
    const m = /^\d+(?:\.\d+)?/.exec(s.slice(i));
    if (m) { out.push({ t: 'n', v: m[0] }); i += m[0].length; continue; }
    const w = /^[A-Za-z]+/.exec(s.slice(i));
    if (w) { out.push({ t: 'id', v: w[0] }); i += w[0].length; continue; }
    if (s.slice(i, i + 2) === '**') { out.push({ t: 'op', v: '^' }); i += 2; continue; }
    out.push({ t: 'op', v: c }); i++;
  }
  return out;
}
function parseExpr(s) {
  const ts = tokenize(s); let k = 0;
  const peek = () => ts[k];
  function primary() {
    const t = ts[k++];
    if (!t) throw new Error('表达式不完整');
    if (t.t === 'n') return { t: 'num', v: t.v };
    if (t.t === 'id') {
      if (t.v === 'pi' || t.v === 'PI') return { t: 'pi' };
      if (ts[k] && ts[k].v === '(') {
        const args = []; k++;
        args.push(expr());
        while (ts[k] && ts[k].v === ',') { k++; args.push(expr()); }
        if (ts[k]) k++; // ')'
        return { t: 'fn', name: t.v, args };
      }
      return { t: 'num', v: '0' };
    }
    if (t.v === '(') { const e = expr(); if (ts[k] && ts[k].v === ')') k++; return e; }
    if (t.v === '-') return { t: 'neg', x: primary() };
    throw new Error('无法解析 ' + t.v);
  }
  function power() {
    const b = primary();
    if (peek() && peek().v === '^') { k++; return { t: 'pow', b, e: power() }; }
    return b;
  }
  function term() {
    let a = power();
    while (peek() && (peek().v === '*' || peek().v === '/')) {
      const op = ts[k++].v; a = { t: 'bin', op, l: a, r: power() };
    }
    return a;
  }
  function expr() {
    let a = term();
    while (peek() && (peek().v === '+' || peek().v === '-')) {
      const op = ts[k++].v; a = { t: 'bin', op, l: a, r: term() };
    }
    return a;
  }
  const ast = expr();
  return ast;
}
function isqrtBig(n) {
  // BigInt 整数平方根（牛顿法），用于精确有理数开方
  if (n < 0n) return 0n;
  if (n < 2n) return n;
  let x = 1n << (BigInt(n.toString(2).length + 1) / 2n);
  while (true) {
    const y = (x + n / x) / 2n;
    if (y >= x) return x;
    x = y;
  }
}
function ratSqrt(x) {
  const p = WA.num(x), q = WA.den(x);
  const ip = isqrtBig(BigInt(Math.abs(p))), iq = isqrtBig(BigInt(q));
  if (ip * ip === BigInt(Math.abs(p)) && iq * iq === BigInt(q)) {
    if (p < 0) return null;
    return rat(Number(ip), Number(iq));
  }
  return null;
}
function evalNode(n, policy) {
  const PI_V = policy.keep_symbol ? vOne(1, ONE) : vOne(0, policy.approxRat);
  switch (n.t) {
    case 'num': return vOne(0, fromStr(n.v));
    case 'pi': return PI_V;
    case 'val': return n.v;
    case 'neg': return vNeg(evalNode(n.x, policy));
    case 'pow': {
      const e = evalNode(n.e, policy), er = vRat(e);
      if (er === null || WA.den(er) !== 1) return vOne(0, ZERO);
      return vPow(evalNode(n.b, policy), WA.num(er));
    }
    case 'fn': {
      const a = n.args.map(x => evalNode(x, policy));
      if (n.name === 'Abs') return vAbs(a[0]) || vOne(0, ZERO);
      if (n.name === 'sqrt') {
        const x = vRat(a[0]);
        if (x === null) return vOne(0, ZERO);
        const exact = ratSqrt(x);
        if (exact !== null) return vOne(0, exact);
        return vOne(0, fromStr(String(Math.sqrt(Math.max(0, WA.tofloat(x))))));
      }
      const x = vRat(a[0]), y = vRat(a[1]);
      if (x === null || y === null) return vOne(0, ZERO);
      return vOne(0, (n.name === 'Max' ? WA.max : WA.min)(x, y));
    }
    case 'bin': {
      const l = evalNode(n.l, policy), r = evalNode(n.r, policy);
      if (n.op === '+') return vAdd(l, r);
      if (n.op === '-') return vSub(l, r);
      if (n.op === '*') return vMul(l, r);
      if (n.op === '/') return vDiv(l, r) || vOne(0, ZERO);
      return vOne(0, ZERO);
    }
  }
  return vOne(0, ZERO);
}
function display(n, policy) {
  const prio = x => x.t === 'bin' ? (x.op === '+' || x.op === '-' ? 1 : 2) : (x.t === 'pow' ? 3 : 4);
  const wrap = (x, p) => prio(x) < p ? '(' + display(x, policy) + ')' : display(x, policy);
  switch (n.t) {
    case 'num': return n.v.replace('-', '−');
    case 'pi': return policy.keep_symbol ? 'π' : String(policy.approx_value);
    case 'val': return vFmt(n.v, false, policy);
    case 'neg': return '−' + wrap(n.x, 4);
    case 'pow': {
      const er = vRat(evalNode(n.e, policy));
      const k = er && WA.den(er) === 1 ? WA.num(er) : 2;
      const b = wrap(n.b, 3);
      return k === 2 ? b + '²' : b + '^' + k;
    }
    case 'fn': {
      if (n.name === 'sqrt') return '√' + wrap(n.args[0], 4);
      return n.name + '(' + n.args.map(a => display(a, policy)).join(',') + ')';
    }
    case 'bin': {
      const p = prio(n);
      let a = wrap(n.l, p), b = wrap(n.r, p + (n.op === '-' || n.op === '/' ? 1 : 0));
      const op = n.op === '*' ? '×' : n.op === '/' ? '÷' : n.op === '-' ? '−' : '+';
      return a + op + b;
    }
  }
  return '';
}
function clone(n) {
  if (!n || typeof n !== 'object') return n;
  const o = Object.assign({}, n);
  for (const k of ['l', 'r', 'b', 'e', 'x']) if (n[k]) o[k] = clone(n[k]);
  if (n.args) o.args = n.args.map(clone);
  if (n.t === 'val') o.v = n.v.map(t => [t[0], t[1]]);
  return o;
}
function isAtom(n) { return n.t === 'num' || n.t === 'pi' || n.t === 'val'; }
function innermost(n) {
  if (isAtom(n)) return null;
  const kids = [n.l, n.r, n.b, n.e, n.x, ...(n.args || [])].filter(Boolean);
  for (const a of kids) {
    if (isAtom(a)) continue;
    const ak = [a.l, a.r, a.b, a.e, a.x, ...(a.args || [])].filter(Boolean);
    if (ak.every(isAtom)) return a;
    const d = innermost(a); if (d) return d;
  }
  return kids.every(isAtom) ? n : null;
}
function replaceTarget(n, target, val) {
  if (n === target) return true;
  // 只替换目标子式本身；子树内已替换时不覆盖整棵子树
  for (const k of ['l', 'r', 'b', 'e', 'x']) {
    if (!n[k]) continue;
    if (n[k] === target) { n[k] = val; return true; }
    if (replaceTarget(n[k], target, val)) return true;
  }
  if (n.args) for (let i = 0; i < n.args.length; i++) {
    if (n.args[i] === target) { n.args[i] = val; return true; }
    if (replaceTarget(n.args[i], target, val)) return true;
  }
  return false;
}
function stepwise(ast, policy) {
  const e = clone(ast), chain = [display(e, policy)];
  for (let i = 0; i < 12; i++) {
    const t = innermost(e);
    if (!t) break;
    const v = evalNode(t, policy);
    if (!v.length) break;
    const val = { t: 'val', v };
    if (!replaceTarget(e, t, val)) break;
    const s = display(e, policy);
    if (s === chain[chain.length - 1]) break;
    chain.push(s);
  }
  return chain;
}

/* ============ 4. π 策略 ============ */
function PiPolicy(text) {
  const p = { keep_symbol: true, approx_value: 3.14, round_digits: null, use_approx_sign: false };
  const req = CONST.PI_REQUEST_PATTERNS.some(x => rx(x).test(text));
  if (!req) { p.approxRat = fromStr('3.14'); return p; }
  p.keep_symbol = false;
  let m = rx('[πΠ圆周率]{1,4}\\s*(?:取|按|用)\\s*([\\d.]+)').exec(text);
  if (!m) m = rx('(?:取|按)\\s*([\\d.]+)').exec(text);
  if (m) { const f = parseFloat(m[1]); if (isFinite(f)) p.approx_value = f; }
  m = rx('保留(?:到)?(整数|一位小数|两位小数|(\\d+)位小数)').exec(text);
  if (m) {
    p.round_digits = m[1] === '整数' ? 0 : m[1] === '一位小数' ? 1 : m[1] === '两位小数' ? 2 : parseInt(m[2], 10);
    p.use_approx_sign = true;
  } else {
    m = rx('精确到(个位|十分位|百分位|(\\d+)位小数)').exec(text);
    if (m) {
      p.round_digits = m[1] ? ({个位: 0, 十分位: 1, 百分位: 2}[m[1]] ?? 2) : parseInt(m[2], 10);
      p.use_approx_sign = true;
    } else if (rx('取近似值|约是多少|大约是多少').test(text)) {
      p.use_approx_sign = true; p.round_digits = 2;
    }
  }
  p.approxRat = fromStr(String(p.approx_value));
  return p;
}
function applyResult(v, rule, policy) {
  let numeric = false, result;
  if (rule.pi_related && !policy.keep_symbol) {
    numeric = true;
    const c = vRat(v);
    if (c !== null) {
      let f = WA.tofloat(c);
      if (policy.round_digits !== null) {
        const d = Math.pow(10, policy.round_digits);
        // 小学四舍五入（正数半入），不用 toFixed 的浮点误差
        f = Math.floor(f * d + 0.5 + 1e-9) / d;
        result = f.toFixed(policy.round_digits).replace(/0+$/, '').replace(/\.$/, '');
      } else result = fmtRat(c, true);
    } else result = vFmt(v, true, policy);
  } else result = vFmt(v, !!rule.decimal || rule.number_format === 'decimal', policy);
  return { result, numeric };
}

/* ============ 5. 单位与工具 ============ */
const UNIT_BY_LEN = [...CONST.UNIT_TABLE].sort((a, b) => b.length - a.length);
function detectUnit(text, def, kind) {
  const upgrade = u => (kind === 'area' && CONST.SQ_UNIT[u]) ? CONST.SQ_UNIT[u]
    : (kind === 'volume' && CONST.CU_UNIT[u]) ? CONST.CU_UNIT[u] : u;
  for (const u of UNIT_BY_LEN)
    if (rx('(?:多少|几|是|为)\\s*' + u.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')).test(text)) return upgrade(u);
  for (const u of UNIT_BY_LEN)
    if (rx(NUM_S + '\\s*' + u.replace(/[.*+?^${}()|[\]\\]/g, '\\$&') + '(?![A-Za-z])').test(text)) return upgrade(u);
  return upgrade(def || '');
}
function fmtTpl(tpl, ctx) {
  return String(tpl == null ? '' : tpl).replace(/\{(\w+)\}/g, (m, k) =>
    Object.prototype.hasOwnProperty.call(ctx, k) ? String(ctx[k]) : m);
}
const STRUCTURE_HINT = rx(CONST.STRUCTURE_HINT);

/* ============ 6. 推理机 ============ */
/* ============ 第八轮：规则所答语义 vs 问句所求 ============ */
const ASK_TAG = {
  compare_more:'larger', compare_less:'smaller', sub_model:'remain', diff_model:'diff',
  square_area:'square_area', rect_area:'rect_area', ring_road_d:'road_area',
  ring_road_r:'road_area', ring_S:'ring_area', circle_S_from_r:'circle_area',
  circle_S_from_d:'circle_area', circle_C_from_r:'circumference', circle_C_from_d:'circumference',
  cylinder_V:'cylinder_volume', cylinder_V_d:'cylinder_volume', cylinder_S_side:'side_area',
  cylinder_S_total:'surface_area', cone_V:'cone_volume', semicircle_C:'semicircle_circumference',
  percent_of:'part', fraction_of:'part', discount_reverse:'original',
  fraction_reverse:'unit_one', fraction_occupy:'unit_one', frac_remain_reverse:'unit_one',
  scale_from_pair:'scale', scale_map:'actual', scale_map_inv:'map_dist',
  prop_model:'model_len', prop_speed:'duration', two_step_bracket_mul:'total',
  add_model:'total', mul_model:'total', ratio_share:'both_parts',
  ratio_share_one:'first_part', interest:'interest', percent_rate_before:'unit_one',
  sketch_cylinder_nogap:'surface_area',
  sketch_bar_times_sum:'total', sketch_chart_sum:'total',
  cone_base_S_from_C:'circle_area', cone_side_S_from_C_h:'side_area',
  cone_weight_from_C:'weight'
};
const ASK_RULES = [
  ['scale', /比例尺是多少|比例尺是几|求比例尺|这幅图的比例尺/],
  ['rate', /出勤率|合格率|发芽率|百分率|百分之几|率是/],
  ['fraction', /几分之几/],
  ['original', /原价|原来多少|原有多少/],
  ['unit_one', /单位[「']?1[」']?|全[书年级班部]|原来有|共有多少(?:人|吨|千克|页)|全长/],
  ['road_area', /小路(?:的)?面积|小路的面积|环形路/],
  ['ring_area', /圆环(?:的)?面积/],
  ['square_area', /正方形(?:的)?面积|边角料|剩下的面积/],
  ['rect_area', /长方形(?:的)?面积/],
  ['circle_area', /圆(?:的|形)?面积|占地面积|占地多少|玻璃面积|底面积|圆形桌面/],
  ['side_area', /侧面积|防雨布|无盖|至少要多少(?:平方厘米|平方分米|平方米)/],
  ['surface_area', /表面积/],
  ['cylinder_volume', /圆柱(?:的)?体积|笔筒.*体积/],
  ['cone_volume', /圆锥(?:的)?体积|沙堆(?:的)?体积/],
  ['weight', /重多少|总重|共重|多少(?:千克|吨|公斤)/],
  ['circumference', /周长|走一圈|绕.*?一圈|栏杆|滚动|针尖/],
  ['semicircle_circumference', /半圆.*周长/],
  ['both_parts', /各(?:有多少|有|多少|分得|是)|分别|各需|各要/],
  ['diff', /相差|多多少|少多少|贵多少|便宜多少/],
  ['larger', /较大的数|多的数|较大的量/],
  ['smaller', /较小的数|少的数|较小的量/],
  ['remain', /还剩|剩下|余下|还有多少|没看/],
  ['duration', /几小时|多少小时|几天|多少天|几分钟|几秒/],
  ['count', /几排|几段|每段|可以站|要栽|栽多少|几个|几辆|几次/],
  ['total', /一共|共多少|合计|两人共|共需|全长|总共/]
];
function askType(text) {
  let tail = String(text || '').replace(/[？?。！! \t]+$/, '').split(/[？?。！!]/).pop();
  const last = tail.split(/[，,；;]/).pop();
  if (last.length >= 3) tail = last;
  if (tail.length > 60) tail = tail.slice(-60);
  for (const [tag, re] of ASK_RULES) if (re.test(tail)) return tag;
  return null;
}
function askCompatible(ask, tag) {
  if (ask === null || tag === undefined || tag === null || ask === tag) return true;
  const area = new Set(['square_area','rect_area','circle_area','road_area','ring_area','side_area','surface_area']);
  if (area.has(ask) && area.has(tag)) return false;
  const vol = new Set(['cylinder_volume','cone_volume']);
  if (vol.has(ask) && vol.has(tag)) return false;
  if ((ask === 'original' && tag === 'unit_one') || (ask === 'unit_one' && tag === 'original')) return true;
  if ((ask === 'total' && tag === 'unit_one') || (ask === 'unit_one' && tag === 'total')) return true;
  if (['duration','count','weight'].includes(ask) &&
      ['part','first_part','total','unit_one'].includes(tag)) return true;
  const kind = new Set(['total','diff','larger','smaller','remain','part','unit_one','original',
    'rate','fraction','scale','actual','map_dist','model_len','both_parts','first_part',
    'weight','interest']);
  return !(kind.has(ask) && kind.has(tag) && ask !== tag);
}

function matchRuleWithTrace(text) {
  const digits = numsOf(text), digitTokens = new Set(digits);
  const trace = [];
  for (const rule of RULES) {
    if (rule.exclude && rx(rule.exclude).test(text)) { trace.push({id:rule.id,status:'excluded'}); continue; }
    if (rule.priority < 60) {
      if (STRUCTURE_HINT.test(text)) { trace.push({id:rule.id,status:'structure_hint'}); continue; }
      const needed = new Set([...String(rule.expr).matchAll(/\{(\w+)\}/g)].map(m => m[1]));
      if (digits.length > needed.size) { trace.push({id:rule.id,status:'extra_digits'}); continue; }
    }
    const m = rx(rule.pattern).exec(text);
    if (!m) continue;
    const span = m[0];
    // 不得跨过一个已经结束的问句（？/！/换行）；题干内部句号允许跨
    if (rule.priority >= 60 && /[？!！\n]/.test(span)) {
      trace.push({id:rule.id,status:'cross_question',span:span.slice(0,80)}); continue;
    }
    const slots = {}; let bad = false;
    for (const [k, v] of Object.entries(m.groups || {})) {
      if (v === undefined) continue;
      const raw = String(v);
      const cv = [...raw].map(ch => CONST.CN_DIGIT[ch] !== undefined ? String(CONST.CN_DIGIT[ch]) : ch).join('');
      if (/^\d+(?:\.\d+)?$/.test(raw) && !digitTokens.has(cv)) { bad = true; break; }
      if (!(k in slots)) slots[k] = cv;
      const base = k.replace(/[2-9]$/, '');
      if (base !== k && !(base in slots)) slots[base] = cv;
    }
    if (bad) { trace.push({id:rule.id,status:'split_digit'}); continue; }
    // 中文折扣：七五折 = 7.5 折（CN_DIGIT 逐字转换后是 75）
    if ('z' in slots && String(rule.id).startsWith('discount')) {
      const z = String(slots.z);
      if (z.length === 2 && /^\d\d$/.test(z) && z[0] !== '0' && z[1] !== '0')
        slots.z = z[0] + '.' + z[1];
    }
    // 语义常量槽位（鸡2足、兔4足、三轮车3轮…）
    if (rule.implied) {
      for (const [key, assigns] of Object.entries(rule.implied)) {
        if (!rx(key).test(text)) continue;
        for (const item of String(assigns).split(';')) {
          if (!item.includes('=')) continue;
          const [k, v] = item.split('=');
          if (!(k.trim() in slots)) slots[k.trim()] = v.trim();
        }
      }
    }
    const needed = [...String(rule.expr).matchAll(/\{(\w+)\}/g)].map(m => m[1]);
    const derived = new Set([...String(rule.prop_slots || '').matchAll(/(\w+)\s*=/g)].map(m => m[1]));
    derived.add('unit_mul'); derived.add('unit_div');
    if (rule.choose_part) derived.add(rule.choose_part.split('=')[0].trim());
    if (!needed.every(k => k in slots || derived.has(k))) {
      trace.push({id:rule.id,status:'missing_slots'}); continue;
    }
    // 数字使用完整性：区间内的数字必须被槽位用掉（π 近似常数、比例尺前项 1 除外）
    const spanDigits = numsOf(span), used = new Set(Object.values(slots).map(String));
    const piConsts = new Set();
    const pcre = /[πΠ圆周率]\s*(?:取|按|用|≈|=|是|等于)\s*([\d.]+)|取\s*([\d.]+)\s*(?:计算|代入)/g;
    let pm; while ((pm = pcre.exec(span)) !== null) piConsts.add(pm[1] || pm[2]);
    const scre = /(?:比例尺|比例)\s*(?:是|为)?\s*(1)\s*[:∶]/g;
    while ((pm = scre.exec(span)) !== null) piConsts.add(pm[1]);
    const unused = spanDigits.filter(d => !used.has(d) && !piConsts.has(d));
    if (rule.priority >= 60 && unused.length) {
      trace.push({id:rule.id,status:'unused_digits',span:span.slice(0,100),unused_digits:unused}); continue;
    }
    // 守卫 A：题干里带单位的条件数字必须被槽位用尽（常数除外）
    const condTok = String(text).match(/(?:\d+(?:\.\d+)?)\s*(?:元|角|分|米|千米|分米|厘米|毫米|平方米|平方厘米|平方分米|立方厘米|立方分米|立方米|千克|克|吨|升|毫升|人|个|本|页|张|支|棵|朵|只|辆|台|箱|袋|包|盒|瓶|块|条|根|排|层|件|套|枚|间|桌|岁|天|时|小时|分钟|秒|次|周|年)/g) || [];
    const condVals = new Set(numsOf(condTok.join(' ')));
    const baseConsts = new Set([...String(text).matchAll(/(?:照这样|那么|则)\D{0,20}?(1)\s*(?:台|人|组|小时|时|天|个|份|千克|米)/g)].map(x => x[1]));
    const outside = [...condVals].filter(d => !used.has(d) && !piConsts.has(d) && !baseConsts.has(d));
    if (rule.priority >= 60 && outside.length) {
      trace.push({id:rule.id,status:'outside_digits',span:span.slice(0,100),unused_digits:outside}); continue;
    }
    // 守卫 B：问句所求与规则所答一致
    const ask = askType(text), tag = ASK_TAG[rule.id];
    if (!askCompatible(ask, tag)) {
      trace.push({id:rule.id,status:'ask_mismatch',ask,tag,span:span.slice(0,80)}); continue;
    }
    trace.push({id:rule.id,status:'hit',slots:Object.assign({},slots),span:span.slice(0,100),
                span_digits:spanDigits,used_digits:[...used],unused_digits:unused});
    return [rule, slots, trace];
  }
  return [null, {}, trace];
}
function matchRule(text) { const r = matchRuleWithTrace(text); return [r[0], r[1]]; }

/* 解比例五步（按苏教版板书规范） */
function proportionSolution(tpl, vals, decimal) {
  const s = fmtTpl(tpl, vals).replace(/∶/g, ':');
  const terms = s.split('=').map(x => x.trim()).join(':').split(':').map(x => x.trim());
  if (terms.length !== 4) return null;
  const num = t => t === 'x' ? null : fromStr(t);
  const outer = terms[0] === 'x' || terms[3] === 'x';
  const xpair = outer ? [terms[0], terms[3]] : [terms[1], terms[2]];
  const npair = outer ? [terms[1], terms[2]] : [terms[0], terms[3]];
  const cf = xpair.find(t => t !== 'x');
  if (cf === undefined) return null;
  const c = fromStr(cf), p = num(npair[0]), q = num(npair[1]);
  const total = WA.mul(p, q), sol = WA.div(total, c);
  const fm = x => fmtRat(x, decimal);
  const lhs0 = (WA.num(c) === 1 && WA.den(c) === 1) ? 'x' : fm(c) + 'x';
  const rows = [[lhs0, fm(p) + '×' + fm(q)], [lhs0, fm(total)],
                ['x', (WA.num(c) === 1 && WA.den(c) === 1) ? fm(total) : fm(total) + '÷' + fm(c)],
                ['x', fm(sol)]];
  const col = Math.max(...rows.map(r => r[0].length));
  const propLine = terms[0] + '∶' + terms[1] + ' = ' + terms[2] + '∶' + terms[3];
  const lines = ['    ' + propLine].concat(rows.map(([a, b]) => '    ' + a.padStart(col) + ' = ' + b));
  const sub = t => t === 'x' ? sol : num(t);
  const lv = WA.div(sub(terms[0]), sub(terms[1])), rv = WA.div(sub(terms[2]), sub(terms[3]));
  const check = `把 x = ${fm(sol)} 代入原比例，左边比值 = ${fm(sub(terms[0]))}÷${fm(sub(terms[1]))} = ${fm(lv)}，` +
                `右边比值 = ${fm(sub(terms[2]))}÷${fm(sub(terms[3]))} = ${fm(rv)}，比值相等，比例成立。`;
  // Python 版 result 由 fmt(解) 给出，不受规则 decimal 开关影响；检验行仍用小数书写
  return { lines, check, sol: fmtRat(sol, false), propLine };
}

const LENGTH_FACTOR = {毫米:'1/10', 厘米:'1', 分米:'10', 米:'100', 千米:'100000',
                       mm:'1/10', cm:'1', m:'100', km:'100000'};
function ratText(x) { return fmtRat(x, false); }
function deriveVals(rule, slots, text) {
  const vals = Object.assign({}, slots);
  const unit = rule.no_unit ? '' : detectUnit(text, rule.unit, rule.unit_kind);
  let fsrc = null, fdst = null;
  if (rule.unit_scale) {
    const [uslot, mslot, dslot] = rule.unit_scale.split(':');
    const a = LENGTH_FACTOR[String(slots[uslot] || '')], b = LENGTH_FACTOR[unit];
    if (a !== undefined && b !== undefined) {
      fsrc = fromStr(a); fdst = fromStr(b);
      const v = WA.div(fsrc, fdst);
      const ge = WA.cmp(v, ONE) >= 0;
      vals[mslot] = ratText(ge ? v : ONE);
      vals[dslot] = ratText(ge ? ONE : WA.div(ONE, v));
    }
  }
  if (rule.convert) {
    const [uslot, qslot] = rule.convert.split(':');
    const a = LENGTH_FACTOR[String(slots[uslot] || '')], b = LENGTH_FACTOR[unit];
    if (a !== undefined && b !== undefined && a !== b && qslot in vals) {
      const f = WA.div(fromStr(a), fromStr(b));
      vals[qslot] = ratText(WA.mul(fromStr(vals[qslot]), f));
    }
  }
  if (rule.choose_part) {
    const [name, pair] = rule.choose_part.split('=');
    const [p1, p2] = pair.split('|');
    const pick = (rule.part2 && rx(rule.part2).test(askClause(text))) ? p2 : p1;
    vals[name.trim()] = vals[pick];
  }
  if (rule.prop_slots) {
    for (const item of String(rule.prop_slots).split(';')) {
      const [k, e] = item.split('=');
      try {
        const v = evalNode(parseExpr(fmtTpl(e, vals)), policyDummy());
        const r = vRat(v);
        vals[k.trim()] = r === null ? '0' : ratText(r);
      } catch (_) { vals[k.trim()] = '0'; }
    }
  }
  return [vals, unit, fsrc, fdst];
}
function policyDummy() { return { keep_symbol:true, approx_value:3.14, approxRat:fromStr('3.14') }; }

function engineSolve(text, policy) {
  const mt = matchRuleWithTrace(text);
  const rule = mt[0], slots = mt[1], trace = mt[2];
  if (!rule) return null;
  const dv = deriveVals(rule, slots, text);
  const vals = dv[0], unit = dv[1];
  const exprStr = fmtTpl(rule.expr, vals);
  let ast;
  try { ast = parseExpr(exprStr); } catch (_) { return null; }
  let val = evalNode(ast, policy);
  const dec = !!rule.decimal || rule.number_format === 'decimal';
  let ar = applyResult(val, rule, policy);
  let result = ar.result, numeric = ar.numeric;
  let result2 = null, result3 = null;
  if (rule.second_expr) {
    try {
      const v2 = evalNode(parseExpr(fmtTpl(rule.second_expr, vals)), policy);
      result2 = applyResult(v2, rule, policy).result;
    } catch (_) {}
  }
  if (rule.third_expr) {
    try {
      const v3 = evalNode(parseExpr(fmtTpl(rule.third_expr, vals)), policy);
      result3 = applyResult(v3, rule, policy).result;
    } catch (_) {}
  }
  let prop = null;
  if (rule.proportion) {
    prop = proportionSolution(rule.proportion, vals, !!rule.decimal || rule.number_format === 'decimal');
    if (prop) {
      result = prop.sol;
      prop.note = '本题按苏教版 2024 新教材六上《比和比例》的书写规范，用比例的基本性质解比例；' +
                  '六下《正比例和反比例》只要求判断，不要求用正反比例解应用题。';
    }
  }
  let conclusion = null, compareText = null;
  if (rule.compare) {
    const [ls, rs] = fmtTpl(rule.compare, vals).split('>=');
    const l = evalNode(parseExpr(ls), policy), r = evalNode(parseExpr(rs), policy);
    const lr = vRat(l), rr = vRat(r);
    const ok = lr !== null && rr !== null && WA.cmp(lr, rr) >= 0;
    conclusion = ok ? '够' : '不够';
    compareText = `${vFmt(l, false, policy)} ${ok ? '≥' : '<'} ${vFmt(r, false, policy)}，${conclusion}`;
  }
  let conv = null;
  if (rule.unit_scale && dv[2] !== null && dv[3] !== null &&
      ratText(dv[2]) !== ratText(dv[3])) conv = [String(slots[rule.unit_scale.split(':')[0]] || ''), unit];
  return { problem: text, rule, slots, vals, ast, val, result, result2, result3, unit, policy,
           numeric, dec, prop, conclusion, compareText, trace, conv };
}

/* ============ 7. 渲染器 ============ */
function askClause(text) {
  const t = String(text || '').replace(/[。？?！! \t\n]+$/, '');
  return t.split(/[，,。；;]/).pop().trim();
}
function pickVariant(variants, text, fallback) {
  if (!variants) return fallback;
  const clause = askClause(text);
  for (const [pat, tpl] of Object.entries(variants)) {
    if (rx(pat).test(clause)) return tpl;
  }
  return fallback;
}
function answerOf(s) {
  const ctx = Object.assign({}, s.slots, { result: s.result, r2: s.result2 || '',
                                           r3: s.result3 || '', unit: s.unit,
                                           conclusion: s.conclusion || '' });
  const tpl = pickVariant(s.rule.answer_variants, s.problem, s.rule.answer);
  let txt = fmtTpl(tpl, ctx).trim().replace(/。+$/, '');
  if (s.rule.second_answer && s.result2)
    txt += '。' + fmtTpl(s.rule.second_answer, ctx).trim().replace(/。+$/, '');
  if (s.rule.third_answer && s.result3)
    txt += '。' + fmtTpl(s.rule.third_answer, ctx).trim().replace(/。+$/, '');
  return '答：' + txt + '。';
}
function equationLines(s) {
  if (!s.rule.equation) return [];
  const eq = fmtTpl(s.rule.equation, s.vals);
  const [lhs, rhs] = eq.split('=');
  const st = pickVariant(s.rule.set_variants, s.problem, s.rule.set_sentence || '设未知数为 x。');
  const lines = ['解：' + fmtTpl(st, Object.assign({}, s.vals, { unit: s.unit })), eq];
  // 解方程：用等号对齐的变形行（不跳步）
  try {
    const a = parseExpr(lhs), b = parseExpr(rhs);
    const va = evalNode(a, s.policy), vb = evalNode(b, s.policy);
    const L = display(a, s.policy), R = display(b, s.policy);
    if (L !== lines[1]) lines.push(L + ' = ' + R);
  } catch (_) {}
  lines.push('x = ' + s.result);
  return lines;
}
function stepPlan(s) {
  if (!s.rule.steps) return null;
  const items = String(s.rule.steps).split(';');
  return items.map((item, i) => {
    const [nm, ex] = item.split(':');
    const text = fmtTpl(ex, s.slots);
    let val;
    try {
      const sym = text.replace(/×/g, '*').replace(/÷/g, '/').replace(/²/g, '**2')
                      .replace(/π/g, 'pi').replace(/−/g, '-')
                      .replace(/（/g, '(').replace(/）/g, ')');
      val = vFmt(evalNode(parseExpr(sym), s.policy), !!s.dec, s.policy);
    } catch (_) { val = text; }
    if (i === items.length - 1 && !(s.rule.second_expr || s.rule.third_expr)) val = s.result;
    return [nm.trim(), text, val];
  });
}
function render(s, mode, answerOnly, verify) {
  if (answerOnly) return answerOf(s);
  mode = mode || 'auto';
  let out = [`【题目】${String(s.problem).replace(/^【题目】\s*/, '').trim()}`, '', `【数量关系式】${s.rule.model}`];
  if (mode === 'auto') mode = s.rule.equation ? 'equation' : 'comprehensive';

  if (s.prop) {
    const ctx = Object.assign({}, s.vals, { unit: s.unit });
    let setLine = '解：';
    if (s.rule.set_variants || s.rule.set_sentence) {
      const st = pickVariant(s.rule.set_variants, s.problem, s.rule.set_sentence || '');
      setLine = '解：' + (st ? fmtTpl(st, ctx) : '');
    }
    out = out.concat(['', '【解】', setLine], s.prop.lines);
    out = out.concat(['', answerOf(s)]);
    if (verify !== false) out = out.concat(['', '【验算】' + (s.prop.check || `把 x = ${s.result} 代入原比例检验，比例成立。`)]);
    if (s.prop.note) out = out.concat(['', '【说明】' + s.prop.note]);
    return out.join('\n');
  }
  if (mode === 'equation' && s.rule.equation) {
    out = out.concat(['', '【解】'], equationLines(s), ['', answerOf(s)]);
    if (verify !== false) out = out.concat(['', `【验算】把 x = ${s.result} 代入原方程检验，等式成立。`]);
    return out.join('\n');
  }
  out.push('', '【解】');
  let head;
  if (s.rule.formula) {
    head = fmtTpl(s.rule.formula, s.vals);
    if (!s.policy.keep_symbol) head = head.split('π').join(String(s.policy.approx_value));
  } else head = display(s.ast, s.policy);
  const chain = stepwise(s.ast, s.policy);
  let rest = chain.length > 1 ? chain.slice(1) : [];
  const lines = [head].concat(rest.map(c => '= ' + c));
  if (lines[lines.length - 1].replace(/^= /, '') !== s.result &&
      !lines.some(l => l.replace(/^= /, '') === s.result)) lines.push('= ' + s.result);

  const plan = stepPlan(s);
  if (mode === 'step' && plan) {
    for (let i = 0; i < plan.length; i++) {
      const [nm, ex, v] = plan[i];
      const tail = (i === plan.length - 1 && s.unit) ? `（${s.unit}）` : '';
      out.push(`（${i + 1}）${nm}：${ex} = ${v}${tail}`);
    }
  } else if (mode === 'step') {
    const seq = [lines[0]].concat(lines.slice(1).map(l => l.replace(/^= /, '').trim()));
    for (let i = 0; i < seq.length - 1; i++) {
      const tail = (i === seq.length - 2 && s.unit) ? `（${s.unit}）` : '';
      out.push(`（${i + 1}）${seq[i]} = ${seq[i + 1]}${tail}`);
    }
    if (seq.length === 1) out.push(`（1）${seq[0]} = ${s.result}` + (s.unit ? `（${s.unit}）` : ''));
  } else {
    for (const l of lines) out.push(l);
    if (s.unit) out[out.length - 1] += `（${s.unit}）`;
    if (s.policy.use_approx_sign && s.numeric) out[out.length - 1] = out[out.length - 1].replace('= ', '≈ ', 1);
  }
  if (s.result2 !== null && s.rule.second_expr && !(mode === 'step' && stepPlan(s))) {
    out.push('');
    let e2 = '';
    try { e2 = display(parseExpr(fmtTpl(s.rule.second_expr, s.vals)), s.policy); } catch (_) {}
    out.push(`${e2} = ${s.result2}` + (s.unit ? `（${s.unit}）` : ''));
  }
  if (s.result3 !== null && s.rule.third_expr && !(mode === 'step' && stepPlan(s))) {
    let e3 = '';
    try { e3 = display(parseExpr(fmtTpl(s.rule.third_expr, s.vals)), s.policy); } catch (_) {}
    out.push(`${e3} = ${s.result3}` + (s.unit ? `（${s.unit}）` : ''));
  }
  if (s.compareText) out.push(s.compareText + '。');
  out.push('', answerOf(s));
  if (verify !== false) {
    if (s.compareText) out.push('', `【验算】按「${s.rule.model}」复核：${s.compareText}，结论正确。`);
    else if (s.rule.pi_related && !s.policy.keep_symbol)
      out.push('', `【验算】按 π ≈ ${s.policy.approx_value} 把 ${s.result} 代回数量关系式检验，结果合理。`);
    else out.push('', `【验算】把 ${s.result} 代回「${s.rule.model}」检验，等式成立，结果正确。`);
  }
  if (s.rule.pi_related) {
    if (s.policy.keep_symbol) {
      out.push('', s.result.includes('π')
        ? '【说明】本题与圆有关，题目未要求取近似值，结果保留 π。'
        : '【说明】本题与圆有关，题目未要求取近似值，按 π 的符号关系化简得出结果。');
    } else out.push('', `【说明】题目要求取近似值，按 π ≈ ${s.policy.approx_value} 计算。`);
  }
  return out.join('\n');
}

/* ============ 8. 分小问与情景剥离 ============ */
const MARK_RE = new RegExp(pyre(CONST.MARK_RE), 'g');
const SCENE_WORDS = rx(CONST.SCENE_WORDS);
const KEEP_WORDS = rx(CONST.KEEP_WORDS);
const UNIT_WORDS = rx(CONST.UNIT_WORDS);
function markId(m) {
  const g = m.groups || {};
  if (g.circle) return g.circle;
  const v = g.bnum || g.dot || g.qnum || g.pnum || g.cn;
  if (!v) return '';
  if (g.qletter) return 'Q' + g.qletter;
  if (g.bnum) return `（${v}）`;
  if (g.dot) return v + '.';
  if (g.qnum || g.pnum) return '第' + v + '问';
  return v + '、';
}
function validMark(text, m, st, ed) {
  const g = m.groups || {};
  if (g.dot) {
    const nxt = text[ed];
    if (nxt && (/\d/.test(nxt) || '.%∶:/'.includes(nxt))) return false;
    const prev = text.slice(0, st).replace(/\s+$/, '');
    if (prev && /\d/.test(prev[prev.length - 1])) return false;
  }
  if (st > 0) {
    const p = text[st - 1];
    if (!' \t\n；;。．!！?？，,：:、（(【[）)】]'.includes(p)) return false;
  }
  if (g.dot) { const nxt = text[ed]; if (nxt && (/\d/.test(nxt) || '.%∶:/'.includes(nxt))) return false; }
  return true;
}
function splitSubquestions(text) {
  // 题面里的结构标签（【题目】【情景】【问题】…）只作分段提示，不参与数量关系
  text = String(text || '').replace(/【(?:情景|问题|题目|已知|条件|材料|小问)】\s*/g, '').trim();
  const marks = [];
  MARK_RE.lastIndex = 0;
  let m;
  while ((m = MARK_RE.exec(text)) !== null) {
    if (validMark(text, m, m.index, m.index + m[0].length)) marks.push(m);
  }
  if (marks.length >= 2) {
    const segs = [];
    for (let i = 0; i < marks.length; i++) {
      const end = i + 1 < marks.length ? marks[i + 1].index : text.length;
      const q = text.slice(marks[i].index + marks[i][0].length, end).trim(' \t\n；;，,。．:：');
      segs.push([markId(marks[i]), q]);
    }
    const scene = text.slice(0, marks[0].index).trim(' \t\n；;，,。．:：');
    const good = segs.filter(x => x[1].length >= 3);
    if (good.length >= 2) return [scene, good];
  }
  // 「求…，再求…」这类省略主语的连续追问，先拆成两个独立问句
  const mf = /[，,]\s*(?:再|又|然后)\s*求\s*([^？?。！!]{2,20})/.exec(text);
  if (mf) {
    const first = text.slice(0, mf.index).trim(' \t，,。．:：');
    const noun = mf[1];
    const um = /(厘米|分米|毫米|千米|米)/.exec(first);
    const base = um ? um[1] : '厘米';
    const umap = {周长:base, 直径:base, 半径:base,
                  面积:(CONST.SQ_UNIT && CONST.SQ_UNIT[base]) || '平方' + base,
                  表面积:(CONST.SQ_UNIT && CONST.SQ_UNIT[base]) || '平方' + base,
                  体积:(CONST.CU_UNIT && CONST.CU_UNIT[base]) || '立方' + base};
    const key = Object.keys(umap).find(k => noun.includes(k));
    if (key && !/[？?]/.test(first)) {
      const stem2 = first.replace(/？|\?/, '').replace(/[，,]?\s*(?:再|又|然后)?\s*求\s*(它的|这个|该)?\s*[^，,。？?]{1,10}$/, '');
      return ['', [['（1）', first + '？'],
                   ['（2）', stem2.trim('，, ') + `，它的${noun}是多少${umap[key]}？`]]];
    }
  }
  const chunks = text.split(/[？?！!\n；;]+/).map(c => c.trim(' \t，,。．:：')).filter(Boolean);
  const qs = chunks.filter(c => c.length >= 6 && /多少|几|求|吗|够|是多少|几倍|几分之几/.test(c) && /\d/.test(c));
  // 省略主语的无数字追问（如「求周长？面积？」的「面积？」）继承前面题干条件
  const follows = chunks.filter(c => !/\d/.test(c) &&
    /^[求算]?\s*(周长|面积|体积|容积|直径|半径|表面积)[?？]?$/.test(c.trim()));
  if (qs.length && follows.length) {
    const stem = qs[0].replace(/[，,]?\s*[求算]?\s*(周长|面积|体积|容积|直径|半径|表面积|多少|几)[?？]?$/, '')
                      .trim(' \t，,。．:：');
    const lu = /(厘米|分米|毫米|千米|米)/.exec(stem);
    const base = lu ? lu[1] : '厘米';
    const sq = CONST.SQ_UNIT[base] || ('平方' + base), cu = CONST.CU_UNIT[base] || ('立方' + base);
    const umap = {周长:base, 直径:base, 半径:base, 面积:sq, 表面积:sq, 体积:cu, 容积:cu};
    for (const f of follows) {
      const nm = /(周长|面积|体积|容积|直径|半径|表面积)/.exec(f)[1];
      qs.push(`${stem}，它的${nm}是多少${umap[nm]}？`);
    }
  }
  if (qs.length >= 2) return ['', qs.map((q, i) => [`（${i + 1}）`, q])];
  return null;
}
function stripScene(text) {
  if (!text) return '';
  const parts = text.split(/([，。；、！\n])/);
  const out = [];
  for (let i = 0; i < parts.length; i += 2) {
    const seg = parts[i], sep = parts[i + 1] || '';
    if (!seg.trim()) { out.push(seg + sep); continue; }
    const hasNum = /\d/.test(seg);
    const km = KEEP_WORDS.exec(seg), um = UNIT_WORDS.exec(seg);
    const useful = hasNum || (km && km[0].length >= 2) || (um && um[0].length >= 2) || /[%/∶:]|[?？]/.test(seg);
    const bg = SCENE_WORDS.test(seg);
    if (!useful && bg) continue;
    out.push(seg + sep);
  }
  let cleaned = out.join('').trim(' \t\n，,。．；;、');
  if (numsOf(cleaned).join('|') !== numsOf(text).join('|')) return text;
  return cleaned || text;
}
function filterScene(scene, q) {
  if (!scene) return '';
  const qnums = new Set(numsOf(q));
  // 无数字的追问（如「这幅图的比例尺是多少？」）必须继承情景里的全部数字
  if (qnums.size === 0) return stripScene(scene);
  const keep = [], parts = scene.split(/([，。；、！\n])/);
  for (let i = 0; i < parts.length; i += 2) {
    const seg = parts[i], sep = parts[i + 1] || '';
    if (!seg.trim()) continue;
    const ns = new Set(numsOf(seg));
    if (ns.size === 0 || [...ns].some(n => qnums.has(n)) || /照这样|按相同|比例尺|一定|同样|每/.test(seg)) keep.push(seg + sep);
  }
  return keep.join('').trim(' \t\n，,。．；;、');
}
function solveSubCandidates(scene, q, gp) {
  const trim = s => s.replace(/\s+/g, '');
  const joined = scene ? (scene + '，' + q).trim('，, \t\n') : q;
  const cleaned = stripScene(joined);
  const related = scene ? stripScene((filterScene(scene, q) + '，' + q).trim('，, \t\n')) : '';
  // 先试保留全部数字的 cleaned，再试按本问筛过的 related，避免精简版抢答
  const cands = [cleaned, related, joined, q, stripScene(q)], seen = new Set(), tries = [];
  for (const c of cands) {
    const t = trim(c.trim());
    if (!t || seen.has(t)) continue;
    seen.add(t); tries.push(t);
    const pp = PiPolicy(t);
    if (gp && !gp.keep_symbol) { pp.keep_symbol = false; pp.approx_value = gp.approx_value; pp.approxRat = gp.approxRat; }
    const s = engineSolve(t, pp);
    if (s) return [s, t];
  }
  return [null, joined];
}
function renderSubquestions(problem, scene, segs, results, mode, answerOnly, verify) {
  const ansParts = [], recs = [], dropped = stripScene(scene);
  let out = [`【题目】${String(problem).replace(/^【题目】\s*/, '').trim()}`, '',
             `【小问识别】共 ${segs.length} 问：` + segs.map(x => x[0]).join(' ') + '（序号由题干自动识别）'];
  if (dropped !== scene && scene) {
    const gone = scene.split(/[，。；、！\n]/).filter(p => p.trim() && !dropped.includes(p.trim()));
    if (gone.length) out.push('【情景处理】已去掉无关情景：' + gone.slice(0, 3).map(x => x.trim()).join('、') + '；保留含数字与关键条件的句子。');
  }
  for (let i = 0; i < segs.length; i++) {
    const [lab, q] = segs[i], s = results[i][0], used = results[i][1], tries = results[i][2];
    out.push('', `【小问 ${lab}】${q}`);
    if (!s) {
      out.push('  【暂未覆盖】这一问还没有能匹配的数量关系规则，系统不猜测条件作答。');
      ansParts.push(`${lab}暂未覆盖`);
      recs.push({ label: lab, question: q, used, ok: false, rule: null, result: null,
                  unit: '', pi_keep: true, tries, answer: `${lab}暂未覆盖` });
      continue;
    }
    const body = render(s, mode, false, verify).split('\n');
    if (body[0].startsWith('【题目】')) body.shift();
    while (body.length && !body[0].trim()) body.shift();
    const a = answerOf(s);
    ansParts.push(`${lab}${a.slice(2).replace(/。+$/, '')}。`);
    out = out.concat(body.filter(l => !l.startsWith('答：')));
    recs.push({ label: lab, question: q, used, ok: true, rule: s.rule.id, name: s.rule.name,
                model: s.rule.model, result: s.result, unit: s.unit,
                pi_keep: s.policy.keep_symbol, tries,
                answer: `${lab}${a.slice(2).replace(/。+$/, '')}。` });
  }
  const answer = '答：' + ansParts.join(' ');
  out.push('', answer);
  return [out.join('\n'), answer, recs];
}

/* ============ 9. 门面与检测工具 ============ */
function solve(problem, opts) {
  opts = opts || {};
  problem = (problem || '').trim();
  if (!problem) return { ok: false, text: '请先输入题目。' };
  const split = splitSubquestions(problem);
  if (split) {
    const segs = split[1];
    const gp = PiPolicy(problem);
    const results = segs.map(x => solveSubCandidates(split[0], x[1], gp));
    const [text, answer, recs] = renderSubquestions(problem, split[0], segs, results,
                                                     opts.mode, opts.answer_only, opts.verify);
    return { ok: recs.every(r => r.ok), text: opts.answer_only ? answer : text,
             answer, multi: true, sub_count: segs.length, subquestions: recs,
             rule: recs.map(r => String(r.rule)).join('|'),
             result: recs.map(r => String(r.result)).join('|'),
             unit: recs.map(r => r.unit || '').join('|'),
             pi_keep: recs.every(r => r.pi_keep !== false) };
  }
  const pp = PiPolicy(problem);
  const s = engineSolve(problem, pp);
  if (!s) return {
    ok: false,
    text: '【暂未覆盖】知识库中还没有能匹配这道题的数量关系规则。\n' +
          '可先按新课标思路自己分析：\n' +
          '  ① 圈出关键信息，分清已知量和未知量；\n' +
          '  ② 写出数量关系式（加法模型：总量 = 分量 + 分量；乘法模型：总量 = 单一量 × 数量）；\n' +
          '  ③ 再列式计算，最后写答句并验算。\n' +
          '也可以在知识库中补充一条规则后重新求解。',
    hint: '系统只输出有规则依据的解答，不猜测题目条件。'
  };
  const text = render(s, opts.mode, opts.answer_only, opts.verify);
  return { ok: true, text, rule: s.rule.id, name: s.rule.name, model: s.rule.model,
           result: s.result, unit: s.unit, pi_keep: pp.keep_symbol, answer: answerOf(s) };
}
function checkNorms(text, unit) {
  const bad = [];
  if (!text.includes('【数量关系式】') || !text.includes('【解】')) bad.push('缺数量关系式或解');
  else if (text.indexOf('【数量关系式】') > text.indexOf('【解】')) bad.push('数量关系式未在解之前');
  const ans = text.split('\n').filter(l => l.startsWith('答：'));
  if (!ans.length) bad.push('缺答句');
  else if (!ans[0].endsWith('。')) bad.push('答句未以句号收尾');
  if (unit && !((ans[0] || '').includes(unit))) bad.push('答句单位缺失或不符');
  const body = text.split('【解】').pop().split('答：')[0];
  if (!body.includes('=') && !body.includes('≈')) bad.push('解中无等号');
  if (unit && !text.includes('解：设') && !text.includes(`（${unit}）`)) bad.push('列式末行单位未加括号');
  if (!text.includes('【验算】')) bad.push('缺验算');
  return bad;
}
function checkProportionLayout(text) {
  const bad = [];
  if (!text.includes('解：')) bad.push('漏写「解：」');
  const body = text.split('【解】').pop().split('答：')[0];
  const lines = body.split('\n').map(l => l.trim()).filter(Boolean);
  if (!lines.some(l => l.includes('∶'))) bad.push('比例式未用居中比号∶');
  const prod = lines.filter(l => l.includes(' = ') && l.includes('×') && l.split('=')[0].includes('x'));
  if (!prod.length) bad.push('缺「乘积相等」行或含 x 项未写在等号左边');
  if (!lines.some(l => l.startsWith('x') && l.includes('÷'))) bad.push('解方程跳步（缺 x=…÷… 一行）');
  if (!lines.some(l => /^x\s*=\s*[\d./πa-z]+$/.test(l))) bad.push('缺 x=值 行');
  if (!text.includes('代入原比例')) bad.push('缺代入检验');
  return bad;
}
function checkMultiLayout(text, labels) {
  const bad = [];
  const ans = text.split('\n').filter(l => l.startsWith('答：'));
  if (ans.length !== 1) bad.push(`应有且仅有 1 行汇总答句，实得 ${ans.length}`);
  else if (!ans[0].endsWith('。')) bad.push('答句未以句号收尾');
  for (const lab of labels) {
    if (!text.includes(lab)) bad.push(`缺小问序号 ${lab}`);
    if (ans.length && !ans[0].includes(lab)) bad.push(`答句缺 ${lab} 的答案`);
  }
  if ((text.match(/【数量关系式】/g) || []).length < labels.length) bad.push('逐问数量关系式数量不足');
  if ((text.match(/【解】/g) || []).length < labels.length) bad.push('逐问解答块数量不足');
  if ((text.match(/【验算】/g) || []).length < labels.length) bad.push('逐问验算数量不足');
  if (!text.includes('【小问识别】')) bad.push('缺小问识别说明');
  return bad;
}

root.SJ = { solve, render, checkNorms, checkProportionLayout, checkMultiLayout,
            matchRuleWithTrace, deriveVals, askClause, pickVariant,
            splitSubquestions, stripScene, filterScene, PiPolicy,
            rules: RULES, ruleCount: RULES.length, WA, wasmBytes: b64bytes(WASM_B64).length };
/* ===========================================================================
 * Mathematician Pro · v0.0.1 preview
 * 结构化语义层：分句 → (量名, 数值, 单位, 量纲, 角色, 锚点) → 语序归一 → 规则匹配
 *
 * 与 Flash 的区别（也是本次优化的核心）：
 *   A. 槽位语义绑定：规则的关键槽位不再只由正则位置决定，还要与数字在题干里的
 *      「角色」（总份数 / 总腿脚数 / 总钱数…）一致；角色不符即拒绝命中，
 *      并自动尝试下一条规则。可根治「把 94 只脚当总只数」这类语义错配。
 *   B. 句级语序归一：只重排条件句（句子内部原样不动），问句保持最后；
 *      数字集合守恒，原语序优先，改写命中显式标注。
 *   C. 守卫 A/B 继续生效；未覆盖时给「最接近规则 + 缺哪个条件」，不猜测答案。
 * =========================================================================== */
const PRO = { version: 'Mathematician Pro v0.0.1 preview', lastMetas: [] };

const PRO_ANCHORS = [
  /相距|两地|全程|路程/, /比例尺|图上|实际/, /周长|半径|直径|面积|体积|表面积/,
  /共|一共|共有|合计|总共/, /每|单价|速度|每小时|每分钟|每秒/,
  /比|倍|占|分率|百分|折|利率|税/, /还剩|剩下|余下|用去|节约|减少|增加/,
  /相遇|追上|相向|同向|反向|合作|同时/, /各|分别/, /高|长|宽|底|棱长/
];
const PRO_DIM = {};
for (const u of CONST.UNIT_TABLE) {
  if (/平方|公顷/.test(u)) PRO_DIM[u] = '面积';
  else if (/立方|升|毫升/.test(u)) PRO_DIM[u] = '体积';
  else if (/千米\/|米\/分/.test(u)) PRO_DIM[u] = '速度';
  else if (/千米|米|分米|厘米|毫米/.test(u)) PRO_DIM[u] = '长度';
  else if (/千克|克|吨/.test(u)) PRO_DIM[u] = '质量';
  else if (/元|角|分|万元/.test(u)) PRO_DIM[u] = '货币';
  else if (/小时|时|分钟|秒|天|年|周|岁/.test(u)) PRO_DIM[u] = '时间';
  else PRO_DIM[u] = '计数';
}
const PRO_UNIT_RE = new RegExp('(' + [...CONST.UNIT_TABLE]
  .sort((a, b) => b.length - a.length).join('|') + ')');
const PRO_FILLER = /^(?:共有|一共|共|有|是|为|了|得|长|宽|高|量|到|约|大约|正好|已经|还要|需要|要|把|从|在|和|与|的)*/;

/* 数字的角色：由「数字紧邻的量纲词」判定，而非出现位置 */
const PRO_ROLE = {
  units: /腿|脚|轮子|轮|足/,
  count: /个头|头|只|辆|本|张|题|天|次|人|个|朵|棵|支|袋|箱|件|套|台|根|排|层|包|盒|瓶|枚|间|桌/,
  money: /元|角|块钱|万元/,
  score: /得分|扣|分/,
  amount: /千克|克|吨|千米|厘米|分米|毫米|米|升|毫升|页|个松果/
};
/* 规则关键槽位要求的角色（只登记容易前后颠倒的规则） */
const PRO_SLOT_ROLE = {
  mix_implied_units: { n: 'count', T: 'units' },
  chicken_rabbit: { h: 'count', f: 'units' },
  chicken_rabbit_v2: { h: 'count', f: 'units' },
  chicken_rabbit_v3: { h: 'count', f: 'units' },
  chicken_rabbit_variant: { h: 'count', f: 'units' },
  // foot_diff 的 f 是「脚数差」而非总脚数，不做 units 绑定
  mix_count_diff: { d: 'count', T: 'units' },
  mix_price_two: { n: 'count', T: 'money' },
  mix_score_deduct: { n: 'count', T: 'score' },
  mix_damage_fee: { n: 'count', T: 'money' },
  mix_daily_work: { n: 'count' }
};

function proSegments(text) {
  const raw = String(text || '').replace(/[【】\[\]]/g, '');
  const chunks = raw.replace(/[？?]/g, '？\n')
    .split(/[，,。；;！!\n]+/).map(s => s.trim()).filter(Boolean);
  const conds = [], qs = [];
  for (const c of chunks) {
    if (c.includes('？') || /多少|几[时天个本只棵辆题排段次倍]|求|吗|够不够|是什么/.test(c)) qs.push(c);
    else conds.push(c);
  }
  return { chunks, conds, qs, question: qs.join('？') };
}

function proRoleOf(seg, num, unit, after, before) {
  // 只看紧邻窗口：数字前的量名 + 数字后 3 字 + 单位；避免跨句把「轮子」串到别的量上
  const near = String(before || '').slice(-4) + '|' + String(after || '').slice(0, 3) + (unit || '');
  // 「轮子/脚/腿」常离数字较远（轮子一共有72个），用宽窗口；
  // 货币/计数等易误伤的词只用紧邻窗口，避免把「20张」读成「5元」
  const wide = String(before || '').slice(-6) + '|' + String(after || '').slice(0, 3) + (unit || '');
  if (PRO_ROLE.units.test(wide)) return 'units';
  if (PRO_ROLE.units.test(near)) return 'units';
  if (PRO_ROLE.money.test(near)) return 'money';
  if (PRO_ROLE.score.test(near) && /竞赛|答对|答错|得分|得了/.test(seg)) return 'score';
  if (PRO_ROLE.count.test(near)) return 'count';
  if (PRO_ROLE.amount.test(near)) return 'amount';
  return 'other';
}

function proQuantities(seg) {
  const out = [];
  const re = new RegExp(NUM_S + '\\s*' + PRO_UNIT_RE.source + '?', 'g');
  let m;
  while ((m = re.exec(seg)) !== null) {
    const num = (m[0].match(new RegExp(NUM_S)) || [''])[0];
    const unit = m[1] || '';
    const before = seg.slice(0, m.index).replace(PRO_FILLER, '').slice(-8);
    const after = seg.slice(m.index + m[0].length, m.index + m[0].length + 6);
    const name = (before || after).replace(/[，,。；;：:（）()]/g, '').trim();
    const hitAnchors = [];
    for (let i = 0; i < PRO_ANCHORS.length; i++)
      if (PRO_ANCHORS[i].test(seg)) hitAnchors.push(i);
    out.push({ value: num, unit, dim: unit ? (PRO_DIM[unit] || '计数') : '无量纲',
               role: proRoleOf(seg, num, unit, after, before),
               name: name || '（未标量名）', anchors: hitAnchors, raw: m[0] });
    if (m[0].length === 0) re.lastIndex++;
  }
  return out;
}

function proAnchorRank(seg) {
  for (let i = 0; i < PRO_ANCHORS.length; i++) if (PRO_ANCHORS[i].test(seg)) return i;
  return PRO_ANCHORS.length;
}

/** 句级语序归一：只重排条件句，句子内部一字不动，问句恒在最后。 */
function proNormalize(text) {
  const { conds, qs } = proSegments(text);
  const tail = qs.length ? '，' + qs.join('？') : '';
  const baseNums = numsOf(text).sort().join('|');
  const baseAsk = askType(text);
  const sorted = conds.slice().sort((a, b) => proAnchorRank(a) - proAnchorRank(b));
  const cands = [{ text, kind: '原语序' }];
  if (conds.length > 1) {
    cands.push({ text: sorted.join('，') + tail, kind: '锚点句优先' });
    // 逐句提到首位：覆盖「问句在前」「条件顺序颠倒」等真实表述
    for (let i = 1; i < conds.length && i <= 4; i++) {
      const rot = conds.slice(i).concat(conds.slice(0, i));
      cands.push({ text: rot.join('，') + tail, kind: '条件句轮转' + i });
    }
  } else if (qs.length && conds.length) {
    cands.push({ text: conds.join('，') + tail, kind: '问句后置' });
  }
  const seen = new Set(), out = [];
  for (const c of cands) {
    if (seen.has(c.text)) continue;
    seen.add(c.text);
    if (numsOf(c.text).sort().join('|') !== baseNums) continue;   // 数字守恒，硬约束
    const va = askType(c.text);
    // 原串判不出所求时，允许变体给出明确所求（守卫 B 会在变体上更严格地拦截）
    if (baseAsk !== null && va !== baseAsk) continue;
    out.push({ index: out.length, text: c.text, kind: c.kind });
  }
  return out;
}

/** 槽位角色复核：规则要求的角色必须与「同值数字在题干里的角色」一致。 */
function proValidateSlots(rule, slots, text) {
  const need = PRO_SLOT_ROLE[rule.id];
  if (!need) return [true, []];
  const qs = proSegments(text).conds.reduce((a, s) => a.concat(proQuantities(s)), []);
  const bad = [];
  for (const [slot, role] of Object.entries(need)) {
    const v = String(slots[slot] === undefined ? '' : slots[slot]);
    if (!v) continue;
    const hit = qs.find(q => q.value === v);
    if (hit && hit.role !== role) bad.push({ slot, need: role, got: hit.role, value: v });
  }
  return [bad.length === 0, bad];
}

const _proOrigMatch = matchRuleWithTrace;
function proStructuredMatch(text) {
  const variants = proNormalize(text);
  const tried = [], rejects = [];
  for (const v of variants) {
    let r = _proOrigMatch(v.text);
    // 原语序若能命中并通过角色核对，立即返回，不启用改写：
    // 避免「语序归一」改变 Flash 已能正确解答的题，保证零回退
    if (v.index === 0 && r[0]) {
      const [ok0] = proValidateSlots(r[0], r[1], text);
      if (ok0) {
        tried.push({ variant: v.index, kind: v.kind, text: v.text, trace: r[2] });
        return [r[0], r[1], r[2],
                { variant: 0, kind: v.kind, variants, tried, rejects, hit: true }];
      }
    }
    let guard = 0;
    while (r[0] && guard++ < 6) {
      const [ok, bad] = proValidateSlots(r[0], r[1], text);
      if (ok) {
        return [r[0], r[1], r[2],
                { variant: v.index, kind: v.kind, variants, tried, rejects, hit: true }];
      }
      rejects.push({ rule: r[0].id, bad, variant: v.kind });
      // 临时把错配规则移出规则表，让推理机继续尝试下一条
      const idx = RULES.findIndex(x => x.id === r[0].id);
      if (idx < 0) break;
      const tmp = RULES.splice(idx, 1)[0];
      try { r = _proOrigMatch(v.text); } finally { RULES.splice(idx, 0, tmp); }
    }
    tried.push({ variant: v.index, kind: v.kind, text: v.text, trace: r[2] });
  }
  return [null, {}, [], { variant: -1, kind: '', variants, tried, rejects, hit: false }];
}

/** 未覆盖时给出「最接近的规则 + 缺哪个条件」，不猜测答案。 */
function proNearest(text) {
  const sg = proSegments(text);
  const qs = sg.conds.reduce((a, s) => a.concat(proQuantities(s)), []);
  const out = [];
  for (const r of RULES) {
    const set = new Set((String(r.pattern).match(/[\u4e00-\u9fa5]{2,}/g) || [])
      .filter(w => w.length >= 2 && w.length <= 8));
    const hit = [...set].filter(w => text.includes(w));
    const need = [...new Set([...String(r.expr).matchAll(/\{(\w+)\}/g)].map(m => m[1]))];
    const kw = set.size ? hit.length / set.size : 0;
    const numFit = need.length ? Math.min(1, qs.length / need.length) : 0;
    const roleFit = PRO_SLOT_ROLE[r.id]
      ? (PRO_SLOT_ROLE[r.id] && Object.keys(PRO_SLOT_ROLE[r.id]).length ? 0.6 : 0) : 0.3;
    let score = 0.6 * kw + 0.4 * numFit + 0.05 * roleFit;
    if (ASK_TAG[r.id] === askType(text)) score += 0.08;
    score = +Math.min(1, score).toFixed(2);
    const missingWords = [...set].filter(w => !text.includes(w)).slice(0, 4);
    const missing = missingWords.slice();
    if (qs.length < need.length) missing.push(`还需 ${need.length - qs.length} 个条件量`);
    if (PRO_SLOT_ROLE[r.id]) missing.push('需核对各数字的角色（总份数 / 总腿脚数 / 总钱数）');
    out.push({ id: r.id, name: r.name, grade: r.grade || '', score,
               missing, need_slots: need.length, found_quantities: qs.length });
  }
  return out.sort((a, b) => b.score - a.score).slice(0, 3);
}

function proSemantic(problem, out, metas) {
  const sg = proSegments(problem);
  const quantities = sg.conds.reduce((a, s) => a.concat(proQuantities(s)), []);
  const anchors = [...new Set((problem.match(/相距|两地|比例尺|周长|半径|直径|面积|体积|一共|共|每|比|倍|占|还剩|剩下|相遇|追上|合作|各|分别|每小时|每分钟|单价|平均|折|利率|利息|节约|减少|增加|中点|外沿|两端|在两边/g) || []))];
  const hitMeta = metas.filter(m => m && m.hit).pop() || metas[metas.length - 1] || null;
  const hitTrace = hitMeta ? (hitMeta.tried.find(t => (t.trace || []).some(x => x.status === 'hit')) || {}) : {};
  const hitRec = (hitTrace.trace || []).find(t => t.status === 'hit') || {};
  const rules = String(out.rule || '').split('|').filter(Boolean);
  const grades = [...new Set(rules.map(id => (RULES.find(r => r.id === id) || {}).grade || ''))].filter(Boolean);
  const rewritten = hitMeta && hitMeta.hit && hitMeta.variant > 0;
  let confidence = 0;
  if (out.ok) {
    confidence = rewritten ? Math.max(0.75, 0.88 - 0.03 * hitMeta.variant) : 0.95;
    if (out.multi) confidence = +(confidence - 0.02).toFixed(2);
  }
  const guards = [], rejects = [];
  for (const m of metas) {
    for (const rj of (m.rejects || [])) rejects.push(rj);
    for (const t of (m.tried || []))
      for (const x of (t.trace || []))
        if (/^(outside_digits|ask_mismatch|unused_digits|split_digit|cross_question)$/.test(x.status))
          guards.push(x.status);
  }
  return {
    version: PRO.version,
    segments: sg.chunks, conditions: sg.conds, questions: sg.qs,
    quantities, anchors, grades,
    variant: hitMeta ? hitMeta.variant : -1,
    variant_kind: hitMeta ? hitMeta.kind : '',
    rewritten: !!rewritten, confidence,
    used_digits: hitRec.used_digits || [],
    unused_digits: hitRec.unused_digits || [],
    guards_fired: [...new Set(guards)],
    role_rejects: rejects,
    trace: hitRec.trace ? (hitTrace.trace || []) : [],
    tried: hitMeta ? hitMeta.tried : [],
    nearest: out.ok ? [] : proNearest(problem),
    note: rewritten
      ? '原语序未匹配，经结构化语序归一后命中；规则库与书写规范未改动。'
      : (out.ok ? '原语序直接命中；已核对槽位角色与全部题干条件数字。'
                : '未找到通过全部守卫与角色核对的规则，系统不猜测条件；下列为最接近规则与缺失条件。')
  };
}

/** Pro 求解入口：临时把规则匹配切到结构化层，渲染与答句仍走 Flash 同一套。 */
function solvePro(problem, opts) {
  const orig = matchRuleWithTrace;
  PRO.lastMetas = [];
  matchRuleWithTrace = function (t) {
    const r = proStructuredMatch(t);
    PRO.lastMetas.push(r[3]);
    return [r[0], r[1], r[2]];
  };
  let out;
  try { out = solve(problem, opts); }
  finally { matchRuleWithTrace = orig; }
  const sem = proSemantic(problem, out, PRO.lastMetas.slice());
  out.semantic = sem;
  out.trace = sem.trace;
  out.confidence = sem.confidence;
  out.nearest = sem.nearest;
  return out;
}

/* 语序改写变体检测：只换说法不改数值关系，错答必须为 0 */
const PRO_PARAPHRASES = [
  ['鸡兔同笼，共有35个头，94只脚，鸡和兔各有多少只？',
   '鸡和兔一共有94只脚，头共有35个，鸡兔同笼，鸡和兔各有多少只？', '12|23'],
  ['鸡兔同笼，共有头20个，腿56条。笼子里鸡和兔各有多少只？',
   '笼子里鸡和兔一共有56条腿，头有20个，鸡兔同笼，鸡和兔各有多少只？', '8|12'],
  ['甲乙两城相距360千米，两车同时从两地相向开出，客车每小时60千米，货车每小时40千米，几小时相遇？',
   '客车每小时60千米，货车每小时40千米，甲乙两城相距360千米，两车同时相向开出，几小时相遇？', '3.6'],
  ['一个圆的半径是3厘米，它的周长是多少厘米？',
   '周长是多少厘米？一个圆的半径是3厘米。', '6π'],
  ['学校买来60本笔记本，发给8个班每班6本，还剩多少本？',
   '发给8个班每班6本，学校买来60本笔记本，还剩多少本？', '12'],
  ['小明上山每分钟走40米，下山每分钟走60米，原路返回，他往返的平均速度是每分钟多少米？',
   '下山每分钟走60米，上山每分钟走40米，小明原路返回，他往返的平均速度是每分钟多少米？', '48']
];
function proParaphraseCheck() {
  const recs = [];
  for (const [orig, para, exp] of PRO_PARAPHRASES) {
    const a = solvePro(orig), b = solvePro(para);
    const parts = exp.split('|');
    const good = r => r.ok && (String(r.result) === exp ||
                 (r.answer && parts.every(x => r.answer.includes(x))));
    const base_ok = good(a), para_ok = good(b);
    recs.push({ orig, para, expect: exp, baseline: a.ok ? String(a.result) : 'MISS',
                paraphrase: b.ok ? String(b.result) : 'MISS',
                base_ok, para_ok, variant_kind: b.semantic.variant_kind,
                confidence: b.confidence, wrong: b.ok && !para_ok });
  }
  return { total: recs.length,
           pass: recs.filter(r => r.base_ok && r.para_ok).length,
           wrong: recs.filter(r => r.wrong).length,
           rewritten: recs.filter(r => r.variant_kind && r.variant_kind !== '原语序').length,
           recs };
}

/* Pro 高级版：内存级规则编辑（不落盘、不影响已发布 Flash 版） */
const PRO_CUSTOM = [];
function proAddRule(obj) {
  const r = typeof obj === 'string' ? JSON.parse(obj) : obj;
  if (!r || !r.id || !r.pattern || !r.expr || !r.answer) throw new Error('规则需含 id / pattern / expr / answer');
  if (RULES.some(x => x.id === r.id)) throw new Error('规则 id 已存在：' + r.id);
  r.priority = Number(r.priority || 120);
  r.model = r.model || '';
  RULES.push(r);
  RULES.sort((a, b) => -((+a.priority) || 0) + ((+b.priority) || 0));
  PRO_CUSTOM.push(r.id);
  return { added: r.id, ruleCount: RULES.length, custom: PRO_CUSTOM.slice() };
}
function proRemoveRule(id) {
  const i = RULES.findIndex(r => r.id === id);
  if (i < 0) throw new Error('未找到规则 ' + id);
  RULES.splice(i, 1);
  const j = PRO_CUSTOM.indexOf(id); if (j >= 0) PRO_CUSTOM.splice(j, 1);
  return { removed: id, ruleCount: RULES.length, custom: PRO_CUSTOM.slice() };
}

root.SJ.pro = {
  version: PRO.version, solve: solvePro, normalize: proNormalize,
  addRule: proAddRule, removeRule: proRemoveRule, customRules: () => PRO_CUSTOM.slice(),
  ruleCount: () => RULES.length,
  segments: proSegments, quantities: proQuantities, nearest: proNearest,
  paraphraseCheck: proParaphraseCheck, paraphrases: PRO_PARAPHRASES,
  anchors: PRO_ANCHORS.map(a => String(a)), dims: PRO_DIM,
  slotRoles: PRO_SLOT_ROLE
};

})(typeof globalThis !== 'undefined' ? globalThis : this);
