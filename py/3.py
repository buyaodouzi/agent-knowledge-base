# ------------------------------------------------------------
# 1. 最基础的装饰器：不带参数的"函数装饰器" 闭包是"机制"，装饰器是"用法/模式"。装饰器通常用闭包实现，因此两者经常一起出现
# ------------------------------------------------------------
def simple_decorator(func):
    """接收 func，返回 wrapper"""

    def wrapper(*args, **kwargs):          # *args/**kwargs 保证能转发任意签名的调用
        print(f"  [进入] {func.__name__}")
        result = func(*args, **kwargs)     # 调用原函数，拿到返回值
        print(f"  [离开] {func.__name__}")
        return result                      # 必须把返回值透传出去，否则调用方拿到 None

    return wrapper                         # 返回新函数（不调用它）


@simple_decorator                          # 等价于: say = simple_decorator(say)
def say(name):
    print(f"  你好, {name}")
    return name

print("=== 1. 基础装饰器 ===")
print("返回值:", say("Tom")) 

# 数组推导式 [数据 for循环 if判断]
# list = [i for i in range(0, 10, 2)]
lis = [i * 5 for i in range(10) if i % 2 == 0]
print(lis)

# 集合推导式  {数据 for循环 if判断}
s = {f"集合推导式{i}" for i in range(10) if i % 2 == 0}
print(s)
ls = ['a', 'b', 'c']
s1 = {f"对象推导式{i}-{v}" for i, v in enumerate(ls)}
print(s1)

# 对象-字典推导式 {k:v for循环 if判断}
obj = {k :f"对象推导式{k}" for k in range(10) }
print(obj)
lst = ['a', 'b', 'c']
obj1 = {k :f"对象推导式{k}-{lst[k]}" for k in range(len(lst))}
print(obj1)

obj2 = {k :f"对象推导式{v}" for k, v in enumerate(lst)}
print(obj2)

#元组的叫生成器表达式和 集合推导式用法一致 (数据 for循环 if判断)
g = (i for i in range(10)) # 生成器本质是迭代器
print(g)
print(list(g))