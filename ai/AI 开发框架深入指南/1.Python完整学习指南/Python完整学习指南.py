
"""
Python 完整学习指南
从基础语法到进阶内容的系统性示例和详细说明

目录:
一、Python 基础语法
二、流程控制
三、数据结构
四、函数
五、文件操作
六、面向对象编程
七、异常处理
八、模块与包
九、进阶内容
"""

# ============================================================
# 一、Python 基础语法
# ============================================================

# --- 1.1 变量与赋值 ---
# Python 是动态类型语言，变量无需声明类型
name = "张三" # 字符串
age = 25 # 整数
height = 1.75 # 浮点数
is_student = True # 布尔值

# 多重赋值
a, b, c = 1, 2, 3
# 交换变量值
a, b = b, a

print(f"name={name}, age={age}, height={height}, is_student={is_student}")
print(f"a={a}, b={b}, c={c}")

# --- 1.2 数据类型 ---
# Python 内置数据类型: int, float, str, bool, NoneType, complex
int_val = 42
float_val = 3.14159
str_val = "Hello Python"
bool_val = True
none_val = None
complex_val = 3 + 4j

# 类型查看
print(type(int_val)) # <class 'int'>
print(type(float_val)) # <class 'float'>
print(type(str_val)) # <class 'str'>
print(type(bool_val)) # <class 'bool'>
print(type(none_val)) # <class 'NoneType'>
print(type(complex_val)) # <class 'complex'>

# 类型转换
num_str = "123"
num_int = int(num_str) # 字符串 -> 整数
num_float = float(num_str) # 字符串 -> 浮点数
str_from_int = str(456) # 整数 -> 字符串

print(f"转换结果: int={num_int}, float={num_float}, str={str_from_int}")

# --- 1.3 字符串操作 ---
s = "Hello, World!"

# 字符串切片
print(s[0]) # 'H' - 第一个字符
print(s[-1]) # '!' - 最后一个字符
print(s[0:5]) # 'Hello' - 切片
print(s[7:]) # 'World!'
print(s[::-1]) # '!dlroW ,olleH' - 反转字符串

# 字符串方法
print(s.upper()) # 大写
print(s.lower()) # 小写
print(s.strip()) # 去除首尾空白
print(s.replace("World", "Python")) # 替换
print(s.split(",")) # 分割 -> ['Hello', ' World!']
print(",".join(["a", "b", "c"])) # 拼接 -> 'a,b,c'
print(s.find("World")) # 查找位置 -> 7
print(len(s)) # 长度 -> 13

# f-string 格式化（推荐） {score:.1f}（四舍五入保留1位小数）
name = "李四"
score = 95.5
print(f"学生{name}的成绩是{score}分")

name = "张三"
score = 89.567
# format 方法 {:.1f} 格式化后 → 89.6（四舍五入保留1位小数）
print("学生{}的成绩是{:.1f}分".format(name, score))

# --- 1.4 运算符 ---
# 算术运算符
print(7 + 3) # 10 加
print(7 - 3) # 4 减
print(7 * 3) # 21 乘
print(7 / 3) # 2.333... 除
print(7 // 3) # 2 整除
print(7 % 3) # 1 取余
print(2 ** 3) # 8 幂运算

# 比较运算符
print(5 > 3) # True
print(5 == 5) # True
print(5 != 3) # True
print(3 <= 3) # True

# 逻辑运算符
print(True and False) # False
print(True or False) # True
print(not True) # False

# 成员运算符
print(3 in [1, 2, 3]) # True
print("a" in "apple") # True
print("x" not in "apple") # True

# 身份运算符
x = [1, 2]
y = [1, 2]
z = x
print(x is z) # True - 同一对象
print(x is y) # False - 不同对象（值相同但引用不同）
print(x == y) # True - 值相等

# --- 1.5 输入与输出 ---
# input() 获取用户输入（返回字符串）
# user_input = input("请输入内容: ")
# print("你输入了:", user_input)

# print 函数详解
print("a", "b", "c", sep="-") # a-b-c 指定分隔符
print("Hello", end="") # 不换行
print("World") # 紧接上一行
print("行1\n行2") # \n 换行
print("Tab\t分隔") # \t 制表符

# --- 1.6 注释 ---
# 单行注释用 #

"""
多行注释/文档字符串
通常用于函数、类、模块的说明文档
"""

# --- 1.7 变量作用域 ---
global_var = "全局变量"

def scope_demo():
    local_var = "局部变量" # 函数内定义，仅函数内可见
    print(global_var) # 可访问全局变量
    print(local_var)

scope_demo()
# print(local_var) # NameError: 局部变量在外部不可访问

# global 关键字
counter = 0

def increment():
    global counter # 声明使用全局变量
    counter += 1

increment()
print(f"counter = {counter}") # counter = 1


# ============================================================
# 二、流程控制
# ============================================================

# --- 2.1 条件语句 ---
score = 85

if score >= 90:
    print("优秀")
elif score >= 80:
    print("良好")
elif score >= 60:
    print("及格")
else:
    print("不及格")

# 三元表达式
result = "及格" if score >= 60 else "不及格"
print(f"结果: {result}")

# 嵌套条件
age = 20
has_ticket = True

if age >= 18:
    if has_ticket:
        print("可以入场")
    else:
        print("需要购票")
else:
    print("未成年人不可入场")

# --- 2.2 for 循环 ---
# 遍历列表
fruits = ["苹果", "香蕉", "橙子"]
for fruit in fruits:
    print(fruit)

# 遍历字符串
for char in "ABC":
    print(char)

# range() 函数
for i in range(5): # 0, 1, 2, 3, 4
    print(i, end=" ")
print()

for i in range(2, 8): # 2, 3, 4, 5, 6, 7
    print(i, end=" ")
print()

for i in range(0, 10, 2): # 0, 2, 4, 6, 8
    print(i, end=" ")
print()

# enumerate 同时获取索引和值
for index, fruit in enumerate(fruits):
    print(f"{index}: {fruit}")

# zip 同时遍历多个序列
names = ["Alice", "Bob", "Charlie"]
ages = [25, 30, 35]
for name, age in zip(names, ages):
    print(f"{name} - {age}岁")

# 嵌套循环（九九乘法表）
for i in range(1, 10):
    for j in range(1, i + 1):
        print(f"{j}x{i}={i*j}", end="\t")
    print()

# --- 2.3 while 循环 ---
count = 0
while count < 5:
    print(f"count = {count}")
    count += 1

# while + else（循环正常结束后执行）
n = 3
while n > 0:
    print(f"n = {n}")
    n -= 1
print("循环结束")

# --- 2.4 break, continue, pass ---
# break: 跳出整个循环
for i in range(10):
    if i == 5:
        break
    print(i, end=" ") # 0 1 2 3 4
print()

# continue: 跳过本次循环
for i in range(10):
    if i % 2 == 0:
        continue
    print(i, end=" ") # 1 3 5 7 9
print()

# pass: 空操作占位符
for i in range(5):
    pass # 什么都不做，常用于占位

# --- 2.5 match-case 语句（Python 3.10+） ---
# 注意: match-case 语法需要 Python 3.10+
# 在 Python 3.6-3.9 中使用 if-elif 替代:
#
# Python 3.10+ 语法（仅供参考）:
# match code:
# case 200: return "OK"
# case 404: return "Not Found"
# case 500: return "Internal Server Error"
# case _: return "Unknown"

def http_status(code):
    """根据状态码返回描述（if-elif 实现）"""
    if code == 200:
        return "OK"
    elif code == 404:
        return "Not Found"
    elif code == 500:
        return "Internal Server Error"
    else:
        return "Unknown"

print(http_status(200)) # OK
print(http_status(404)) # Not Found


# ============================================================
# 三、数据结构
# ============================================================

# --- 3.1 列表 (list) ---
# 列表是有序、可变的序列

# 创建列表
lst = [1, 2, 3, 4, 5]
mixed_list = [1, "hello", 3.14, True, [1, 2]]
empty_list = []

# 访问元素
print(lst[0]) # 1
print(lst[-1]) # 5
print(lst[1:4]) # [2, 3, 4]

# 修改元素
lst[0] = 100
print(lst) # [100, 2, 3, 4, 5]

# 列表方法
lst.append(6) # 末尾添加
print(lst) # [100, 2, 3, 4, 5, 6]

lst.insert(0, 0) # 指定位置插入
print(lst) # [0, 100, 2, 3, 4, 5, 6]

lst.extend([7, 8]) # 扩展列表
print(lst) # [0, 100, 2, 3, 4, 5, 6, 7, 8]

lst.remove(100) # 删除指定值
print(lst)

popped = lst.pop() # 弹出末尾元素
print(f"popped={popped}, list={lst}")

lst.sort() # 排序（原地）
print(lst)

lst.reverse() # 反转
print(lst)

print(len(lst)) # 长度
print(lst.count(3)) # 计数
print(lst.index(3)) # 查找索引

# 列表推导式（List Comprehension）
squares = [x ** 2 for x in range(1, 6)]
print(squares) # [1, 4, 9, 16, 25]

# 带条件的列表推导式
evens = [x for x in range(1, 11) if x % 2 == 0]
print(evens) # [2, 4, 6, 8, 10]

# 嵌套列表推导式
matrix = [[j for j in range(3)] for i in range(3)]
print(matrix) # [[0, 1, 2], [0, 1, 2], [0, 1, 2]]

# 列表切片
nums = [0, 1, 2, 3, 4, 5, 6, 7, 8, 9]
print(nums[2:5]) # [2, 3, 4]
print(nums[:3]) # [0, 1, 2]
print(nums[7:]) # [7, 8, 9]
print(nums[::2]) # [0, 2, 4, 6, 8] 步长为2
print(nums[::-1]) # 反转

# --- 3.2 元组 (tuple) ---
# 元组是有序、不可变的序列

# 创建元组
t = (1, 2, 3)
single_tuple = (42,) # 单元素元组必须加逗号
no_paren = 1, 2, 3 # 括号可省略

# 访问
print(t[0]) # 1
print(t[-1]) # 3

# 元组不可变
# t[0] = 100 # TypeError: 'tuple' object does not support item assignment

# 元组解包
x, y, z = (10, 20, 30)
print(f"x={x}, y={y}, z={z}")

# 扩展解包
first, *rest = [1, 2, 3, 4, 5]
print(f"first={first}, rest={rest}") # first=1, rest=[2, 3, 4, 5]

# 元组方法
print(t.count(2)) # 计数
print(t.index(3)) # 索引

# --- 3.3 字典 (dict) ---
# 字典是键值对的无序集合（Python 3.7+ 保持插入顺序）

# 创建字典
person = {
    "name": "王五",
    "age": 30,
    "city": "北京"
}

# 访问
print(person["name"]) # 王五
print(person.get("age")) # 30
print(person.get("phone", "未设置")) # 未设置（键不存在时返回默认值）

# 修改/添加
person["age"] = 31
person["email"] = "wangwu@example.com"
print(person)

# 删除
del person["email"]
# person.pop("email") # 也可以

# 遍历字典
for key in person:
    print(f"{key}: {person[key]}")

for key, value in person.items():
    print(f"{key} => {value}")

for key in person.keys():
    print(key)

for value in person.values():
    print(value)

# 字典推导式
squares_dict = {x: x**2 for x in range(1, 6)}
print(squares_dict) # {1: 1, 2: 4, 3: 9, 4: 16, 5: 25}

# 合并字典（Python 3.9+ 可用 d1 | d2）
d1 = {"a": 1, "b": 2}
d2 = {"b": 3, "c": 4}
# Python 3.9+: merged = d1 | d2
# Python 3.6+: 使用 ** 解包
merged = {**d1, **d2}
print(merged) # {'a': 1, 'b': 3, 'c': 4}

# --- 3.4 集合 (set) ---
# 集合是无序、不重复元素的集合

# 创建集合
s1 = {1, 2, 3, 4, 5}
s2 = set([3, 4, 5, 6, 7])

# 去重
nums_with_dup = [1, 2, 2, 3, 3, 3, 4]
unique_nums = list(set(nums_with_dup))
print(unique_nums) # [1, 2, 3, 4]

# 集合运算
print(s1 & s2) # 交集 {3, 4, 5}
print(s1 | s2) # 并集 {1, 2, 3, 4, 5, 6, 7}
print(s1 - s2) # 差集 {1, 2}
print(s1 ^ s2) # 对称差集 {1, 2, 6, 7}

# 集合方法
s1.add(6)
s1.discard(1) # 不存在不报错
print(s1)

# 集合推导式
even_set = {x for x in range(10) if x % 2 == 0}
print(even_set) # {0, 2, 4, 6, 8}

# --- 3.5 字符串作为序列 ---
# 字符串也是序列类型，支持序列操作
text = "Python"

print(text[0]) # P
print(text[1:4]) # yth
print(len(text)) # 6
print("th" in text) # True

# --- 3.6 collections 模块 ---
from collections import OrderedDict, defaultdict, Counter, namedtuple

# OrderedDict（Python 3.7+ dict 已有序，但仍有其他功能）
od = OrderedDict()
od["a"] = 1
od["b"] = 2
print(list(od.items()))

# defaultdict - 带默认值的字典
word_count = defaultdict(int)
for word in ["apple", "banana", "apple", "cherry", "apple"]:
    word_count[word] += 1
print(dict(word_count)) # {'apple': 3, 'banana': 1, 'cherry': 1}

# Counter - 计数器
text_count = Counter("abracadabra")
print(text_count) # Counter({'a': 5, 'b': 2, 'r': 2, 'c': 1, 'd': 1})
print(text_count.most_common(2)) # [('a', 5), ('b', 2)]

# namedtuple - 命名元组
Point = namedtuple("Point", ["x", "y"])
p = Point(3, 4)
print(p.x, p.y) # 3 4
print(p[0], p[1]) # 3 4


# ============================================================
# 四、函数
# ============================================================

# --- 4.1 函数定义与调用 ---
def greet(name):
    """向指定的人打招呼"""
    return f"你好，{name}！"

print(greet("赵六")) # 你好，赵六！

# --- 4.2 参数类型 ---

# 位置参数
def add(a, b):
    return a + b
print(add(3, 5)) # 8

# 默认参数
def power(base, exp=2):
    return base ** exp
print(power(3)) # 9 使用默认值
print(power(3, 3)) # 27 传入参数

# 关键字参数（指定参数名调用）
def info(name, age, city):
    return f"{name}, {age}岁, 来自{city}"
print(info(name="钱七", city="上海", age=28)) # 顺序可变

# 可变位置参数 (*args)
def sum_all(*args):
    total = 0
    for num in args:
        total += num
    return total
print(sum_all(1, 2, 3, 4, 5)) # 15

# 可变关键字参数 (**kwargs)
def show_info(**kwargs):
    for key, value in kwargs.items():
        print(f"{key} = {value}")
show_info(name="孙八", age=35, city="广州")

# 混合参数
def func(a, b, *args, **kwargs):
    print(f"a={a}, b={b}")
    print(f"args={args}")
    print(f"kwargs={kwargs}")
func(1, 2, 3, 4, 5, name="test", value=100)
# a=1, b=2, args=(3, 4, 5), kwargs={'name': 'test', 'value': 100}

# 仅限关键字参数（*后面的参数必须用关键字）
def kw_only(a, b, *, key, value):
    print(f"a={a}, b={b}, key={key}, value={value}")
kw_only(1, 2, key="k", value="v")
# kw_only(1, 2, "k", "v") # TypeError: 必须用关键字

# --- 4.3 返回值 ---

# 单个返回值
def square(x):
    return x * x

# 多返回值（返回元组）
def divide_and_remainder(a, b):
    quotient = a // b
    remainder = a % b
    return quotient, remainder

q, r = divide_and_remainder(17, 5)
print(f"17 / 5 = {q} 余 {r}") # 17 / 5 = 3 余 2

# 无返回值（隐式返回 None）
def say_hello(name):
    print(f"Hello, {name}!")
result = say_hello("World")
print(result) # None

# --- 4.4 Lambda 表达式（匿名函数） ---
# 语法: lambda 参数: 表达式
square_lambda = lambda x: x ** 2
print(square_lambda(5)) # 25

# 常与高阶函数配合使用
nums = [1, 2, 3, 4, 5]

# map - 对每个元素应用函数
squared = list(map(lambda x: x ** 2, nums))
print(squared) # [1, 4, 9, 16, 25]

# filter - 过滤
evens = list(filter(lambda x: x % 2 == 0, nums))
print(evens) # [2, 4]

# sorted - 排序
students = [
    {"name": "Alice", "score": 85},
    {"name": "Bob", "score": 92},
    {"name": "Charlie", "score": 78}
]
sorted_students = sorted(students, key=lambda s: s["score"], reverse=True)
print(sorted_students)

# --- 4.5 高阶函数 ---
# 接收函数作为参数或返回函数的函数

def apply_func(func, value):
    """将函数 func 应用于 value"""
    return func(value)

print(apply_func(lambda x: x * 2, 10)) # 20
print(apply_func(str.upper, "hello")) # HELLO

# 函数作为返回值（闭包）
def make_multiplier(factor):
    """返回一个乘法器函数"""
    def multiply(x):
        return x * factor
    return multiply

double = make_multiplier(2)
triple = make_multiplier(3)
print(double(5)) # 10
print(triple(5)) # 15

# --- 4.6 装饰器 ---
# 装饰器是在不修改原函数的前提下，增强函数功能的工具

import time

def timer(func):
    """计时装饰器：测量函数执行时间"""
    def wrapper(*args, **kwargs):
        start = time.time()
        result = func(*args, **kwargs)
        elapsed = time.time() - start
        print(f"[{func.__name__}] 执行耗时: {elapsed:.4f}秒")
        return result
    return wrapper

@timer
def slow_function():
    """模拟慢速操作"""
    time.sleep(0.1)
    return "完成"

print(slow_function())

# 带参数的装饰器
def repeat(times):
    """重复执行装饰器"""
    def decorator(func):
        def wrapper(*args, **kwargs):
            results = []
            for _ in range(times):
                results.append(func(*args, **kwargs))
            return results
        return wrapper
    return decorator

@repeat(3)
def say_hi(name):
    return f"Hi, {name}!"

print(say_hi("Python")) # ['Hi, Python!', 'Hi, Python!', 'Hi, Python!']

# --- 4.7 递归 ---
def factorial(n):
    """阶乘递归"""
    if n <= 1:
        return 1
    return n * factorial(n - 1)

print(factorial(5)) # 120

def fibonacci(n):
    """斐波那契数列递归"""
    if n <= 1:
        return n
    return fibonacci(n - 1) + fibonacci(n - 2)

print([fibonacci(i) for i in range(10)]) # [0, 1, 1, 2, 3, 5, 8, 13, 21, 34]

# 递归优化：使用缓存
from functools import lru_cache

@lru_cache(maxsize=128)
def fibonacci_cached(n):
    if n <= 1:
        return n
    return fibonacci_cached(n - 1) + fibonacci_cached(n - 2)

print(fibonacci_cached(50)) # 12586269025（快速计算）

# --- 4.8 生成器 ---
# 使用 yield 关键字，惰性生成值

def count_up_to(limit):
    """生成器：从1数到limit"""
    count = 1
    while count <= limit:
        yield count
        count += 1

for num in count_up_to(5):
    print(num, end=" ") # 1 2 3 4 5
print()

# 生成器表达式
squares_gen = (x ** 2 for x in range(1, 6))
print(list(squares_gen)) # [1, 4, 9, 16, 25]

# 无限生成器
def infinite_counter():
    count = 0
    while True:
        yield count
        count += 1

# 取前5个
counter = infinite_counter()
for _ in range(5):
    print(next(counter), end=" ") # 0 1 2 3 4
print()

# --- 4.9 变量作用域 LEGB 规则 ---
# L - Local: 函数内的局部变量
# E - Enclosing: 外层嵌套函数的变量
# G - Global: 全局变量
# B - Built-in: 内置变量/函数

x_global = "全局"

def outer():
    x_enclosing = "外层"

    def inner():
        x_local = "局部"
        print(x_local) # L - Local
        print(x_enclosing) # E - Enclosing
        print(x_global) # G - Global
        print(len) # B - Built-in

    inner()

outer()

# --- 4.10 类型提示（Python 3.5+） ---
def add_numbers(a: int, b: int) -> int:
    """带类型提示的函数"""
    return a + b

print(add_numbers(3, 5)) # 8

from typing import List, Dict, Optional, Union

def process_items(items: List[int]) -> Dict[str, int]:
    """处理列表并返回统计结果"""
    return {
        "count": len(items),
        "sum": sum(items),
        "max": max(items),
        "min": min(items)
    }

print(process_items([1, 2, 3, 4, 5]))

def find_user(user_id: int) -> Optional[str]:
    """返回用户名或None"""
    users = {1: "Alice", 2: "Bob"}
    return users.get(user_id)

print(find_user(1)) # Alice
print(find_user(3)) # None


# ============================================================
# 五、文件操作
# ============================================================

# --- 5.1 文件读写基础 ---
# 使用 open() 函数，推荐用 with 语句自动管理资源

# 写入文件
with open("example.txt", "w", encoding="utf-8") as f:
    f.write("第一行\n")
    f.write("第二行\n")
    f.write("第三行\n")

# 读取文件（全部内容）
with open("example.txt", "r", encoding="utf-8") as f:
    content = f.read()
    print(content)

# 逐行读取
with open("example.txt", "r", encoding="utf-8") as f:
    for line in f:
        print(line.strip()) # strip() 去除换行符

# 读取所有行为列表
with open("example.txt", "r", encoding="utf-8") as f:
    lines = f.readlines()
    print(lines) # ['第一行\n', '第二行\n', '第三行\n']

# 追加写入
with open("example.txt", "a", encoding="utf-8") as f:
    f.write("第四行\n")

# --- 5.2 文件模式 ---
# 'r' - 只读（默认）
# 'w' - 只写（覆盖，文件不存在则创建）
# 'a' - 追加（文件不存在则创建）
# 'r+' - 读写（不创建）
# 'w+' - 写读（覆盖）
# 'a+' - 追加读写
# 'b' - 二进制模式（如 'rb', 'wb'）
# 't' - 文本模式（默认）

# 二进制文件读写
with open("data.bin", "wb") as f:
    f.write(b"\x00\x01\x02\x03")

with open("data.bin", "rb") as f:
    data = f.read()
    print(data) # b'\x00\x01\x02\x03'

# --- 5.3 os 模块 - 文件/目录操作 ---
import os

# 获取当前工作目录
print(f"当前目录: {os.getcwd()}")

# 路径操作
print(os.path.join("folder", "subfolder", "file.txt")) # folder/subfolder/file.txt
print(os.path.exists("example.txt")) # True
print(os.path.isfile("example.txt")) # True
print(os.path.isdir("example.txt")) # False
print(os.path.basename("/path/to/file.txt")) # file.txt
print(os.path.dirname("/path/to/file.txt")) # /path/to
print(os.path.splitext("file.txt")) # ('file', '.txt')

# 创建目录
os.makedirs("test_dir/sub_dir", exist_ok=True)

# 列出目录内容
# print(os.listdir("."))

# 删除文件
if os.path.exists("data.bin"):
    os.remove("data.bin")

# --- 5.4 pathlib 模块（推荐） ---
from pathlib import Path

# 创建 Path 对象
p = Path(".")
print(p.absolute()) # 绝对路径

# 文件操作
file_path = Path("test_pathlib.txt")
file_path.write_text("Hello pathlib!", encoding="utf-8")
print(file_path.read_text(encoding="utf-8")) # Hello pathlib!

# 检查
print(file_path.exists()) # True
print(file_path.is_file()) # True

# 遍历目录
# for f in Path(".").iterdir():
# print(f)

# glob 模式匹配
# for f in Path(".").glob("*.txt"):
# print(f)

# 递归匹配
# for f in Path(".").rglob("*.py"):
# print(f)

# 删除文件
file_path.unlink()

# --- 5.5 json 文件操作 ---
import json

# Python 对象 -> JSON 字符串
data = {
    "name": "周九",
    "age": 40,
    "skills": ["Python", "Java", "SQL"],
    "active": True
}
json_str = json.dumps(data, ensure_ascii=False, indent=2)
print(json_str)

# JSON 字符串 -> Python 对象
parsed = json.loads(json_str)
print(parsed["name"]) # 周九

# 写入 JSON 文件
with open("data.json", "w", encoding="utf-8") as f:
    json.dump(data, f, ensure_ascii=False, indent=2)

# 读取 JSON 文件
with open("data.json", "r", encoding="utf-8") as f:
    loaded = json.load(f)
    print(loaded)

# 清理
os.remove("data.json") if os.path.exists("data.json") else None
os.remove("example.txt") if os.path.exists("example.txt") else None

# --- 5.6 csv 文件操作 ---
import csv

# 写入 CSV
with open("data.csv", "w", newline="", encoding="utf-8") as f:
    writer = csv.writer(f)
    writer.writerow(["姓名", "年龄", "城市"])
    writer.writerows([
        ["张三", 25, "北京"],
        ["李四", 30, "上海"],
        ["王五", 35, "广州"]
    ])

# 读取 CSV
with open("data.csv", "r", encoding="utf-8") as f:
    reader = csv.reader(f)
    for row in reader:
        print(row)

# 用 DictReader/DictWriter
with open("data.csv", "r", encoding="utf-8") as f:
    reader = csv.DictReader(f)
    for row in reader:
        print(dict(row))

# 清理
os.remove("data.csv") if os.path.exists("data.csv") else None
os.rmdir("test_dir/sub_dir") if os.path.exists("test_dir/sub_dir") else None
os.rmdir("test_dir") if os.path.exists("test_dir") else None


# ============================================================
# 六、面向对象编程 (OOP)
# ============================================================

# --- 6.1 类与对象 ---
class Dog:
    """狗类 - 最简单的类定义"""

    # 类变量（所有实例共享）
    species = "Canis familiaris"

    # 初始化方法（构造函数）
    def __init__(self, name, age):
        # 实例变量（每个实例独有）
        self.name = name
        self.age = age

    # 实例方法
    def bark(self):
        return f"{self.name} 汪汪叫！"

    def describe(self):
        return f"{self.name} 是 {self.age} 岁的狗"

    # 类方法
    @classmethod
    def from_dict(cls, data):
        """替代构造函数：从字典创建实例"""
        return cls(data["name"], data["age"])

    # 静态方法
    @staticmethod
    def is_puppy(age):
        """判断是否幼犬"""
        return age < 2

    # 魔术方法
    def __str__(self):
        return f"Dog(name={self.name}, age={self.age})"

    def __repr__(self):
        return f"Dog('{self.name}', {self.age})"

# 创建实例
dog = Dog("旺财", 3)
print(dog.bark()) # 旺财 汪汪叫！
print(dog.describe()) # 旺财 是 3 岁的狗
print(dog) # Dog(name=旺财, age=3)
print(repr(dog)) # Dog('旺财', 3)
print(dog.species) # Canis familiaris
print(dog.is_puppy(1)) # True

# 类方法创建实例
dog2 = Dog.from_dict({"name": "小黑", "age": 5})
print(dog2) # Dog(name=小黑, age=5)

# --- 6.2 封装 ---
class BankAccount:
    """银行账户 - 演示封装"""

    def __init__(self, owner, balance=0):
        self.owner = owner
        self._balance = balance # 保护属性（约定）
        self.__id = id(self) # 私有属性（名称重整）

    # 属性装饰器 - getter
    @property
    def balance(self):
        """获取余额"""
        return self._balance

    # 属性装饰器 - setter
    @balance.setter
    def balance(self, value):
        if value < 0:
            raise ValueError("余额不能为负数")
        self._balance = value

    def deposit(self, amount):
        """存款"""
        if amount <= 0:
            raise ValueError("存款金额必须大于0")
        self._balance += amount
        return f"存款 {amount}，余额 {self._balance}"

    def withdraw(self, amount):
        """取款"""
        if amount > self._balance:
            raise ValueError("余额不足")
        self._balance -= amount
        return f"取款 {amount}，余额 {self._balance}"

account = BankAccount("张三", 1000)
print(account.balance) # 1000
account.deposit(500)
print(account.balance) # 1500
account.withdraw(200)
print(account.balance) # 1300
account.balance = 2000 # setter
print(account.balance) # 2000
# print(account.__id) # AttributeError
print(account._balance) # 2000（可以访问但不推荐）

# --- 6.3 继承 ---
class Animal:
    """动物基类"""

    def __init__(self, name):
        self.name = name

    def speak(self):
        """抽象方法（基类默认实现）"""
        raise NotImplementedError("子类必须实现 speak 方法")

    def __str__(self):
        return f"{self.__class__.__name__}({self.name})"

class Cat(Animal):
    """猫类 - 继承 Animal"""

    def __init__(self, name, color):
        super().__init__(name) # 调用父类构造函数
        self.color = color

    def speak(self):
        return f"{self.name} 喵喵叫！"

    def purr(self):
        return f"{self.name} 呼噜呼噜..."

class PersianCat(Cat):
    """波斯猫 - 多级继承"""

    def __init__(self, name, color, hair_length):
        super().__init__(name, color)
        self.hair_length = hair_length

    def speak(self):
        # 调用父类方法
        parent_speak = super().speak()
        return f"{parent_speak} (我是波斯猫)"

cat = Cat("咪咪", "白色")
print(cat.speak()) # 咪咪 喵喵叫！
print(cat.purr()) # 咪咪 呼噜呼噜...

persian = PersianCat("小雪", "白色", "长毛")
print(persian.speak()) # 咪咪 喵喵叫！ (我是波斯猫)
print(persian.color) # 白色
print(isinstance(cat, Animal)) # True
print(isinstance(persian, Cat)) # True

# --- 6.4 多重继承与 MRO ---
class Flyable:
    """可飞行的混入类"""
    def fly(self):
        return f"{self.name} 在飞行！"

class Swimmable:
    """可游泳的混入类"""
    def swim(self):
        return f"{self.name} 在游泳！"

class Duck(Animal, Flyable, Swimmable):
    """鸭子 - 多重继承"""

    def __init__(self, name):
        super().__init__(name)

    def speak(self):
        return f"{self.name} 嘎嘎叫！"

duck = Duck("唐老鸭")
print(duck.speak()) # 唐老鸭 嘎嘎叫！
print(duck.fly()) # 唐老鸭 在飞行！
print(duck.swim()) # 唐老鸭 在游泳！

# 查看方法解析顺序 (MRO)
print(Duck.__mro__)
# (<class 'Duck'>, <class 'Animal'>, <class 'Flyable'>, <class 'Swimmable'>, <class 'object'>)

# --- 6.5 多态 ---
class Shape:
    """形状基类"""
    def area(self):
        raise NotImplementedError

    def __str__(self):
        return f"{self.__class__.__name__}(面积={self.area():.2f})"

class Circle(Shape):
    def __init__(self, radius):
        self.radius = radius

    def area(self):
        import math
        return math.pi * self.radius ** 2

class Rectangle(Shape):
    def __init__(self, width, height):
        self.width = width
        self.height = height

    def area(self):
        return self.width * self.height

class Triangle(Shape):
    def __init__(self, base, height):
        self.base = base
        self.height = height

    def area(self):
        return 0.5 * self.base * self.height

# 多态：同一接口，不同行为
shapes = [Circle(5), Rectangle(4, 6), Triangle(3, 8)]
for shape in shapes:
    print(shape)
# Circle(面积=78.54)
# Rectangle(面积=24.00)
# Triangle(面积=12.00)

# --- 6.6 魔术方法 ---
class Vector:
    """二维向量 - 演示魔术方法"""

    def __init__(self, x, y):
        self.x = x
        self.y = y

    # 字符串表示
    def __str__(self):
        return f"Vector({self.x}, {self.y})"

    def __repr__(self):
        return f"Vector(x={self.x}, y={self.y})"

    # 加法运算
    def __add__(self, other):
        return Vector(self.x + other.x, self.y + other.y)

    # 减法运算
    def __sub__(self, other):
        return Vector(self.x - other.x, self.y - other.y)

    # 乘法（标量乘法）
    def __mul__(self, scalar):
        return Vector(self.x * scalar, self.y * scalar)

    # 相等比较
    def __eq__(self, other):
        return self.x == other.x and self.y == other.y

    # 小于比较
    def __lt__(self, other):
        return self.magnitude() < other.magnitude()

    # 长度
    def __len__(self):
        return 2

    # 迭代
    def __iter__(self):
        yield self.x
        yield self.y

    # 不可变集合
    def __hash__(self):
        return hash((self.x, self.y))

    def magnitude(self):
        return (self.x ** 2 + self.y ** 2) ** 0.5

v1 = Vector(3, 4)
v2 = Vector(1, 2)

print(v1) # Vector(3, 4)
print(repr(v1)) # Vector(x=3, y=4)
print(v1 + v2) # Vector(4, 6)
print(v1 - v2) # Vector(2, 2)
print(v1 * 3) # Vector(9, 12)
print(v1 == Vector(3, 4)) # True
print(v2 < v1) # True
print(len(v1)) # 2
print(list(v1)) # [3, 4]

# --- 6.7 抽象基类 (ABC) ---
from abc import ABC, abstractmethod

class PaymentProcessor(ABC):
    """支付处理器抽象基类"""

    @abstractmethod
    def process_payment(self, amount):
        """处理支付"""
        pass

    @abstractmethod
    def refund(self, amount):
        """退款"""
        pass

    def log_transaction(self, amount, type_):
        """具体方法 - 子类共享"""
        print(f"记录交易: {type_} {amount}元")

class CreditCardProcessor(PaymentProcessor):
    """信用卡支付实现"""

    def process_payment(self, amount):
        self.log_transaction(amount, "信用卡支付")
        return f"信用卡支付 {amount}元 成功"

    def refund(self, amount):
        self.log_transaction(amount, "信用卡退款")
        return f"信用卡退款 {amount}元 成功"

class AlipayProcessor(PaymentProcessor):
    """支付宝支付实现"""

    def process_payment(self, amount):
        self.log_transaction(amount, "支付宝支付")
        return f"支付宝支付 {amount}元 成功"

    def refund(self, amount):
        self.log_transaction(amount, "支付宝退款")
        return f"支付宝退款 {amount}元 成功"

# processor = PaymentProcessor() # TypeError: 无法实例化抽象类
credit = CreditCardProcessor()
print(credit.process_payment(100))
print(credit.refund(50))

alipay = AlipayProcessor()
print(alipay.process_payment(200))

# --- 6.8 dataclass（Python 3.7+） ---
# 注意: dataclasses 模块需要 Python 3.7+
try:
    from dataclasses import dataclass, field
    from typing import List as _List

    @dataclass
    class Product:
        """商品 - 自动生成 __init__, __repr__, __eq__"""
        name: str
        price: float
        quantity: int = 0
        tags: _List[str] = field(default_factory=list)

        def total_value(self):
            return self.price * self.quantity

    p1 = Product("手机", 2999.0, 10, ["电子", "通讯"])
    p2 = Product("手机", 2999.0, 10, ["电子", "通讯"])
    print(p1) # Product(name='手机', price=2999.0, quantity=10, tags=['电子', '通讯'])
    print(p1 == p2) # True
    print(p1.total_value()) # 29990.0
except ImportError:
    print("dataclasses 模块需要 Python 3.7+，当前版本不支持")

# --- 6.9 枚举 ---
from enum import Enum, IntEnum

class Color(Enum):
    RED = 1
    GREEN = 2
    BLUE = 3

class Status(IntEnum):
    PENDING = 0
    PROCESSING = 1
    COMPLETED = 2
    FAILED = 3

print(Color.RED) # Color.RED
print(Color.RED.name) # RED
print(Color.RED.value) # 1
print(Color(1)) # Color.RED
print(Status.COMPLETED > Status.PROCESSING) # True


# ============================================================
# 七、异常处理
# ============================================================

# --- 7.1 基本异常处理 ---
try:
    result = 10 / 0
except ZeroDivisionError as e:
    print(f"捕获到异常: {e}") # division by zero

# --- 7.2 完整 try-except-else-finally ---
try:
    num = int("abc")
except ValueError as e:
    print(f"值错误: {e}")
except TypeError as e:
    print(f"类型错误: {e}")
else:
    print("无异常时执行")
finally:
    print("无论如何都执行")

# --- 7.3 捕获多种异常 ---
try:
    # 可能抛出多种异常的代码
    value = int("hello")
except (ValueError, TypeError) as e:
    print(f"捕获到异常: {type(e).__name__}: {e}")

# --- 7.4 抛出异常 ---
def check_age(age):
    if age < 0:
        raise ValueError("年龄不能为负数")
    if age > 150:
        raise ValueError("年龄不合理")
    return f"年龄 {age} 合理"

try:
    check_age(-5)
except ValueError as e:
    print(f"检查失败: {e}")

# --- 7.5 自定义异常 ---
class AppError(Exception):
    """应用异常基类"""
    pass

class ValidationError(AppError):
    """数据验证异常"""
    def __init__(self, field, message):
        self.field = field
        self.message = message
        super().__init__(f"{field}: {message}")

class BusinessError(AppError):
    """业务逻辑异常"""
    pass

def validate_email(email):
    if "@" not in email:
        raise ValidationError("email", "邮箱格式不正确")
    return True

try:
    validate_email("invalid-email")
except ValidationError as e:
    print(f"验证错误 - 字段: {e.field}, 消息: {e.message}")
except AppError as e:
    print(f"应用错误: {e}")

# --- 7.6 异常链 (Exception Chaining) ---
try:
    try:
        value = int("abc")
    except ValueError as e:
        raise ValidationError("age", "年龄必须是整数") from e
except ValidationError as e:
    print(f"最终异常: {e}")
    print(f"原始异常: {e.__cause__}")

# --- 7.7 上下文管理器 ---
# 实现上下文管理协议 (__enter__ / __exit__)

class FileManager:
    """自定义文件管理器"""

    def __init__(self, filename, mode):
        self.filename = filename
        self.mode = mode
        self.file = None

    def __enter__(self):
        print(f"打开文件: {self.filename}")
        self.file = open(self.filename, self.mode, encoding="utf-8")
        return self.file

    def __exit__(self, exc_type, exc_val, exc_tb):
        print(f"关闭文件: {self.filename}")
        if self.file:
            self.file.close()
        if exc_type:
            print(f"发生异常: {exc_type.__name__}: {exc_val}")
        return False # 不抑制异常

# 使用自定义上下文管理器
with FileManager("test_ctx.txt", "w") as f:
    f.write("上下文管理器测试")

# --- 7.8 contextlib 简化 ---
from contextlib import contextmanager

@contextmanager
def timer_context(label):
    """计时上下文管理器"""
    import time
    start = time.time()
    try:
        yield # 在这里执行 with 块内的代码
    finally:
        elapsed = time.time() - start
        print(f"[{label}] 耗时: {elapsed:.4f}秒")

with timer_context("数据处理"):
    # 模拟耗时操作
    total = sum(range(1000000))
    print(f"计算结果: {total}")

# 清理
os.remove("test_ctx.txt") if os.path.exists("test_ctx.txt") else None

# --- 7.9 断言 ---
def calculate_average(numbers):
    assert len(numbers) > 0, "列表不能为空"
    return sum(numbers) / len(numbers)

print(calculate_average([1, 2, 3, 4, 5])) # 3.0

try:
    calculate_average([])
except AssertionError as e:
    print(f"断言失败: {e}") # 列表不能为空

# --- 7.10 常见内置异常层级 ---
"""
BaseException
├── SystemExit
├── KeyboardInterrupt
├── GeneratorExit
└── Exception
├── StopIteration
├── ArithmeticError
│ ├── ZeroDivisionError
│ └── OverflowError
├── LookupError
│ ├── IndexError
│ └── KeyError
├── OSError
│ ├── FileNotFoundError
│ ├── PermissionError
│ └── FileExistsError
├── TypeError
├── ValueError
│ └── UnicodeDecodeError
├── AttributeError
├── ImportError
├── RuntimeError
│ └── RecursionError
├── NameError
├── StopAsyncIteration
└── Warning
├── DeprecationWarning
└── UserWarning
"""


# ============================================================
# 八、模块与包
# ============================================================

# --- 8.1 导入模块的方式 ---

# 导入整个模块
import math
print(math.pi) # 3.141592653589793
print(math.sqrt(16)) # 4.0

# 导入特定函数/变量
from math import sqrt, pi, ceil
print(sqrt(25)) # 5.0
print(ceil(3.2)) # 4

# 导入并设置别名
# import numpy as np # 需要安装: pip install numpy
# import pandas as pd # 需要安装: pip install pandas

# from 模块 import *
# 不推荐：可能导致命名冲突
# from math import *

# 导入自定义模块（假设存在 mymodule.py）
# import mymodule
# from mymodule import my_function

# --- 8.2 常用标准库 ---

# sys 模块 - 系统相关
import sys
print(sys.version) # Python 版本
print(sys.platform) # 平台信息
# print(sys.argv) # 命令行参数

# os 模块 - 操作系统接口（前面已演示）
import os
print(os.name) # posix / nt

# random 模块 - 随机数
import random

print(random.random()) # 0.0~1.0 随机浮点数
print(random.randint(1, 100)) # 1~100 随机整数
print(random.choice(["A", "B", "C"])) # 随机选择
print(random.sample(range(100), 5)) # 随机抽样

items = [1, 2, 3, 4, 5]
random.shuffle(items) # 原地打乱
print(items)

# 设置随机种子（可复现）
random.seed(42)
print(random.random())

# datetime 模块 - 日期时间
from datetime import datetime, date, timedelta, timezone

now = datetime.now()
print(now) # 2026-09-14 12:00:00.123456
print(now.year, now.month, now.day)
print(now.strftime("%Y-%m-%d %H:%M:%S")) # 格式化
print(now.strftime("%Y年%m月%d日"))

today = date.today()
print(today)

# 日期运算
tomorrow = today + timedelta(days=1)
last_week = today - timedelta(weeks=1)
print(f"明天: {tomorrow}")
print(f"上周: {last_week}")

# 字符串解析为日期
dt = datetime.strptime("2024-01-15 10:30:00", "%Y-%m-%d %H:%M:%S")
print(dt)

# 时区
utc_now = datetime.now(timezone.utc)
print(f"UTC时间: {utc_now}")

# time 模块 - 时间戳
import time
print(time.time()) # Unix 时间戳
timestamp = time.time()
local_time = time.localtime(timestamp)
print(time.strftime("%H:%M:%S", local_time))

# time.sleep() 延时
time.sleep(0.01) # 暂停 0.01 秒

# calendar 模块
import calendar
print(calendar.month(2026, 9)) # 打印日历

# --- 8.3 正则表达式 (re 模块) ---
import re

# 查找
result = re.search(r"\d+", "订单号: A12345")
if result:
    print(result.group()) # 12345

# 匹配邮箱
email_pattern = r"[\w.+-]+@[\w-]+\.[\w.]+"
email = re.search(email_pattern, "联系: test@example.com")
if email:
    print(email.group()) # test@example.com

# 查找所有
phones = re.findall(r"\d{3}-\d{4}", "电话: 123-4567, 987-6543")
print(phones) # ['123-4567', '987-6543']

# 替换
text = "2024-01-15"
normalized = re.sub(r"(\d{4})-(\d{2})-(\d{2})", r"\3/\2/\1", text)
print(normalized) # 15/01/2024

# 分割
parts = re.split(r"[,;\s]+", "a, b; c d,e")
print(parts) # ['a', 'b', 'c', 'd', 'e']

# 编译正则（提高性能）
pattern = re.compile(r"\d+")
print(pattern.findall("a1b2c3")) # ['1', '2', '3']

# --- 8.4 functools 模块 ---
from functools import reduce, partial, wraps

# reduce - 归约
product = reduce(lambda a, b: a * b, [1, 2, 3, 4, 5])
print(product) # 120

# partial - 偏函数
def power(base, exp):
    return base ** exp

square = partial(power, exp=2)
cube = partial(power, exp=3)
print(square(5)) # 25
print(cube(3)) # 27

# --- 8.5 itertools 模块 ---
from itertools import chain, count, cycle, repeat, \
    islice, starmap, product as iproduct, \
    permutations, combinations, groupby

# chain - 连接多个可迭代对象
chained = list(chain([1, 2], [3, 4], [5]))
print(chained) # [1, 2, 3, 4, 5]

# islice - 切片迭代器
infinite = count(1)
slice_result = list(islice(infinite, 5))
print(slice_result) # [1, 2, 3, 4, 5]

# 排列组合
perms = list(permutations("ABC", 2))
print(perms) # [('A','B'), ('A','C'), ('B','A'), ...]

combs = list(combinations("ABC", 2))
print(combs) # [('A','B'), ('A','C'), ('B','C')]

# 笛卡尔积
cart = list(iproduct("AB", "12"))
print(cart) # [('A','1'), ('A','2'), ('B','1'), ('B','2')]

# groupby - 分组（需先排序）
data = [("A", 1), ("A", 2), ("B", 1), ("B", 2), ("C", 1)]
for key, group in groupby(data, lambda x: x[0]):
    print(f"{key}: {list(group)}")

# --- 8.6 logging 模块 ---
import logging

# 配置日志
logging.basicConfig(
    level=logging.DEBUG,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S"
)

logger = logging.getLogger("my_app")

logger.debug("调试信息")
logger.info("一般信息")
logger.warning("警告信息")
logger.error("错误信息")
# logger.critical("严重错误")

# --- 8.7 包的结构 ---
"""
包是一个包含 __init__.py 的目录

mypackage/
├── __init__.py # 包初始化文件
├── module1.py # 模块1
├── module2.py # 模块2
└── subpackage/ # 子包
├── __init__.py
└── module3.py

# 使用方式:
# from mypackage import module1
# from mypackage.subpackage import module3
# from mypackage.module1 import func1
"""

# --- 8.8 if __name__ == "__main__" ---
# 模块作为脚本运行 vs 被导入

def main():
    """主函数"""
    print("这是主程序入口")

if __name__ == "__main__":
    # 当文件直接运行时执行
    # 当被导入时不执行
    main()


# ============================================================
# 九、进阶内容
# ============================================================

# --- 9.1 迭代器协议 ---
# 实现 __iter__ 和 __next__ 方法

class Countdown:
    """倒计时迭代器"""

    def __init__(self, start):
        self.current = start

    def __iter__(self):
        return self

    def __next__(self):
        if self.current <= 0:
            raise StopIteration
        self.current -= 1
        return self.current + 1

# 使用迭代器
countdown = Countdown(5)
for num in countdown:
    print(num, end=" ") # 5 4 3 2 1
print()

# 手动迭代
iterator = iter(Countdown(3))
print(next(iterator)) # 3
print(next(iterator)) # 2
print(next(iterator)) # 1
# print(next(iterator)) # StopIteration

# --- 9.2 装饰器进阶 ---

class ClassPropertyDescriptor:
    """类属性描述符"""
    def __get__(self, obj, objtype=None):
        return self.fget(objtype)

    def __set__(self, obj, value):
        raise AttributeError("只读属性")

    def __init__(self, fget):
        self.fget = fget

def classproperty(func):
    """类属性装饰器"""
    return ClassPropertyDescriptor(func)

class AppConfig:
    """应用配置"""
    _version = "1.0.0"

    @classproperty
    def version(cls):
        return cls._version

print(AppConfig.version) # 1.0.0

# --- 9.3 元类 (Metaclass) ---

# type 是所有类的元类
class Meta(type):
    """自定义元类"""

    def __new__(mcs, name, bases, namespace):
        # 在创建类时添加功能
        print(f"元类创建类: {name}")
        cls = super().__new__(mcs, name, bases, namespace)
        return cls

class SingletonMeta(type):
    """单例元类"""
    _instances = {}

    def __call__(cls, *args, **kwargs):
        if cls not in cls._instances:
            cls._instances[cls] = super().__call__(*args, **kwargs)
        return cls._instances[cls]

class Database(metaclass=SingletonMeta):
    """单例数据库连接"""
    def __init__(self):
        print("初始化数据库连接")

db1 = Database() # 初始化数据库连接
db2 = Database()
print(db1 is db2) # True - 同一实例

# --- 9.4 描述符 (Descriptor) ---

class TypedField:
    """类型检查描述符"""

    def __init__(self, expected_type, name=None):
        self.expected_type = expected_type
        self.name = name

    def __set_name__(self, owner, name):
        self.name = name

    def __get__(self, obj, objtype=None):
        if obj is None:
            return self
        return obj.__dict__.get(self.name)

    def __set__(self, obj, value):
        if not isinstance(value, self.expected_type):
            raise TypeError(
                f"{self.name} 必须是 {self.expected_type.__name__} 类型, "
                f"实际是 {type(value).__name__}"
            )
        obj.__dict__[self.name] = value

class User:
    """使用描述符的 User 类"""
    name = TypedField(str)
    age = TypedField(int)
    email = TypedField(str)

    def __init__(self, name, age, email):
        self.name = name
        self.age = age
        self.email = email

user = User("张三", 25, "zhangsan@example.com")
print(user.name, user.age, user.email)

try:
    user.age = "twenty" # TypeError: age 必须是 int 类型
except TypeError as e:
    print(f"类型检查: {e}")

# --- 9.5 多线程与多进程 ---
import threading
import queue

# 多线程基础
def worker(thread_id, results):
    """线程工作函数"""
    print(f"线程 {thread_id} 开始")
    time.sleep(0.1)
    results.append(f"线程{thread_id}完成")
    print(f"线程 {thread_id} 结束")

results = []
threads = []

for i in range(3):
    t = threading.Thread(target=worker, args=(i, results))
    threads.append(t)
    t.start()

# 等待所有线程完成
for t in threads:
    t.join()

print(f"结果: {results}")

# 线程安全队列
q = queue.Queue()

def producer():
    for i in range(5):
        q.put(f"项目{i}")
        time.sleep(0.05)

def consumer():
    while True:
        item = q.get()
        if item is None:
            break
        print(f"消费: {item}")
        q.task_done()

# 启动生产者和消费者
p_thread = threading.Thread(target=producer)
c_thread = threading.Thread(target=consumer)

p_thread.start()
c_thread.start()

p_thread.join()
q.put(None) # 发送停止信号
c_thread.join()

# Lock 线程锁
lock = threading.Lock()
shared_counter = 0

def safe_increment():
    global shared_counter
    for _ in range(10000):
        with lock: # 自动获取和释放锁
            shared_counter += 1

t1 = threading.Thread(target=safe_increment)
t2 = threading.Thread(target=safe_increment)
t1.start()
t2.start()
t1.join()
t2.join()
print(f"线程安全计数: {shared_counter}") # 20000

# --- 9.6 asyncio 异步编程 ---
import asyncio

async def async_worker(name, delay):
    """异步工作函数"""
    print(f"异步任务 {name} 开始")
    await asyncio.sleep(delay) # 非阻塞等待
    print(f"异步任务 {name} 完成 (延迟{delay}秒)")
    return f"{name}-result"

async def async_main():
    """异步主函数"""
    # 并发执行多个任务
    results = await asyncio.gather(
        async_worker("A", 0.2),
        async_worker("B", 0.1),
        async_worker("C", 0.3)
    )
    print(f"异步结果: {results}")

# 运行异步事件循环
# asyncio.run(async_main())

# --- 9.7 并发池 ---
from concurrent.futures import ThreadPoolExecutor, ProcessPoolExecutor

def cpu_heavy_task(n):
    """CPU密集型任务"""
    return sum(i * i for i in range(n))

# 线程池
with ThreadPoolExecutor(max_workers=4) as executor:
    futures = [executor.submit(cpu_heavy_task, 100000) for _ in range(4)]
    results = [f.result() for f in futures]
    print(f"线程池结果: {results}")

# --- 9.8 闭包进阶 ---
def make_counter():
    """创建一个计数器（闭包保存状态）"""
    count = 0

    def counter():
        nonlocal count # 引用外层变量
        count += 1
        return count

    return counter

counter = make_counter()
print(counter()) # 1
print(counter()) # 2
print(counter()) # 3

# --- 9.9 函数缓存 ---
from functools import lru_cache

# Python 3.9+: @cache 等价于 @lru_cache(maxsize=None)
@lru_cache(maxsize=None) # 无限缓存
def expensive_compute(n):
    """耗时计算（带缓存）"""
    result = sum(i ** 2 for i in range(n))
    return result

print(expensive_compute(10000)) # 首次计算
print(expensive_compute(10000)) # 命中缓存
print(expensive_compute.cache_info()) # CacheInfo(hits=1, misses=1, ...)

# --- 9.10 slots 优化内存 ---
class PointOptimized:
    """使用 __slots__ 优化内存（禁止动态属性）"""
    __slots__ = ('x', 'y')

    def __init__(self, x, y):
        self.x = x
        self.y = y

pt = PointOptimized(1, 2)
print(pt.x, pt.y)
# pt.z = 3 # AttributeError: 不允许动态属性

# --- 9.11 常用内置函数 ---

# enumerate - 同时获取索引和值
lst = ['a', 'b', 'c']
print(list(enumerate(lst))) # [(0, 'a'), (1, 'b'), (2, 'c')]

# zip - 打包
names = ['Alice', 'Bob']
ages = [25, 30]
print(list(zip(names, ages))) # [('Alice', 25), ('Bob', 30)]

# map - 映射
print(list(map(str, [1, 2, 3]))) # ['1', '2', '3']

# filter - 过滤
print(list(filter(None, [0, 1, 2, 0, 3]))) # [1, 2, 3]

# sorted - 排序
print(sorted([3, 1, 4, 1, 5, 9, 2, 6]))
print(sorted([3, 1, 4, 1, 5, 9, 2, 6], reverse=True))

# reversed - 反转
print(list(reversed([1, 2, 3]))) # [3, 2, 1]

# any / all
print(any([False, True, False])) # True (至少一个为True)
print(all([True, True, True])) # True (全部为True)
print(any([False, False])) # False
print(all([True, False])) # False

# sum / min / max
print(sum([1, 2, 3, 4, 5])) # 15
print(min([3, 1, 4, 1, 5])) # 1
print(max([3, 1, 4, 1, 5])) # 5

# abs / round / pow / divmod
print(abs(-5)) # 5
print(round(3.7)) # 4
print(round(3.14159, 2)) # 3.14
print(pow(2, 10)) # 1024
print(divmod(17, 5)) # (3, 2) - 商和余数

# --- 9.12 上下文管理器上下文表达式 ---
# 多个上下文管理器
# with open("a.txt") as fa, open("b.txt") as fb:
# pass

# Python 3.10+ 圆括号语法
# with (
# open("a.txt") as fa,
# open("b.txt") as fb
# ):
# pass

# --- 9.13 dataclass 进阶 ---
try:
    from dataclasses import dataclass as _dataclass

    @_dataclass(frozen=True) # 不可变 dataclass
    class Point3D:
        x: float
        y: float
        z: float = 0.0

        def distance_to(self, other):
            return (
                (self.x - other.x) ** 2 +
                (self.y - other.y) ** 2 +
                (self.z - other.z) ** 2
            ) ** 0.5

    p1 = Point3D(1, 2, 3)
    p2 = Point3D(4, 6, 3)
    print(f"距离: {p1.distance_to(p2):.2f}") # 5.00
    print(hash(p1)) # frozen dataclass 可哈希
except ImportError:
    print("dataclasses 模块需要 Python 3.7+，当前版本不支持")

# --- 9.14 typing 类型提示进阶 ---
from typing import (
    Any, Callable, Tuple, Set, FrozenSet,
    Iterator, Generator, TypeVar, Generic, NewType
)

# TypeVar - 泛型类型变量
T = TypeVar('T')

def first_item(items):
    """返回列表第一个元素（泛型）"""
    # 注: Python 3.9+ 可用 list[T] 注解, 3.6 用 typing.List
    return items[0]

print(first_item([1, 2, 3])) # 1
print(first_item(["a", "b"])) # a

# Generic - 泛型类
class Stack(Generic[T]):
    """泛型栈"""

    def __init__(self):
        self._items = []

    def push(self, item):
        self._items.append(item)

    def pop(self):
        return self._items.pop()

    def is_empty(self):
        return len(self._items) == 0

int_stack = Stack() # Python 3.9+ 可写 Stack[int]()
int_stack.push(1)
int_stack.push(2)
print(int_stack.pop()) # 2

str_stack = Stack() # Python 3.9+ 可写 Stack[str]()
str_stack.push("hello")
print(str_stack.pop()) # hello

# Protocol - 结构化子类型（鸭子类型）
# 注意: typing.Protocol 需要 Python 3.8+
try:
    from typing import Protocol, runtime_checkable

    @runtime_checkable
    class HasLength(Protocol):
        def __len__(self) -> int: ...

    def get_length(obj):
        return len(obj)

    print(get_length([1, 2, 3])) # 3
    print(get_length("hello")) # 5
    print(isinstance([1, 2], HasLength)) # True
except ImportError:
    print("Protocol 需要 Python 3.8+，当前版本不支持")

# NewType - 创建类型别名
UserId = NewType('UserId', int)

def get_user(uid):
    return f"User-{uid}"

uid = UserId(42)
print(get_user(uid)) # User-42

# Callable 类型提示
def apply_func(func, a, b):
    return func(a, b)

print(apply_func(lambda x, y: x + y, 3, 5)) # 8

print("\n" + "=" * 60)
print("Python 完整学习指南 - 全部内容执行完毕！")
print("=" * 60)
