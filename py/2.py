# ============================================================
# 函数参数 —— 四类形参 + 两条硬性顺序规则
# ============================================================
# 【术语】def 里写的是"形参"(parameter)；调用时传的是"实参"(argument)
#
# 【四类形参】
#   1. 位置参数（必填）        par1, par2, par3
#      - 可按位置传，也可按名字传
#      - 没有默认值，不传就报 missing required argument
#   2. 默认参数                par4='默认值参数'
#      - 本质仍是"位置或关键字参数"，但带默认值
#      - 定义时，同组内非默认参数必须排在默认参数之前
#   3. 动态位置参数 *param1
#      - 收集所有多余的位置实参 → 元组 tuple
#      - 分界线作用：它之后的参数自动变成"仅关键字参数"
#   4. 动态关键字参数 **param
#      - 收集所有多余的关键字实参 → 字典 dict
#      - 必须写在参数列表最后
#
# 【定义顺序 · 硬性】
#   par1, par2, par3 > *param1 > par4 > **param
#   （无默认值的位置参数 → *收集器 → 仅关键字参数 → **收集器）
#   写成其他顺序会直接 SyntaxError
#
# 【调用顺序 · 硬性】
#   ① 位置实参必须写在关键字实参前面
#        ✗ fun1(par1='A', 'B')   → SyntaxError: positional argument follows keyword argument
#   ② 同一个参数只能被赋值一次
#        ✗ fun1('A', 'B', 'C', par3='X') → TypeError: got multiple values for argument 'par3'
#   ③ 无默认值的位置参数必须全部填满
#        ✗ fun1('A', 'B')        → TypeError: missing 1 required positional argument: 'par3'
#   ④ *param1 之后的 par4 只能按关键字传，位置实参会被 param1 吃掉
#        ✗ fun1('A', 'B', 'C', 'P') → par4 仍是默认值，'P' 进了 param1
#
# 【注意】形参名和调用时的关键字名必须逐字符一致。
#   因为有 **param 兜底，拼错的名字不会报错，只会悄悄进字典 —— 这类 bug 最难查。
# *在实参位置 *list 把数组打散，作为参数， **把对象打散作为关键字参数
# ============================================================

def fun1(par1, par2, par3, *param1, par4='默认值参数', **param):
    # 用 f-string 自描述打印，方便一眼看出哪个值落到了哪个参数
    print(f"par1={par1!r}, par2={par2!r}, par3={par3!r}, "
          f"param1={param1}, par4={par4!r}, param={param}")


print("=== 正确调用 ===")

# ① 最少必要：只填三个必填位置参数
fun1('A', 'B', 'C')
# par1='A', par2='B', par3='C', param1=(), par4='默认值参数', param={}

# ② 多余的实参自动进 param1（元组）
fun1('A', 'B', 'C', 'D', 'E')
# par1='A', par2='B', par3='C', param1=('D', 'E'), par4='默认值参数', param={}

# ③ par3 改用关键字传：合法，因为没用位置传它
fun1('A', 'B', par3='C')
# par1='A', par2='B', par3='C', param1=(), par4='默认值参数', param={}

# ④ 全部用关键字传：合法（只要不违反"只赋一次"）
fun1(par1='A', par2='B', par3='C')
# par1='A', par2='B', par3='C', param1=(), par4='默认值参数', param={}

# ⑤ par4 是"仅关键字参数"，必须写名字
fun1('A', 'B', 'C', par4='自定义')
# par1='A', par2='B', par3='C', param1=(), par4='自定义', param={}

# ⑥ 多余关键字自动进 param（字典）
fun1('A', 'B', 'C', k1=1, k2=2)
# par1='A', par2='B', par3='C', param1=(), par4='默认值参数', param={'k1': 1, 'k2': 2}

# ⑦ 四类形参全部命中
fun1('A', 'B', 'C', 'D', 'E', par4='P', k1=1)
# par1='A', par2='B', par3='C', param1=('D', 'E'), par4='P', param={'k1': 1}

# ⑧ 解包传参：* 解位置，** 解关键字
args = ('A', 'B', 'C', 'D')
kwargs = {'par4': 'P', 'k1': 1}
fun1(*args, **kwargs)
# par1='A', par2='B', par3='C', param1=('D',), par4='P', param={'k1': 1}


print("\n=== 错误调用（对照报错信息）===")

# ⑨ 同一个参数赋两次 → 你这次遇到的错误
try:
    fun1('A', 'B', 'C', 'D', par3='E')
except TypeError as e:
    print("多次赋值:", e)
# 多次赋值: fun1() got multiple values for argument 'par3'

# ⑩ 必填参数没填满
try:
    fun1('A', 'B')
except TypeError as e:
    print("缺少参数:", e)
# 缺少参数: fun1() missing 1 required positional argument: 'par3'

# ⑪ 位置实参写在关键字实参后面（语法错误，必须用 eval 才能捕获）
try:
    eval("fun1(par1='A', 'B', 'C')")
except SyntaxError as e:
    print("语法错误:", e)
# 语法错误: positional argument follows keyword argument

# ⑫ 把"仅关键字参数"按位置传 → 不报错，但值跑进了 param1（最隐蔽）
fun1('A', 'B', 'C', 'P')
# par1='A', par2='B', par3='C', param1=('P',), par4='默认值参数', param={}
#                            ↑ 'P' 没进 par4，而是被 param1 吃掉了

# ⑬ 关键字名拼错 → 被 **param 静默吞掉，不报错
fun1('A', 'B', 'C', par5=1)
# par1='A', par2='B', par3='C', param1=(), par4='默认值参数', param={'par5': 1}
#                                                            ↑ 拼错的名字躲在这里

# 把数组中每一项作为参数
list = [1, 2, 3, 4, 5, 6, 6,7]
fun1(*list)

# **把对象打散作为关键字参数
obj = {'par1': 'a', 'par2': 'b', 'par3': 'c'}
def fun2 (**par):
    print(par)
fun1(**obj)
fun2(**obj)