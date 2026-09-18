from pathlib import Path

# 占位符 pass 暂是无结果的 如 if a > 10; 判断大于10 要做什么，暂无结果就写pass 占位防报错
# 单行注释
print('单行注释')
"""
多行注释
写法1
"""
'''
多行注释
写法二
'''
print('多行注释')
 # print 内置的输出函数，把传入的值转换成文本后输出到标准输出（通常是终端/控制台），常用于显示结果、调试和与用户交互
print('把值输出到标准输出')
# 变量声明输出
a = '第一个变量声明'
print("变量声明输出" + a)
print("hello")          # 输出字符串
print(123)              # 数字
print(True)             # 布尔
print([1, 2, 3])        # 列表等容器
print()                 # 空行
# 输出多个值（自动加空格）
print("a", "b", "c")    # a b c
# 字符串拼接 / 格式化（最常用）
name, age = "Tom", 18
# 用 + 拼接（两边必须都是字符串）
print("我是" + name)                    
 # f-string，推荐 等同于 format 方法 ("我是{}，今年{}岁".format(name, age)) 
print(f"我是{name}，今年{age}岁")       
# 老式 % 格式化-"我是%s, 今年%d岁" % (name, age)
print(f"我是{name}，今年{age}岁")    
# 控制分隔符与结尾  
print("a", "b", sep="-")    # a-b        默认 sep=" "
print("a", end="")          # 不换行
print("b", end="\n")        # 默认 end="\n"换行
print("加载中", end="\r")    # 回车，覆盖同一行（进度条效果）
# 输出到文件 w模式 文件存在一定会清空内容，重新写入！open文件不存在则创建文件
# 常用模式："w" 写 会清空原文件 追加用 "a" "r" 读、"x" 独占创建（已存在就报错）、非文本文件 "rb"/"wb" 二进制（此时不能传 encoding）
p = Path(__file__).parent / "out.txt"      # 始终和脚本同目录
with open(p, "a", encoding="utf-8") as f:
    print("写进文件11111", file=f)     # 默认 file=sys.stdout
# 也可以输出到 sys.stderr：
import sys

print("出错啦", file=sys.stderr)
# 最简单的交互
# one = input('请输入第一个数字')
# print(f"'查看类型{type(one)}input 接收的永远是字符串- str类型'" )
# print(f"转化前类型: {type(one)}, 转化后类型:{type(int(one)),'想把类型1转化成那种类型2就是类型2(值)- int(a) 字符串转整数'}")
# two = int(input('请输入第二个数字'))

# print(int(one) + two )

# range(n)从0数到n,结果不包含n; range(m, n) 从m加到n,结果不包含n; range(m, n, s) 从m加到n,每次间隔s,结果不包含n
for i in range(10): # 结果是从0加到9
    print(i)



#占位符 %s万能占位符（字符串/整数/小数等） %d整数 %f 小数
name = '张三'
age = 26
s0 = '我叫%s' % name  # noqa: UP031
s = '我叫%s, 今年%d' % (name, age)  # noqa: UP031
s1 = '我叫{}, 今年{}'.format(name, age)  # noqa: UP032
print(s, '---', s1)  
print('我叫%s, 今年%d' % (name, age))  # noqa: UP031
print(f'我是{name}，今年{age}岁') # 推荐写法

# 切片/截取 索引从0开始 s1[:3] 从0开始3 s1[1:] 从1到结尾 s1[:] 从0到结尾 [::-1] 默认从左往右， 第三个参数-1 从右往左-倒数/反转
# [1:8:2] 从1到8 间隔两位取数 [-1:-8:-2] 倒着数从1到8 间隔两位取数
s1 = '我叫张三，今年26'
print(s1[1], s1[-1], s1[1:3]) # s1索引为1的，s1从后数索引为1的-倒数第一，s1索引从1开始到索引3结束，不包含索引3

# lower() 转小写 upper() 转大写-常用于验证码判断 capitalize() 首字母大写
# strip() 消除字符串首尾空白符 -常用于内容校验 replace(1，2)字符串替换 1替换为2-常用于内容去除空格等
# split(',') 分割 用数据中的,分割数据返回数组 
# print(1 in s1) # 1 是否在s1中 返回 true false， in 存在 not in 不存在
# s1.startswith('1') # 是否以 1开头 endswith(0)是否以0结尾
# s1.isdecimal() #  isdecimal() 是否为小数 isdigit()是否为整数


# tuple 元组 内容不可变 （1, 2, 3）,(1)只有一个元素默认是字符串-可变，(1,) 写法不可变
# 特殊情况 元组(1, 2, 3, [a, b , c]) 数组内容可变可增删改查，极少有这么做的

# set 集合 {} 无内容为dict 字典, {1, 2, '3333'} 集合无序的，不能放数组, 重要作用：去重-之后数据无序 list(set(list))
# set 进行数据存储时需要进行哈希计算，根据计算出来的哈希值存储数据，不可哈希的类型无法存放-数组/字典/set集合
# 不可变的数据类型可进行哈希计算 字符串/数字/元组/布尔, 
# (s1 & s2) 获取交集 (s1 | s2) 获取并集 (s1 - s2) 获取差集
 
 # dict字典-对象 {key1: 1, key2: 2}

 # bytes 字符集和编码 对字符饥节的编码encode('utf-8')-把内容转为字节/字节解码bytes.decode('gbk')-字节转内容
