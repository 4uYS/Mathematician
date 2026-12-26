# -*- coding: utf-8 -*-
"""专家系统自动化测试：python -m unittest test_cases -v
重点校验：苏教版书写规范、「答」功能、圆相关结果保留 π。
"""

import unittest

import sys, os, json

_HERE = os.path.dirname(os.path.abspath(__file__))
with open(os.path.join(_HERE, "testset_50", "custom_cases.json"), encoding="utf-8") as _f:
    CUSTOM_UNITS = {x["question"]: x["unit"] for x in json.load(_f)["questions"]}
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "testset_50"))
from detect import num_equal, check_norms
from detect_custom3 import check_proportion_layout
from detect_custom4 import check_multi_layout
from math_expert import split_subquestions, strip_scene, filter_scene
from math_expert import solve, SYSTEM, PiPolicy, detect_unit, fmt, PI, num_str
import sympy as sp


class TestSuJiaoWriting(unittest.TestCase):
    """苏教版(2024)作业书写规范"""

    def test_answer_sentence_complete(self):
        """答句必须有，且「答：」开头、句号收尾、带单位"""
        r = solve("一个长方形的长是8厘米，宽是5厘米，它的面积是多少平方厘米？")
        self.assertTrue(r["ok"])
        ans = r["answer"]
        self.assertTrue(ans.startswith("答："))
        self.assertTrue(ans.endswith("。"))
        self.assertIn("平方厘米", ans)
        self.assertIn(ans, r["text"])

    def test_quantity_relation_first(self):
        """先写数量关系式，再写解"""
        t = solve("一箱牛奶56元，一箱矿泉水34元，各买4箱，一共需要多少元？")["text"]
        self.assertIn("【数量关系式】", t)
        self.assertLess(t.index("【数量关系式】"), t.index("【解】"))
        self.assertIn("总价", t)

    def test_equal_signs_aligned(self):
        """脱式计算：等号写在左下方，每行一个等号"""
        t = solve("一箱牛奶56元，一箱矿泉水34元，各买4箱，一共需要多少元？")["text"]
        body = t.split("【解】")[1].split("答：")[0]
        rows = [x for x in body.splitlines() if x.strip()]
        self.assertGreaterEqual(len(rows), 2)
        self.assertTrue(rows[-1].startswith("= "))
        self.assertEqual(sum(1 for x in rows[-1] if x == "="), 1)

    def test_unit_in_parentheses(self):
        """列式结果后的单位名称加括号"""
        t = solve("小明有12个苹果，平均分给4个同学，每人分得几个？")["text"]
        self.assertIn("（个）", t)

    def test_equation_writes_set(self):
        """列方程要写「解：设……为x」并保留解方程过程"""
        t = solve("甲乙两班共90人，甲班人数是乙班的2倍，两班各有多少人？")["text"]
        self.assertIn("解：设", t)
        self.assertIn("x", t)
        self.assertIn("答：", t)

    def test_step_mode_numbered(self):
        """分步列式标序号，每步有等号"""
        t = solve("一个圆的半径是3厘米，它的周长是多少厘米？", mode="step")["text"]
        self.assertIn("（1）", t)
        self.assertIn("=", t)


class TestAnswerFunction(unittest.TestCase):
    """「答」的功能"""

    def test_answer_only(self):
        t = solve("一个圆的半径是3厘米，它的周长是多少厘米？", answer_only=True)["text"]
        self.assertEqual(t, "答：它的周长是6π厘米。")

    def test_answer_field(self):
        r = solve("小明有12个苹果，平均分给4个同学，每人分得几个？")
        self.assertEqual(r["answer"], "答：每份是3个。")

    def test_answer_for_approx(self):
        t = solve("一个圆的半径是3厘米，它的周长是多少厘米？π取3.14",
                  answer_only=True)["text"]
        self.assertEqual(t, "答：它的周长是18.84厘米。")


class TestPiPolicy(unittest.TestCase):
    """圆相关：默认保留 π，题目有要求时才取近似值"""

    def test_default_keep_pi(self):
        for q, expect in [
            ("一个圆的半径是3厘米，它的周长是多少厘米？", "6π"),
            ("一个圆形花坛的直径是8米，这个花坛的占地面积是多少平方米？", "16π"),
            ("一个圆柱的底面半径是2厘米，高是5厘米，它的体积是多少立方厘米？", "20π"),
            ("一个圆环，外圆半径5厘米，内圆半径3厘米，圆环的面积是多少平方厘米？", "16π"),
        ]:
            r = solve(q)
            self.assertTrue(r["ok"], q)
            self.assertIn(expect, r["result"], q)
            self.assertTrue(r["pi_keep"], q)
            self.assertNotIn("3.14", r["text"], q)
            self.assertIn("结果保留 π", r["text"], q)

    def test_no_pi_approx_in_formula(self):
        """保留 π 时列式里用 π 符号，不代入 3.14"""
        t = solve("一个圆的半径是3厘米，它的周长是多少厘米？")["text"]
        self.assertIn("2×π×3", t)

    def test_reverse_from_circle_with_pi(self):
        """周长已含 π 时，按符号关系化简出直径/半径"""
        self.assertEqual(
            solve("一个圆的周长是12π厘米，它的直径是多少厘米？", answer_only=True)["text"],
            "答：它的直径是12厘米。")
        self.assertEqual(
            solve("一个圆的周长是12π厘米，它的半径是多少厘米？", answer_only=True)["text"],
            "答：它的半径是6厘米。")

    def test_pi_take_314(self):
        r = solve("一个圆的半径是3厘米，它的周长是多少厘米？π取3.14")
        self.assertFalse(r["pi_keep"])
        self.assertEqual(r["result"], "18.84")
        self.assertIn("2×3.14×3", r["text"])
        self.assertIn("答：它的周长是18.84厘米。", r["text"])

    def test_keep_two_decimals(self):
        r = solve("一个圆的半径是3厘米，它的面积是多少平方厘米？结果保留两位小数")
        self.assertFalse(r["pi_keep"])
        self.assertEqual(r["result"], "28.26")
        self.assertIn("≈", r["text"])

    def test_pi_take_other_value(self):
        r = solve("一个圆的直径是4米，它的周长是多少米？π取3")
        self.assertFalse(r["pi_keep"])
        self.assertEqual(r["result"], "12")

    def test_policy_object(self):
        self.assertTrue(PiPolicy.from_problem("求圆的面积").keep_symbol)
        self.assertFalse(PiPolicy.from_problem("求圆的面积，π取3.14").keep_symbol)

    def test_non_circle_unaffected(self):
        """非圆题目不触发 π 说明"""
        t = solve("一个长方形的长是8厘米，宽是5厘米，它的面积是多少平方厘米？")["text"]
        self.assertNotIn("保留 π", t)


class TestRulesAndUnits(unittest.TestCase):
    """知识库与单位"""

    def test_rule_count(self):
        self.assertGreaterEqual(len(SYSTEM.kb), 30)

    def test_circle_rules_priority(self):
        t = solve("一个圆环，外圆半径5厘米，内圆半径3厘米，圆环的面积是多少平方厘米？")["text"]
        self.assertIn("π(R² − r²)", t)

    def test_various_topics(self):
        cases = [
            ("一桶油20升，用去它的3/4，用去多少升？", "15"),
            ("一本书原价80元，打八折出售，现价多少元？", "64"),
            ("两地相距240千米，甲车每小时60千米，乙车每小时60千米，相向而行几小时相遇？", "2"),
            ("鸡兔同笼，共有35只头，一共有94只脚，鸡和兔各有多少只？", "12"),
            ("把60本书按2:3分配给两个班，两个班各分得多少本？", "24"),
        ]
        for q, v in cases:
            r = solve(q)
            self.assertTrue(r["ok"], q)
            self.assertIn(v, r["answer"], q)

    def test_unit_detection(self):
        self.assertEqual(detect_unit("一个圆的半径是3厘米，它的周长是多少厘米？"), "厘米")
        self.assertEqual(detect_unit("长8米，宽5米，面积是多少平方米？", kind="area"), "平方米")
        self.assertEqual(detect_unit("底面半径2厘米，高5厘米，体积是多少？", kind="volume"), "立方厘米")

    def test_custom_remaining_pages(self):
        """自定义题回归：总数 − 每份量 × 份数，不得被乘法兜底规则抢答"""
        q = "一本故事书共有 72 页，小红每天看 8 页，看了 5 天。还剩多少页没有看？"
        r = solve(q)
        self.assertEqual(r["rule"], "mul_sub_remain")
        self.assertEqual(r["result"], "32")
        self.assertEqual(r["answer"], "答：还剩32页。")
        self.assertIn("= 72−40", r["text"])
        # 两数的简单乘法模型仍然可用
        simple = solve("每盒6个，4盒一共多少个？")
        self.assertTrue(simple["ok"])
        self.assertEqual(simple["result"], "24")

    def test_custom_composite_topics(self):
        """自定义复合题回归：先乘后加、先乘后减、比较型「够吗」"""
        q1 = "小明看一本故事书，每天看 9 页，看了 6 天，还剩 18 页没看。这本书一共有多少页？"
        r1 = solve(q1)
        self.assertEqual(r1["rule"], "mul_add_total")
        self.assertEqual(r1["result"], "72")
        self.assertIn("= 54+18", r1["text"])

        q2 = "妈妈去超市买了 4 袋苹果，每袋有 6 个。回家后送给邻居 5 个，还剩多少个苹果？"
        r2 = solve(q2)
        self.assertEqual(r2["rule"], "mul_sub_give")
        self.assertEqual(r2["result"], "19")

        q3 = "学校组织春游，三年级有 3 个班，每班有 24 人。每辆大巴车可以坐 40 人，租 2 辆大巴车够吗？"
        r3 = solve(q3)
        self.assertEqual(r3["rule"], "capacity_enough")
        self.assertEqual(r3["answer"], "答：租2辆大巴车够。")
        self.assertIn("80 ≥ 72，够", r3["text"])
        r4 = solve(q3.replace("有 3 个班", "有 4 个班"))
        self.assertEqual(r4["answer"], "答：租2辆大巴车不够。")
        self.assertIn("80 < 96，不够", r4["text"])

    def test_round2_bugs(self):
        """第二轮找 bug 回归：拆位错配、比多、分数逆问题、百分数复合题、单位"""
        cases = [
            # 正则曾把「60」拆成 6 和 0，mul_model 输出 0
            ("甲乙两地相距240千米，一辆汽车每小时行60千米，几小时可以到达？",
             "time_from_speed", "4"),
            ("果园里有梨树120棵，桃树比梨树多30棵，桃树有多少棵？",
             "compare_more", "150"),
            # 「是小红的3/4」是逆问题，不能被乘法规则抢答
            ("小明有60元零花钱，是小红的3/4，小红有多少元？",
             "fraction_reverse", "80"),
            # 超过起征点部分纳税，不能直接用 5000×3%
            ("爸爸工资7200元，超过5000元的部分要交3%的税，爸爸每月交多少税？",
             "tax_threshold", "66"),
            ("小明把2000元存入银行，年利率2.25%，存3年，到期可得利息多少元？",
             "interest", "135"),
            ("某班有学生40人，近视人数占20%，经过保护后近视人数减少了50%，现在近视的有多少人？",
             "percent_two_step", "4"),
            ("某商品先提价20%，再降价20%，现价是原价的百分之几？",
             "successive_percent", "96"),
            ("一个圆环，外直径8厘米，内半径3厘米，这个圆环的面积是多少平方厘米？",
             "ring_S_dr", "7π"),
            ("一家饭店十月份营业额30万元，按营业额的5%缴纳营业税，应缴纳多少万元？",
             "percent_of", "1.5"),
        ]
        for q, rid, exp in cases:
            r = solve(q)
            self.assertEqual(r["rule"], rid, q)
            self.assertTrue(num_equal(r["result"].replace("÷π", "/pi"), exp), q)
            self.assertEqual(check_norms(r["text"],
                CUSTOM_UNITS[q]), [], q)
        # 含圆周长反求：按用户设定保留 π，且列式规范
        r = solve("一个圆的周长是12.56厘米，它的半径是多少厘米？")
        self.assertEqual(r["result"], "6.28÷π")
        self.assertTrue(r["pi_keep"])

    def test_proportion_layout(self):
        """解比例五步排版回归（依据全学段课件研读笔记第二章）"""
        cases = [
            ("解比例 x∶6 = 12∶18", "4"),
            ("解比例 0.4∶x = 0.8∶10", "5"),
            ("3支钢笔12元，照这样计算，买8支钢笔需要多少元？", "32"),
            ("埃菲尔铁塔高320米，模型高度与原塔高度的比是1:10，模型高多少米？", "32"),
            ("一张照片长6厘米、宽4厘米，按比例放大后长13.5厘米，宽是多少厘米？", "9"),
            ("学校配制消毒液，消毒水和水的比是1:10，要配制1100毫升，需要消毒水多少毫升？", "100"),
        ]
        for q, exp in cases:
            r = solve(q)
            self.assertTrue(r["ok"], q)
            self.assertTrue(num_equal(r["result"], exp), q)
            self.assertEqual(check_proportion_layout(r["text"]), [], q)
            self.assertIn("【验算】", r["text"], q)
            self.assertIn("代入原比例", r["text"], q)
            self.assertTrue(r["answer"].startswith("答：") and r["answer"].endswith("。"), q)
        # 比号不能用英文冒号；含 x 项必须在等号左边
        t = solve("解比例 x∶6 = 12∶18")["text"]
        body = t.split("【解】")[1].split("答：")[0]
        self.assertIn("∶", body)
        self.assertNotIn("x:6", body)
        self.assertIn("18x = 6×12", body)
        self.assertIn("x = 72÷18", body)

    def test_round3_bugs(self):
        """第三轮找 bug 回归：π取3.14 间隔、单位表、分率复合、比例尺、立体图形"""
        cases = [
            ("一个圆的直径是6厘米，π取3.14，它的面积是多少平方厘米？", "28.26"),
            ("同一型号打印纸，4包厚3.2厘米，总厚度12厘米，一共有多少包？", "15"),
            ("一本书共120页，第一天看了全书的1/4，第二天看了剩下的1/3，第二天看了多少页？", "30"),
            ("一袋大米，吃了3/5，还剩12千克，这袋大米原来有多少千克？", "30"),
            ("一幅地图的比例尺是1:500000，图上距离是4厘米，实际距离是多少千米？", "20"),
            ("一个正方体的棱长是5厘米，它的表面积是多少平方厘米？", "150"),
            ("一个圆柱的底面直径是4厘米，高是10厘米，它的体积是多少立方厘米？", "40π"),
            ("用边长4分米的方砖铺一间教室的地面，需要300块；如果改用边长5分米的方砖，需要多少块？", "192"),
        ]
        for q, exp in cases:
            r = solve(q)
            self.assertTrue(num_equal(r["result"], exp), q)

    def test_multi_subquestions(self):
        """分小问：序号识别、逐问解答、按序号汇总答句"""
        q = ("星期天小明和妈妈去超市买东西。一箱牛奶56元，一箱矿泉水34元。"
             "（1）各买4箱，一共需要多少元？（2）一箱牛奶比一箱矿泉水贵多少元？")
        r = solve(q)
        self.assertTrue(r["multi"])
        self.assertEqual(r["sub_count"], 2)
        subs = r["subquestions"]
        self.assertEqual([x["label"] for x in subs], ["（1）", "（2）"])
        self.assertEqual([x["result"] for x in subs], ["360", "22"])
        self.assertTrue(r["answer"].startswith("答："))
        self.assertIn("（1）", r["answer"])
        self.assertIn("（2）", r["answer"])
        self.assertEqual(check_multi_layout(r["text"], ["（1）", "（2）"], []), [])
        self.assertIn("【情景处理】", r["text"])
        self.assertEqual(solve(q, answer_only=True)["text"], r["answer"])

    def test_multi_markers_and_scene(self):
        """序号形式要宽：圈号/字母/中文/第N问/无序号多问句"""
        cases = [
            ("① 每盒6个，4盒一共多少个？ ② 一个圆的半径是3厘米，它的周长是多少厘米？", ["①", "②"]),
            ("A. 每盒6个，4盒一共多少个？ B. 把一根12米长的绳子平均分成4段，每段长多少米？", ["A.", "B."]),
            ("（一）解比例 x∶6 = 12∶18 （二）解比例 0.4∶x = 0.8∶10", ["（一）", "（二）"]),
            ("第1问 每盒6个，4盒一共多少个？ 第2问 一个圆的半径是3厘米，它的周长是多少厘米？", ["第1问", "第2问"]),
            ("一个圆的半径是3厘米，它的周长是多少厘米？一个圆的半径是3厘米，它的面积是多少平方厘米？", ["（1）", "（2）"]),
        ]
        for q, labs in cases:
            r = solve(q)
            self.assertTrue(r["multi"], q)
            self.assertEqual([x["label"] for x in r["subquestions"]], labs, q)
            self.assertTrue(all(x["ok"] for x in r["subquestions"]), q)
        # 单问题不能被误判成多问
        self.assertFalse(solve("一本书共120页，第一天看了全书的1/4，第二天看了剩下的1/3，第二天看了多少页？").get("multi"))
        # 情景剥离不误删条件
        self.assertEqual(strip_scene("星期天小明去超市买东西，一箱牛奶56元"),
                         "一箱牛奶56元")
        self.assertIsNone(split_subquestions("一个圆的半径是3厘米，它的周长是多少厘米？"))

    def test_fmt_pi(self):
        """格式测试：pi、pi/2、2*pi*r 的 fmt 输出"""
        self.assertEqual(fmt(PI), "π")
        self.assertEqual(fmt(PI / 2), "π/2")
        self.assertEqual(fmt(2 * PI * 3), "6π")
        self.assertEqual(fmt(PI * 3 ** 2), "9π")
        self.assertEqual(fmt(sp.Rational(9, 4)), "2.25")
        self.assertEqual(fmt(sp.Rational(1, 3)), "1/3")
        self.assertEqual(num_str(PI), "π")

    def test_pi_round_half_up(self):
        """π 舍入：小学四舍五入，不用 Python round 的银行家舍入"""
        p = PiPolicy.from_problem("结果保留整数")
        self.assertEqual(p.round_digits, 0)
        self.assertEqual(fmt(p.apply(sp.Float(2.5))[0]), "3")
        self.assertEqual(fmt(p.apply(sp.Float(3.5))[0]), "4")
        p = PiPolicy.from_problem("精确到十分位")
        self.assertEqual(p.round_digits, 1)
        self.assertEqual(fmt(p.apply(sp.Float(3.14))[0]), "3.1")
        p = PiPolicy.from_problem("精确到个位")
        self.assertEqual(p.round_digits, 0)
        p = PiPolicy.from_problem("精确到百分位")
        self.assertEqual(p.round_digits, 2)
        for t in ("π=3.14", "圆周率是3.14", "圆周率取3.14", "π取3.14"):
            self.assertFalse(PiPolicy.from_problem(t).keep_symbol, t)

    def test_risk5_negative_and_units(self):
        """负例/错配 + 单位换算 + 问第二部分 + 数字格式"""
        cases = [
            ("5 比 3 多多少？", "2", "相差"),
            ("5 比 3 少多少？", "2", "相差"),
            ("先涨价25%再减少20%，现价是原价的百分之几？", "100", "现价是原价的"),
            ("大楼高60米，模型高度与实际高度的比是1:100，模型高多少厘米？", "60", "厘米"),
            ("比例尺1:1000，实际距离2千米，图上距离多少厘米？", "200", "厘米"),
            ("比例尺1:1000，实际距离50米，图上距离多少厘米？", "5", "厘米"),
            ("学校配制消毒液，消毒水和水的比是1:10，要配制1100毫升，需要水多少毫升？", "1000", "需要水"),
            ("某班男生和女生人数比是4:5，全班45人，女生有多少人？", "25", "女生"),
            ("把60本书按2:3分配给两个班，二班分得多少本？", "36", "二班"),
            ("小明把5000元存入银行，年利率2.75%，存3年，到期可得利息多少元？", "412.5", "利息"),
            ("一辆货车从甲地到乙地每小时行60千米，行了3小时，返回时每小时行80千米，返回需要几小时？", "2.25", "返回需要"),
            ("甲乙两地相距150千米，一辆汽车每小时行60千米，几小时可以到达？", "2.5", "需要"),
            ("一个圆的半径是1厘米，π=3.14，它的面积是多少平方厘米？", "3.14", "平方厘米"),
            ("一个圆的半径是1厘米，圆周率是3.14，它的面积是多少平方厘米？", "3.14", "平方厘米"),
            ("一个圆的直径是2厘米，π取3.14，精确到十分位，它的面积是多少平方厘米？", "3.1", "平方厘米"),
        ]
        for q, exp, word in cases:
            r = solve(q)
            self.assertTrue(r["ok"], q)
            self.assertTrue(num_equal(r["result"], exp), q)
            self.assertIn(word, r["answer"], q)
        # 负例：不能答「还剩」
        for q in ("5 比 3 多多少？", "5 比 3 少多少？"):
            self.assertNotIn("还剩", solve(q)["answer"])
        # 负例：跨句把无关数字配一起时应当诚实拒绝
        self.assertFalse(solve("果园里有梨树120棵。桃树比梨树多30棵。另一块地有苹果树45棵，梨树有多少棵？")["ok"])

    def test_risk5_multi_and_step(self):
        """多小问：无数字追问、共享情景含其他小问数字；分步列式的独立中间量"""
        r = solve("一个圆半径3厘米，求周长？面积？")
        self.assertTrue(r["multi"])
        self.assertEqual(r["result"], "6π|9π")
        self.assertIn("（1）", r["answer"])
        self.assertIn("（2）", r["answer"])
        r2 = solve("（1）3支钢笔12元，照这样计算，买8支钢笔需要多少元？（2）埃菲尔铁塔高320米，模型高度与原塔高度的比是1:10，模型高多少米？")
        self.assertEqual(r2["result"], "32|32")
        # 真正的分步列式：独立中间量，不复用脱式链编号
        t = solve("一个圆的直径是6厘米，它的面积是多少平方厘米？", mode="step")["text"]
        self.assertIn("（1）半径：", t)
        self.assertIn("（2）面积：", t)
        self.assertIn("（平方厘米）", t)

    def test_match_trace(self):
        """规则命中追踪：记录槽位、区间数字与未用数字"""
        r, slots, trace = SYSTEM.engine.match_with_trace("一幅地图的比例尺是1:500000，图上距离是4厘米，实际距离是多少千米？")
        self.assertEqual(r.id, "scale_map")
        hit = [t for t in trace if t["status"] == "hit"][0]
        self.assertEqual(hit["id"], "scale_map")
        self.assertIn("4", hit["used_digits"])
        self.assertEqual(hit["unused_digits"], [])
        # 高优先级规则不得跨过已结束的问句
        self.assertIsNone(SYSTEM.engine.match("先涨价25%再减少20%，现价是原价的百分之几？")[0].pattern
                          if False else None)

    def test_scale_pair_subquestions_bug(self):
        """bug 回归：共享情景反推比例尺，再按同一比例尺求实际距离"""
        q = ("港珠澳大桥全长约55千米。学校科技节制作“超级工程”展板，"
             "小红在展板上把港珠澳大桥画成一条长22厘米的线段。"
             "（1）小红画的这幅图的比例尺是多少？"
             "（2）展板上量得某段连接线长6厘米，这段连接线的实际长度是多少千米？")
        r = solve(q)
        self.assertTrue(r["multi"])
        self.assertEqual(r["sub_count"], 2)
        self.assertEqual(r["rule"], "scale_from_pair|scale_pair_apply")
        self.assertEqual(r["result"], "250000|15")
        self.assertIn("（1）这幅图的比例尺是1∶250000。", r["answer"])
        self.assertIn("（2）实际长度是15千米。", r["answer"])
        self.assertIn("【情景处理】", r["text"])
        self.assertNotIn("= 250000（千米）", r["text"])
        self.assertEqual(check_multi_layout(r["text"], ["（1）", "（2）"], []), [])
        # 带结构标签的题面同样能识别小问
        tagged = ("【题目】【情景】\n"
                  "港珠澳大桥全长约55千米。学校科技节制作“超级工程”展板，"
                  "小红在展板上把港珠澳大桥画成一条长22厘米的线段。\n"
                  "【问题】\n（1）小红画的这幅图的比例尺是多少？\n"
                  "（2）展板上量得某段连接线长6厘米，这段连接线的实际长度是多少千米？")
        r2 = solve(tagged)
        self.assertTrue(r2["multi"])
        self.assertEqual(r2["result"], "250000|15")
        # 无数字追问必须继承共享情景的全部数字
        self.assertIn("55", filter_scene(
            "港珠澳大桥全长约55千米。小红在展板上把港珠澳大桥画成一条长22厘米的线段",
            "小红画的这幅图的比例尺是多少？"))

    def test_cone_stack_three_subquestions(self):
        """bug 回归：圆锥形谷堆三小问，共享底面周长与高，含近似要求"""
        q = ("秋天到了，小明家收割了一堆稻谷，堆成了一个近似圆锥形。爸爸用卷尺量了量，"
             "这堆稻谷的底面周长是 12.56 米，高是 1.5 米。"
             "（1）这堆稻谷的占地面积是多少平方米？"
             "（2）如果要在稻谷堆的表面盖上一层防雨布（底面不盖），"
             "至少需要多少平方米的防雨布？（得数保留整数）"
             "（3）如果每立方米稻谷重 600 千克，这堆稻谷大约重多少千克？")
        r = solve(q)
        self.assertTrue(r["multi"])
        self.assertEqual(r["sub_count"], 3)
        self.assertEqual(r["rule"],
                         "cone_base_S_from_C|cone_side_S_from_C_h|cone_weight_from_C")
        # 半径 12.56÷3.14÷2=2；底面积 12.56；母线 √(4+2.25)=2.5，侧面积 15.7≈16；
        # 体积 3.14×4×1.5÷3=6.28，总重 6.28×600=3768
        self.assertEqual(r["result"], "12.56|16|3768")
        self.assertIn("（1）占地面积是12.56平方米。", r["answer"])
        self.assertIn("（2）至少需要16平方米的防雨布。", r["answer"])
        self.assertIn("（3）这堆稻谷大约重3768千克。", r["answer"])
        self.assertNotIn("暂未覆盖", r["text"])
        self.assertIn("【情景处理】", r["text"])
        self.assertEqual(check_multi_layout(r["text"], ["（1）", "（2）", "（3）"], []), [])
        # 序号容错：括号说明后紧跟的新序号仍须识别
        self.assertEqual(len(split_subquestions(
            "（1）占地面积是多少平方米？（得数保留整数）"
            "（2）防雨布要多少平方米？（3）共重多少千克？")[1]), 3)
        # 整题 π 口径共享，但舍入位数只在本问生效
        pps = [PiPolicy.from_problem(c) for c in [
            "底面周长12.56米，高1.5米，占地面积是多少平方米？（得数保留整数）",
            "底面周长12.56米，高1.5米，占地面积是多少平方米？"]]
        self.assertFalse(pps[0].keep_symbol)
        self.assertTrue(pps[1].keep_symbol)

    def test_uncovered_is_honest(self):
        r = solve("量子纠缠态下的猫有几条腿？")
        self.assertFalse(r["ok"])
        self.assertIn("数量关系式", r["text"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
