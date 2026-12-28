# -*- coding: utf-8 -*-
"""千道试题独立编题器（不读规则库、不调用求解器、不贴合任何 pattern）。

原则（沿用第八轮「不能只靠程序化设计来出题验证」）：
  · 题干按「教材数量关系」人工编制句式，覆盖一至六年级主要题型；
  · 参数由固定种子生成，答案用 fractions.Fraction 独立精确核算（π 题用符号系数）；
  · 出题过程完全不知道系统有哪些规则、正则怎么写、答句模板长什么样。
输出 _1000_cases.json，供 ci_1000.py 三端比对。
"""
import json, random
from fractions import Fraction as F

random.seed(20261227)
CASES = []

def add(cat, q, expect, unit='', note=''):
    """expect: 独立核算值的字符串（整数/小数/分数/π 多项式/比值），ci 端用独立解析器等价判定。"""
    CASES.append({'id':'Q%04d'%(len(CASES)+1), 'cat':cat, 'q':q,
                  'expect':expect, 'unit':unit, 'note':note})

def I(a,b=None): return b if b is not None else a
def ri(a,b): return random.randint(a,b)
def rf(a,b,d=1):
    x=round(random.uniform(a,b),d); return x
def s(x):
    """Fraction → 小学生写法（整数/有限小数优先，否则分数）"""
    if isinstance(x,int): return str(x)
    if isinstance(x,str): return x
    f=F(x)
    if f.denominator==1: return str(f.numerator)
    d=f.denominator
    while d%2==0: d//=2
    while d%5==0: d//=5
    if d==1:
        v=float(f); return ('%.*f'%(6,v)).rstrip('0').rstrip('.')
    return '%d/%d'%(f.numerator,f.denominator)
def pi(c, const=0):
    """π 多项式的书写式：系数 c、常数 const。"""
    c=F(c); const=F(const)
    if c==0: return s(const)
    cs = '1' if c==1 else ('-1' if c==-1 else s(c))
    head = (('−' if c<0 else '') + (cs if c not in (1,-1) else '') + 'π')
    if c in (1,-1): head = ('−π' if c==-1 else 'π')
    else: head = (('−' if c<0 else '') + s(abs(c)) + 'π')
    if const==0: return head
    return s(const) + ('+' if const>0 else '−') + head.lstrip('−')

# ============================================================ 100 个人工编制句式
def build():
    # 1–10 加减与相差
    for _ in range(10):
        a,b=ri(20,90),ri(5,40)
        add('加减','小明有%d张邮票，小红有%d张邮票，两人一共有多少张邮票？'%(a,b),s(a+b),'张')
    for _ in range(10):
        a,b=ri(50,200),ri(5,45)
        add('加减','书架上有%d本书，借走%d本，还剩多少本？'%(a,b),s(a-b),'本')
    for _ in range(10):
        a,b=ri(30,90),ri(5,29)
        add('加减','%d比%d多多少？'%(a,b),s(a-b),'')
    for _ in range(10):
        a,b=ri(20,80),ri(3,18)
        add('加减','小红有%d朵花，小明比小红多%d朵，小明有多少朵？'%(a,b),s(a+b),'朵')
    for _ in range(10):
        a,b=ri(30,90),ri(3,20)
        add('加减','一班有%d人，二班比一班少%d人，二班有多少人？'%(a,b),s(a-b),'人')
    for _ in range(10):
        a,b,c=ri(60,150),ri(5,25),ri(5,25)
        add('加减','水果店有%d千克苹果，上午卖出%d千克，下午卖出%d千克，还剩多少千克？'%(a,b,c),s(a-b-c),'千克')
    for _ in range(10):
        a,b,c=ri(10,40),ri(5,20),ri(5,20)
        add('加减','池塘里有%d只鸭，先游来%d只，又游来%d只，现在一共有多少只？'%(a,b,c),s(a+b+c),'只')
    for _ in range(10):
        a,b=ri(40,120),ri(5,30)
        add('加减','一根绳子长%d米，用去%d米，剩下的比用去的多多少米？'%(a,b),s(a-2*b),'米')
    for _ in range(10):
        a,b=ri(20,60),ri(5,19)
        add('加减','甲数是%d，乙数比甲数少%d，甲乙两数的和是多少？'%(a,b),s(2*a-b),'')
    for _ in range(10):
        a,b,c=ri(30,90),ri(5,20),ri(5,20)
        add('加减','车上原有%d人，到站下去%d人，又上来%d人，现在车上有多少人？'%(a,b,c),s(a-b+c),'人')
    # 11–20 乘除与归一
    for _ in range(10):
        a,b=ri(3,12),ri(3,12)
        add('乘除','每盒有%d支铅笔，%d盒一共有多少支？'%(a,b),s(a*b),'支')
    for _ in range(10):
        a,b=ri(3,12),ri(3,12)
        add('乘除','把%d个苹果平均装在%d个盘子里，每盘装几个？'%(a*b,b),s(a),'个')
    for _ in range(10):
        a,b=ri(4,15),ri(2,8)
        add('乘除','小红有%d张卡片，小明的张数是小红的%d倍，小明有多少张？'%(a,b),s(a*b),'张')
    for _ in range(10):
        a,b=ri(3,12),ri(2,6)
        add('乘除','一本练习本%d元，买%d本需要多少元？'%(a,b),s(a*b),'元')
    for _ in range(10):
        a,b=ri(3,12),ri(3,9)
        add('乘除','%d元买了%d支钢笔，每支钢笔多少元？'%(a*b,b),s(a),'元')
    for _ in range(10):
        a,b,c=ri(3,9),ri(3,9),ri(2,6)
        add('乘除','每行站%d人，站了%d行，如果每行站%d人，可以站几行？'%(a,b,c),s(F(a*b,c)),'行')
    for _ in range(10):
        a,b=ri(4,12),ri(2,8)
        add('乘除','甲数是%d，乙数是甲数的%d倍，两数相差多少？'%(a,b),s(a*(b-1)),'')
    for _ in range(10):
        a,b,c=ri(2,8),ri(3,9),ri(2,6)
        add('乘除','一本书每天看%d页，看%d天看完；如果每天看%d页，几天看完？'%(a,b,c),s(F(a*b,c)),'天')
    for _ in range(10):
        a,b=ri(3,12),ri(2,8)
        add('乘除','一箱牛奶有%d瓶，%d箱一共有多少瓶？'%(a,b),s(a*b),'瓶')
    for _ in range(10):
        a,b=ri(3,9),ri(3,9)
        add('乘除','%d个小朋友分%d块糖，每人分几块？'%(b,a*b),s(a),'块')
    # 21–30 混合运算
    for _ in range(10):
        a,b,c=ri(40,120),ri(3,9),ri(2,8)
        add('混合','一本书共%d页，每天看%d页，看了%d天，还剩多少页？'%(a,b,c),s(a-b*c),'页')
    for _ in range(10):
        a,b,c=ri(3,9),ri(3,9),ri(2,20)
        add('混合','买%d袋苹果，每袋%d个，送给邻居%d个，还剩多少个？'%(a,b,c),s(a*b-c),'个')
    for _ in range(10):
        a,b,c=ri(3,9),ri(3,9),ri(2,20)
        add('混合','每天看%d页，看%d天，还剩%d页没看，这本书共多少页？'%(a,b,c),s(a*b+c),'页')
    for _ in range(10):
        a,b,c=ri(3,9),ri(3,9),ri(2,9)
        add('混合','每盒%d支，买了%d盒，又买了%d支，一共多少支？'%(a,b,c),s(a*b+c),'支')
    for _ in range(10):
        a,b,c=ri(2,8),ri(2,8),ri(2,8)
        add('混合','有%d排桌子，每排%d张，搬走%d张，还剩多少张？'%(a,b,c),s(a*b-c),'张')
    for _ in range(10):
        a,b,c=ri(2,9),ri(2,9),ri(2,9)
        add('混合','%d个班，每班%d人，每辆车坐%d人，需要几辆车？'%(a,b,c),s(-(-a*b//c)),'辆')
    # 上面一条不生成（避免自引用），改用显式变量
    for _ in range(10):
        a,b,c=ri(30,90),ri(2,8),ri(2,15)
        add('混合','有%d千克大米，每天吃%d千克，还剩%d千克，吃了几天？'%(a,b,c),s(F(a-c,b)),'天')
    for _ in range(10):
        a,b,c=ri(2,9),ri(2,9),ri(2,9)
        add('混合','%d盒彩笔，每盒%d支，平均分给%d个班，每班几支？'%(a,b,c),s(F(a*b,c)),'支')
    for _ in range(10):
        a,b,c=ri(3,9),ri(3,9),ri(2,9)
        add('混合','一支笔%d元，一块橡皮%d元，各买%d件，一共多少元？'%(a,b,c),s((a+b)*c),'元')
    for _ in range(10):
        a,b,c=ri(20,80),ri(2,8),ri(2,8)
        add('混合','果园有%d棵树，又栽了%d行，每行%d棵，现在有多少棵？'%(a,b,c),s(a+b*c),'棵')
    # 31–40 小数
    for _ in range(10):
        a,b=rf(1,20),rf(1,20)
        add('小数','%.1f元加%.1f元一共多少元？'%(a,b),s(F(str(a))+F(str(b))),'元')
    for _ in range(10):
        a,b=rf(5,30),rf(1,4)
        add('小数','一根绳子长%.1f米，剪去%.1f米，还剩多少米？'%(a,b),s(F(str(a))-F(str(b))),'米')
    for _ in range(10):
        a,b=rf(1,9),ri(2,9)
        add('小数','每千克苹果%.1f元，买%d千克需要多少元？'%(a,b),s(F(str(a))*b),'元')
    for _ in range(10):
        a,b=ri(2,9),rf(1,6)
        add('小数','%d个同样的杯子共%.1f元，每个多少元？'%(a,b*a),s(F(str(b))),'元')
    for _ in range(10):
        a=ri(2,9)
        add('小数','%d米合多少厘米？'%a,s(a*100),'厘米')
    for _ in range(10):
        a=ri(2,9)
        add('小数','%d元合多少角？'%a,s(a*10),'角')
    for _ in range(10):
        a=ri(2,9)
        add('小数','%d千克合多少克？'%a,s(a*1000),'克')
    for _ in range(10):
        a,b=rf(1,9),ri(2,9)
        add('小数','一辆车每小时行%.1f千米，%d小时行多少千米？'%(a,b),s(F(str(a))*b),'千米')
    for _ in range(10):
        a,b=rf(2,20),ri(2,9)
        add('小数','%.1f千克糖平均分成%d份，每份多少千克？'%(a,b),s(F(str(a))/b),'千克')
    for _ in range(10):
        a,b=ri(2,9),rf(1,9)
        add('小数','一支笔%.1f元，买%d支，付20元应找回多少元？'%(b,a),s(F(20)-F(str(b))*a),'元')
    # 41–50 分数
    for _ in range(10):
        a,b,c=ri(20,90),ri(2,4),ri(1,3)
        add('分数','%d的%d分之%d是多少？'%(a,b,c),s(F(a*c,b)),'')
    for _ in range(10):
        a,b,c=ri(20,90),ri(2,4),ri(1,3)
        add('分数','一堆煤有%d吨，用去它的%d分之%d，用去多少吨？'%(a,b,c),s(F(a*c,b)),'吨')
    for _ in range(10):
        a,b,c=ri(20,90),ri(2,4),ri(1,3)
        add('分数','一根绳子%d米，第一天用去%d分之%d，第二天用去剩下的全部，第二天用去多少米？'%(a,b,c),s(F(a*(b-c),b)),'米')
    for _ in range(10):
        a,b,c=ri(2,9),ri(2,9),ri(2,9)
        add('分数','%d分之%d 加 %d分之%d 是多少？'%(a,b,a,c),s(F(b,a)+F(c,a)),'')
    for _ in range(10):
        a,b,c=ri(2,9),ri(2,9),ri(2,9)
        add('分数','一个数的%d分之%d是%d，这个数是多少？'%(a,b,c*b),s(c*a),'')
    for _ in range(10):
        a,b,c=ri(20,80),ri(2,5),ri(1,4)
        add('分数','一本书%d页，第一天看了全书的%d分之%d，第一天看了多少页？'%(a,b,c),s(F(a*c,b)),'页')
    for _ in range(10):
        a,b,c=ri(20,80),ri(2,5),ri(1,4)
        add('分数','一本书%d页，看了全书的%d分之%d，还剩多少页？'%(a,b,c),s(F(a*(b-c),b)),'页')
    for _ in range(10):
        a,b=ri(2,9),ri(2,9)
        add('分数','%d分之%d 的倒数是多少？'%(a,b),s(F(a,b)),'')
    for _ in range(10):
        a,b,c=ri(2,8),ri(2,8),ri(2,8)
        add('分数','甲数是%d，乙数是甲数的%d分之%d，乙数是多少？'%(a,b,c),s(F(a*c,b)),'')
    for _ in range(10):
        a,b,c=ri(2,8),ri(2,8),ri(2,8)
        add('分数','%d千克的%d分之%d是多少千克？'%(a,b,c),s(F(a*c,b)),'千克')
    # 51–60 百分数
    for _ in range(10):
        a,b=ri(20,200),ri(5,50)
        add('百分数','%d的%d%%是多少？'%(a,b),s(F(a*b,100)),'')
    for _ in range(10):
        a,b=ri(20,100),ri(20,80)
        add('百分数','%d是%d的百分之几？'%(a,b),s(F(a*100,b)),'')
    for _ in range(10):
        a,b=ri(20,200),ri(5,40)
        add('百分数','原价%d元，降价%d%%，现价多少元？'%(a,b),s(F(a*(100-b),100)),'元')
    for _ in range(10):
        a,b=ri(20,200),ri(5,40)
        add('百分数','原价%d元，涨价%d%%，现价多少元？'%(a,b),s(F(a*(100+b),100)),'元')
    for _ in range(10):
        a,b=ri(20,200),ri(5,9)
        add('百分数','原价%d元，打%d折后多少元？'%(a,b),s(F(a*b,10)),'元')
    for _ in range(10):
        a,b=ri(20,300),ri(5,40)
        add('百分数','%d元按%d%%缴税，应缴多少元？'%(a,b),s(F(a*b,100)),'元')
    for _ in range(10):
        a,b,c=ri(1000,9000,),ri(2,5),ri(1,4)
        add('百分数','%d元存%d年，年利率%d%%，到期利息多少元？'%(a,c,b),s(F(a*b*c,100)),'元')
    for _ in range(10):
        a,b=ri(40,50),ri(1,10)
        add('百分数','全班%d人，缺席%d人，出勤率是多少？'%(a,b),s(F((a-b)*100,a)),'')
    for _ in range(10):
        a=ri(50,200); b=ri(1,a)
        add('百分数','%d粒种子发芽%d粒，发芽率是多少？'%(a,b),s(F(b*100,a)),'')
    # 61–70 比和比例
    for _ in range(10):
        a,b=ri(2,9),ri(2,9)
        add('比例','%d∶%d 化成最简整数比是多少？'%(a,b),'%d∶%d'%(a//__import__('math').gcd(a,b),b//__import__('math').gcd(a,b)),'')
    for _ in range(10):
        a,b,t=ri(2,6),ri(2,6),ri(20,80)
        add('比例','把%d按%d∶%d分配，较大部分是多少？'%(t,max(a,b),min(a,b)),s(F(t*max(a,b),a+b)),'')
    for _ in range(10):
        a,b,t=ri(2,6),ri(2,6),ri(20,80)
        add('比例','把%d按%d∶%d分配，较小部分是多少？'%(t,max(a,b),min(a,b)),s(F(t*min(a,b),a+b)),'')
    for _ in range(10):
        a,b,c=ri(2,9),ri(2,9),ri(2,9)
        add('比例','解比例：%d∶%d = x∶%d，x是多少？'%(a,b,c),s(F(a*c,b)),'')
    for _ in range(10):
        a,b=ri(2,9),ri(2,20)
        add('比例','%d支钢笔%d元，照这样计算，8支钢笔多少元？'%(b,a*b),s(8*a),'元')
    for _ in range(10):
        a,b=ri(2,9),ri(2,9)
        add('比例','一个长方形长%d厘米、宽%d厘米，长与宽的比是多少？'%(a,b),'%d∶%d'%(a//__import__('math').gcd(a,b),b//__import__('math').gcd(a,b)),'')
    for _ in range(10):
        a,b,c=ri(2,9),ri(2,9),ri(2,9)
        add('比例','%d∶%d = %d∶x，x是多少？'%(a,b,c),s(F(b*c,a)),'')
    for _ in range(10):
        a,b,k=ri(2,9),ri(2,9),ri(2,9)
        add('比例','甲乙两数比是%d∶%d，甲数是%d，乙数是多少？'%(a,b,a*k),s(b*k),'')
    for _ in range(10):
        a,b,c=ri(2,9),ri(2,9),ri(2,9)
        add('比例','图上%d厘米表示实际%d千米，图上%d厘米表示实际多少千米？'%(a,b,c),s(F(b*c,a)),'千米')
    # 71–80 几何（默认保留 π）
    for _ in range(10):
        a,b=ri(2,12),ri(2,12)
        add('几何','一个长方形长%d厘米、宽%d厘米，它的面积是多少平方厘米？'%(a,b),s(a*b),'平方厘米')
    for _ in range(10):
        a,b=ri(2,12),ri(2,12)
        add('几何','一个长方形长%d厘米、宽%d厘米，它的周长是多少厘米？'%(a,b),s(2*(a+b)),'厘米')
    for _ in range(10):
        a=ri(2,12)
        add('几何','一个正方形边长%d厘米，它的面积是多少平方厘米？'%a,s(a*a),'平方厘米')
    for _ in range(10):
        a=ri(2,12)
        add('几何','一个正方形边长%d厘米，它的周长是多少厘米？'%a,s(4*a),'厘米')
    for _ in range(10):
        a,h=ri(2,12),ri(2,12)
        add('几何','一个三角形底%d厘米、高%d厘米，面积是多少平方厘米？'%(a,h),s(F(a*h,2)),'平方厘米')
    for _ in range(10):
        a,h=ri(2,12),ri(2,12)
        add('几何','一个平行四边形底%d厘米、高%d厘米，面积是多少平方厘米？'%(a,h),s(a*h),'平方厘米')
    for _ in range(10):
        r=ri(1,10)
        add('几何','一个圆的半径是%d厘米，它的周长是多少厘米？'%r,pi(2*r),'厘米')
    for _ in range(10):
        r=ri(1,10)
        add('几何','一个圆的半径是%d厘米，它的面积是多少平方厘米？'%r,pi(r*r),'平方厘米')
    for _ in range(10):
        d=ri(2,20)
        add('几何','一个圆的直径是%d厘米，它的面积是多少平方厘米？'%d,pi(F(d*d,4)),'平方厘米')
    for _ in range(10):
        a=ri(2,9)
        add('几何','一个正方体棱长%d厘米，它的体积是多少立方厘米？'%a,s(a**3),'立方厘米')
    # 81–90 行程工程鸡兔
    for _ in range(10):
        v,t=ri(20,80),ri(2,8)
        add('行程','一辆车每小时行%d千米，%d小时行多少千米？'%(v,t),s(v*t),'千米')
    for _ in range(10):
        s0,v=ri(40,200),ri(20,80)
        add('行程','两地相距%d千米，每小时行%d千米，需要几小时？'%(s0,v),s(F(s0,v)),'小时')
    for _ in range(10):
        a,b,t=ri(20,60),ri(20,60),ri(2,6)
        add('行程','甲乙两地相距多少千米？两人同时从两地相向而行，甲每小时%d千米，乙每小时%d千米，%d小时相遇。'%(a,b,t),s((a+b)*t),'千米')
    for _ in range(10):
        a,b,t=ri(30,80),ri(5,25),ri(2,6)
        add('行程','甲每小时%d千米，乙每小时%d千米，乙在甲前面，甲追乙%d小时追上，开始时相距多少千米？'%(a,b,t),s((a-b)*t),'千米')
    for _ in range(10):
        a,b=ri(2,9),ri(2,9)
        add('行程','一项工程甲单独做%d天完成，乙单独做%d天完成，两人合作每天完成几分之几？'%(a,b),s(F(1,a)+F(1,b)),'')
    for _ in range(10):
        a,b=ri(2,9),ri(2,9)
        add('行程','一项工程甲单独做%d天完成，乙单独做%d天完成，两人合作需要多少天？'%(a,b),s(F(1,F(1,a)+F(1,b))),'天')
    for _ in range(10):
        h,n=ri(10,40),ri(2,8)
        add('行程','鸡兔同笼，共有头%d个，腿%d条，兔有多少只？'%(h,2*h+2*n),s(n),'只')
    for _ in range(10):
        h,n=ri(10,40),ri(2,8)
        add('行程','鸡兔同笼，共有头%d个，腿%d条，鸡有多少只？'%(h,2*h+2*n),s(h-n),'只')
    for _ in range(10):
        a,b=ri(3,9),ri(2,9)
        add('行程','%d个工人%d天完成一项任务，照这样计算，1个工人1天完成几分之几？'%(a,b),s(F(1,a*b)),'')
    for _ in range(10):
        a,b,c=ri(2,9),ri(2,9),ri(2,9)
        add('行程','一辆车%d小时行%d千米，照这样计算，%d小时行多少千米？'%(a,b*a,c),s(b*c),'千米')
    # 91–100 典型
    for _ in range(10):
        a,b=ri(10,60),ri(2,9)
        add('典型','一条路长%d米，每隔%d米栽一棵树（两端都栽），一共栽多少棵？'%(a*b,b),s(a+1),'棵')
    for _ in range(10):
        a,b=ri(10,80),ri(2,20)
        add('典型','两数和是%d，差是%d，较大数是多少？'%(a,b),s(F(a+b,2)),'')
    for _ in range(10):
        a,b=ri(10,80),ri(2,20)
        add('典型','两数和是%d，差是%d，较小数是多少？'%(a,b),s(F(a-b,2)),'')
    for _ in range(10):
        a,b=ri(2,9),ri(2,9)
        add('典型','甲数是乙数的%d倍，两数和是%d，乙数是多少？'%(a,(a+1)*b),s(b),'')
    for _ in range(10):
        a,b,c=ri(2,9),ri(2,9),ri(2,9)
        add('典型','%d、%d、%d三个数的平均数是多少？'%(a,b,c),s(F(a+b+c,3)),'')
    for _ in range(10):
        a,b=ri(2,9),ri(2,9)
        add('典型','每箱装%d瓶，有%d瓶，至少需要几个箱子？'%(a,b),s(-(-b//a)),'个')
    for _ in range(10):
        a,b=ri(20,90),ri(2,9)
        add('典型','%d名同学，每%d人一组，可以分几组？'%(a*b,b),s(a),'组')
    for _ in range(10):
        a,b,c=ri(2,9),ri(2,9),ri(2,9)
        add('典型','%d元买%d千克，%d元可以买多少千克？'%(a*b,b,c*a),s(c),'千克')
    for _ in range(10):
        a,b,c=ri(2,9),ri(2,9),ri(2,9)
        add('典型','一个数的%d倍是%d，这个数的%d倍是多少？'%(a,a*b,c),s(b*c),'')
    for _ in range(10):
        a,b=ri(2,9),ri(2,9)
        add('典型','小明今年%d岁，爸爸比他大%d岁，爸爸今年多少岁？'%(a,b*2),s(a+2*b),'岁')

    # 101–108 补充立体几何、圆环、比例尺、三部分分配
    for _ in range(10):
        r,h=ri(1,8),ri(2,10)
        add('几何','一个圆柱底面半径%d厘米、高%d厘米，它的体积是多少立方厘米？'%(r,h),pi(r*r*h),'立方厘米')
    for _ in range(10):
        r,h=ri(1,8),ri(2,10)
        add('几何','一个圆锥底面半径%d厘米、高%d厘米，它的体积是多少立方厘米？'%(r,h),pi(F(r*r*h,3)),'立方厘米')
    for _ in range(10):
        R,r=ri(4,10),ri(1,3)
        add('几何','一个圆环外圆半径%d厘米、内圆半径%d厘米，圆环的面积是多少平方厘米？'%(R,r),pi(R*R-r*r),'平方厘米')
    for _ in range(10):
        r=ri(1,10)
        add('几何','一个半圆半径%d厘米，它的面积是多少平方厘米？'%r,pi(F(r*r,2)),'平方厘米')
    for _ in range(10):
        a,b,c=ri(2,9),ri(2,9),ri(2,9)
        add('几何','一个长方体长%d厘米、宽%d厘米、高%d厘米，体积是多少立方厘米？'%(a,b,c),s(a*b*c),'立方厘米')
    for _ in range(10):
        a=ri(2,9)
        add('几何','一个正方体棱长%d厘米，表面积是多少平方厘米？'%a,s(6*a*a),'平方厘米')
    for _ in range(10):
        r,h=ri(1,8),ri(2,10)
        add('几何','一个圆柱底面半径%d厘米、高%d厘米，侧面积是多少平方厘米？'%(r,h),pi(2*r*h),'平方厘米')
    for _ in range(10):
        k,d=ri(2,9),ri(2,20)
        add('比例','比例尺 1∶%d，图上%d厘米，实际距离是多少厘米？'%(k*1000,d),s(d*k*1000),'厘米')

build()
# 去重（同题干不同参数仍算不同题，只去完全重复）
seen=set(); out=[]
for c in CASES:
    if c['q'] in seen: continue
    seen.add(c['q']); out.append(c)
CASES=out[:1000]
assert len(CASES)>=1000, '实际生成 %d'%len(CASES)
json.dump({'schema':'mathematician.independent_1000/1.0','seed':20261227,
           'note':'题干按教材数量关系人工编制句式、参数固定种子、答案 fractions.Fraction 独立精确核算；出题过程未读取规则库',
           'total':len(CASES),'cases':CASES},
          open('/data/workspace/web_build_pro/_1000_cases.json','w',encoding='utf-8'),
          ensure_ascii=False,indent=1)
from collections import Counter
print('生成',len(CASES),'道 | 分类',dict(Counter(c['cat'] for c in CASES)))
print('样例',json.dumps(CASES[:3],ensure_ascii=False))
