# -*- coding: utf-8 -*-
"""
设计模式与架构完整学习指南
从面向对象到微服务架构的系统示例和详细说明

对应总纲(0.py) 第八章: 进阶内容 + 第十三章: 设计模式 + 二十(A2)

目录:
一、SOLID 原则
二、创建型设计模式
三、结构型设计模式
四、行为型设计模式
五、Python 特色设计模式
六、架构模式
七、项目工程化最佳实践
八、最佳实践总结

兼容性说明:
- 目标 Python 版本: 3.6.8
- 全部使用标准库，无第三方依赖
"""

# ============================================================
# 一、SOLID 原则
# ============================================================

print("=" * 60)
print("一、SOLID 原则")
print("=" * 60)

# --- 1.1 单一职责原则 (SRP) ---
"""
S - Single Responsibility Principle (单一职责)
一个类只应该有一个被修改的原因

错误示例:
class User:
def login(self): ... # 认证逻辑
def send_email(self): ... # 邮件逻辑
def generate_report(self): ... # 报告逻辑
↑ 一个类承担了太多职责

正确示例: 按职责拆分
"""

class User:
    """用户数据模型 - 只负责数据"""
    def __init__(self, username, email):
        self.username = username
        self.email = email

class AuthService:
    """认证服务 - 只负责认证"""
    def login(self, user, password):
        # 认证逻辑
        return True

class EmailService:
    """邮件服务 - 只负责发邮件"""
    def send_email(self, to, subject, body):
        print("发送邮件到 {}: {}".format(to, subject))

print("SRP 示例: User / AuthService / EmailService 各司其职")

# --- 1.2 开闭原则 (OCP) ---
"""
O - Open/Closed Principle (开闭原则)
对扩展开放，对修改关闭

通过继承/接口实现扩展，不修改原有代码
"""

from abc import ABC, abstractmethod

class DiscountStrategy(ABC):
    """折扣策略抽象基类"""
    @abstractmethod
    def calculate(self, price):
        pass

class NormalDiscount(DiscountStrategy):
    """无折扣"""
    def calculate(self, price):
        return price

class VIPDiscount(DiscountStrategy):
    """VIP 折扣"""
    def calculate(self, price):
        return price * 0.8

class SuperVIPDiscount(DiscountStrategy):
    """超级 VIP 折扣"""
    def calculate(self, price):
        return price * 0.6

class PriceCalculator:
    """价格计算器 - 对扩展开放，对修改关闭"""
    def __init__(self, strategy):
        self._strategy = strategy

    def set_strategy(self, strategy):
        self._strategy = strategy

    def calculate_price(self, price):
        return self._strategy.calculate(price)

calc = PriceCalculator(NormalDiscount())
print("普通用户 100元 -> {}元".format(calc.calculate_price(100)))
calc.set_strategy(VIPDiscount())
print("VIP用户 100元 -> {}元".format(calc.calculate_price(100)))
calc.set_strategy(SuperVIPDiscount())
print("超级VIP 100元 -> {}元".format(calc.calculate_price(100)))

# --- 1.3 里氏替换原则 (LSP) ---
"""
L - Liskov Substitution Principle (里氏替换)
子类必须能替换父类而不影响程序正确性

核心: 子类不要破坏父类的行为约定
"""
print("\nLSP: 子类必须能完全替换父类")

# --- 1.4 接口隔离原则 (ISP) ---
"""
I - Interface Segregation Principle (接口隔离)
客户端不应被迫依赖它不使用的方法

示例: 不要把所有方法塞进一个庞大接口
"""
print("ISP: 将大接口拆分为多个专用小接口")

# --- 1.5 依赖倒置原则 (DIP) ---
"""
D - Dependency Inversion Principle (依赖倒置)
高层模块不应依赖低层模块，二者都应依赖抽象
抽象不应依赖细节，细节应依赖抽象
"""

class MessageSender(ABC):
    """消息发送抽象接口"""
    @abstractmethod
    def send(self, message):
        pass

class EmailSender(MessageSender):
    """邮件发送实现"""
    def send(self, message):
        print("邮件发送: {}".format(message))

class SmsSender(MessageSender):
    """短信发送实现"""
    def send(self, message):
        print("短信发送: {}".format(message))

class NotificationService:
    """通知服务 - 依赖抽象，不依赖具体实现"""
    def __init__(self, sender):
        self._sender = sender # 依赖 MessageSender 抽象

    def notify(self, message):
        self._sender.send(message)

# 高层模块 NotificationService 依赖抽象 MessageSender
# 具体实现可替换，不影响高层模块
notifier = NotificationService(EmailSender())
notifier.notify("订单已发货")
notifier = NotificationService(SmsSender())
notifier.notify("验证码: 8888")

print("\nDIP: NotificationService 依赖 MessageSender 抽象，而非具体实现")


# ============================================================
# 二、创建型设计模式
# ============================================================

print("\n" + "=" * 60)
print("二、创建型设计模式")
print("=" * 60)

# --- 2.1 单例模式 (Singleton) ---
print("\n--- 2.1 单例模式 ---")

class Singleton:
    """线程安全的单例模式（模块级单例）"""
    _instance = None
    _initialized = False

    def __new__(cls, *args, **kwargs):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        if not Singleton._initialized:
            self.config = {"env": "production", "debug": False}
            Singleton._initialized = True

s1 = Singleton()
s2 = Singleton()
print("s1 is s2: {}".format(s1 is s2)) # True

# --- 2.2 工厂方法模式 (Factory Method) ---
print("\n--- 2.2 工厂方法模式 ---")

class Animal(ABC):
    @abstractmethod
    def speak(self):
        pass

class Dog(Animal):
    def speak(self):
        return "汪汪!"

class Cat(Animal):
    def speak(self):
        return "喵喵!"

class AnimalFactory:
    """动物工厂"""
    @staticmethod
    def create(animal_type):
        animals = {
            "dog": Dog,
            "cat": Cat,
        }
        if animal_type in animals:
            return animals[animal_type]()
        raise ValueError("未知动物类型: {}".format(animal_type))

dog = AnimalFactory.create("dog")
cat = AnimalFactory.create("cat")
print("Dog: {}".format(dog.speak()))
print("Cat: {}".format(cat.speak()))

# --- 2.3 抽象工厂模式 (Abstract Factory) ---
print("\n--- 2.3 抽象工厂模式 ---")

class GUIComponent(ABC):
    """GUI 组件抽象"""
    @abstractmethod
    def render(self):
        pass

class WindowsButton(GUIComponent):
    def render(self):
        return "[Windows Button]"

class MacButton(GUIComponent):
    def render(self):
        return "[Mac Button]"

class WindowsCheckbox(GUIComponent):
    def render(self):
        return "[Windows Checkbox]"

class MacCheckbox(GUIComponent):
    def render(self):
        return "[Mac Checkbox]"

class GUIFactory(ABC):
    """GUI 抽象工厂"""
    @abstractmethod
    def create_button(self):
        pass
    @abstractmethod
    def create_checkbox(self):
        pass

class WindowsFactory(GUIFactory):
    def create_button(self):
        return WindowsButton()
    def create_checkbox(self):
        return WindowsCheckbox()

class MacFactory(GUIFactory):
    def create_button(self):
        return MacButton()
    def create_checkbox(self):
        return MacCheckbox()

def render_ui(factory):
    """客户端代码 - 使用抽象工厂"""
    button = factory.create_button()
    checkbox = factory.create_checkbox()
    print(button.render())
    print(checkbox.render())

print("Windows UI:")
render_ui(WindowsFactory())
print("Mac UI:")
render_ui(MacFactory())

# --- 2.4 建造者模式 (Builder) ---
print("\n--- 2.4 建造者模式 ---")

class Computer:
    """电脑产品"""
    def __init__(self):
        self.cpu = None
        self.ram = None
        self.storage = None
        self.gpu = None

    def __str__(self):
        return "Computer(CPU={}, RAM={}GB, Storage={}GB, GPU={})".format(
            self.cpu, self.ram, self.storage, self.gpu
        )

class ComputerBuilder:
    """电脑建造者"""
    def __init__(self):
        self._computer = Computer()

    def set_cpu(self, cpu):
        self._computer.cpu = cpu
        return self # 链式调用

    def set_ram(self, ram):
        self._computer.ram = ram
        return self

    def set_storage(self, storage):
        self._computer.storage = storage
        return self

    def set_gpu(self, gpu):
        self._computer.gpu = gpu
        return self

    def build(self):
        computer = self._computer
        self._computer = Computer() # 重置
        return computer

# 使用建造者
gaming_pc = (ComputerBuilder()
    .set_cpu("i9-13900K")
    .set_ram(32)
    .set_storage(2000)
    .set_gpu("RTX 4090")
    .build())
print("游戏主机: {}".format(gaming_pc))

office_pc = (ComputerBuilder()
    .set_cpu("i5-13400")
    .set_ram(16)
    .set_storage(500)
    .build()) # 不设 GPU
print("办公电脑: {}".format(office_pc))

# --- 2.5 原型模式 (Prototype) ---
print("\n--- 2.5 原型模式 ---")

import copy

class Template:
    """原型模板"""
    def __init__(self, name, items):
        self.name = name
        self.items = items

    def clone(self):
        return copy.deepcopy(self)

    def __str__(self):
        return "{}(items={})".format(self.name, self.items)

original = Template("月报模板", ["标题", "概要", "数据", "分析"])
clone1 = original.clone()
clone1.name = "周报模板"
clone1.items.append("下周计划")
print("原模板: {}".format(original))
print("克隆1: {}".format(clone1))


# ============================================================
# 三、结构型设计模式
# ============================================================

print("\n" + "=" * 60)
print("三、结构型设计模式")
print("=" * 60)

# --- 3.1 适配器模式 (Adapter) ---
print("\n--- 3.1 适配器模式 ---")

class OldPrinter:
    """旧打印机接口"""
    def print_old(self, text):
        print("[旧接口] 打印: {}".format(text))

class NewPrinterInterface(ABC):
    """新打印机接口"""
    @abstractmethod
    def print_text(self, text):
        pass

class PrinterAdapter(NewPrinterInterface):
    """适配器 - 让旧打印机适配新接口"""
    def __init__(self, old_printer):
        self._old_printer = old_printer

    def print_text(self, text):
        self._old_printer.print_old(text)

adapter = PrinterAdapter(OldPrinter())
adapter.print_text("Hello Adapter Pattern")

# --- 3.2 装饰器模式 (Decorator) ---
print("\n--- 3.2 装饰器模式 ---")

class Coffee(ABC):
    @abstractmethod
    def cost(self):
        pass
    @abstractmethod
    def description(self):
        pass

class SimpleCoffee(Coffee):
    def cost(self):
        return 10
    def description(self):
        return "简单咖啡"

class CoffeeDecorator(Coffee):
    def __init__(self, coffee):
        self._coffee = coffee

    def cost(self):
        return self._coffee.cost()

    def description(self):
        return self._coffee.description()

class MilkDecorator(CoffeeDecorator):
    def cost(self):
        return self._coffee.cost() + 3
    def description(self):
        return self._coffee.description() + " + 牛奶"

class SugarDecorator(CoffeeDecorator):
    def cost(self):
        return self._coffee.cost() + 1
    def description(self):
        return self._coffee.description() + " + 糖"

coffee = SimpleCoffee()
print("{}: {}元".format(coffee.description(), coffee.cost()))

milk_coffee = MilkDecorator(coffee)
print("{}: {}元".format(milk_coffee.description(), milk_coffee.cost()))

sweet_milk_coffee = SugarDecorator(milk_coffee)
print("{}: {}元".format(sweet_milk_coffee.description(), sweet_milk_coffee.cost()))

# --- 3.3 代理模式 (Proxy) ---
print("\n--- 3.3 代理模式 ---")

class RealService:
    """真实服务（重量级）"""
    def __init__(self):
        print(" [RealService] 正在加载大量资源...")
        self._data = "大量数据"

    def operation(self):
        return "处理: {}".format(self._data)

class ProxyService:
    """代理 - 延迟加载"""
    def __init__(self):
        self._real_service = None

    def operation(self):
        if self._real_service is None:
            self._real_service = RealService() # 首次使用才加载
        return self._real_service.operation()

proxy = ProxyService()
print("代理已创建（真实服务未加载）")
result = proxy.operation() # 此时才加载
print(result)

# --- 3.4 外观模式 (Facade) ---
print("\n--- 3.4 外观模式 ---")

class CPU:
    def freeze(self):
        print(" CPU: 冻结")
    def execute(self):
        print(" CPU: 执行")

class Memory:
    def load(self, position, data):
        print(" 内存: 从 {} 加载 {}".format(position, data))

class HardDrive:
    def read(self, lba, size):
        print(" 硬盘: 从扇区{} 读取{}字节".format(lba, size))
        return "OS_DATA"

class ComputerFacade:
    """外观 - 简化复杂子系统的调用"""
    def __init__(self):
        self._cpu = CPU()
        self._memory = Memory()
        self._hd = HardDrive()

    def start(self):
        """一键开机"""
        print("=== 电脑启动 ===")
        self._cpu.freeze()
        data = self._hd.read(0, 1024)
        self._memory.load(0, data)
        self._cpu.execute()
        print("=== 启动完成 ===")

facade = ComputerFacade()
facade.start()

# --- 3.5 组合模式 (Composite) ---
print("\n--- 3.5 组合模式 ---")

class FileSystemNode:
    """文件系统节点基类"""
    def __init__(self, name):
        self.name = name

    def display(self, indent=0):
        pass

class FileNode(FileSystemNode):
    def display(self, indent=0):
        print(" " * indent + "📄 {}".format(self.name))

class FolderNode(FileSystemNode):
    def __init__(self, name):
        super().__init__(name)
        self._children = []

    def add(self, node):
        self._children.append(node)

    def display(self, indent=0):
        print(" " * indent + "📁 {}".format(self.name))
        for child in self._children:
            child.display(indent + 2)

root = FolderNode("root")
home = FolderNode("home")
docs = FolderNode("docs")

root.add(home)
home.add(FileNode("readme.txt"))
home.add(docs)
docs.add(FileNode("report.pdf"))
docs.add(FileNode("notes.md"))

root.display()


# ============================================================
# 四、行为型设计模式
# ============================================================

print("\n" + "=" * 60)
print("四、行为型设计模式")
print("=" * 60)

# --- 4.1 观察者模式 (Observer) ---
print("\n--- 4.1 观察者模式 ---")

class Subject:
    """被观察者"""
    def __init__(self):
        self._observers = []
        self._state = None

    def attach(self, observer):
        self._observers.append(observer)

    def detach(self, observer):
        self._observers.remove(observer)

    def notify(self):
        for observer in self._observers:
            observer.update(self._state)

    def set_state(self, state):
        self._state = state
        print("状态变更: {}".format(state))
        self.notify()

class Observer:
    """观察者基类"""
    def update(self, state):
        pass

class EmailNotifier(Observer):
    def update(self, state):
        print(" [邮件] 收到状态更新: {}".format(state))

class SmsNotifier(Observer):
    def update(self, state):
        print(" [短信] 收到状态更新: {}".format(state))

class LogNotifier(Observer):
    def update(self, state):
        print(" [日志] 记录状态变更: {}".format(state))

subject = Subject()
subject.attach(EmailNotifier())
subject.attach(SmsNotifier())
subject.attach(LogNotifier())
subject.set_state("订单已支付")
subject.set_state("订单已发货")

# --- 4.2 策略模式 (Strategy) ---
print("\n--- 4.2 策略模式 ---")

class SortStrategy(ABC):
    @abstractmethod
    def sort(self, data):
        pass

class BubbleSort(SortStrategy):
    def sort(self, data):
        arr = list(data)
        for i in range(len(arr)):
            for j in range(0, len(arr) - i - 1):
                if arr[j] > arr[j + 1]:
                    arr[j], arr[j + 1] = arr[j + 1], arr[j]
        return arr

class QuickSort(SortStrategy):
    def sort(self, data):
        if len(data) <= 1:
            return list(data)
        pivot = data[0]
        left = [x for x in data[1:] if x <= pivot]
        right = [x for x in data[1:] if x > pivot]
        return self.sort(left) + [pivot] + self.sort(right)

class Sorter:
    def __init__(self, strategy):
        self._strategy = strategy

    def set_strategy(self, strategy):
        self._strategy = strategy

    def sort_data(self, data):
        return self._strategy.sort(data)

data = [5, 3, 8, 1, 9, 2, 7]
sorter = Sorter(BubbleSort())
print("冒泡排序: {}".format(sorter.sort_data(data)))
sorter.set_strategy(QuickSort())
print("快速排序: {}".format(sorter.sort_data(data)))

# --- 4.3 命令模式 (Command) ---
print("\n--- 4.3 命令模式 ---")

class Command(ABC):
    @abstractmethod
    def execute(self):
        pass
    @abstractmethod
    def undo(self):
        pass

class Light:
    """接收者"""
    def on(self):
        print(" 灯亮了")
    def off(self):
        print(" 灯灭了")

class LightOnCommand(Command):
    def __init__(self, light):
        self._light = light
    def execute(self):
        self._light.on()
    def undo(self):
        self._light.off()

class LightOffCommand(Command):
    def __init__(self, light):
        self._light = light
    def execute(self):
        self._light.off()
    def undo(self):
        self._light.on()

class RemoteControl:
    """调用者"""
    def __init__(self):
        self._history = []

    def execute_command(self, command):
        command.execute()
        self._history.append(command)

    def undo_last(self):
        if self._history:
            command = self._history.pop()
            command.undo()

light = Light()
remote = RemoteControl()
on_cmd = LightOnCommand(light)
off_cmd = LightOffCommand(light)

remote.execute_command(on_cmd)
remote.execute_command(off_cmd)
print("撤销:")
remote.undo_last()
remote.undo_last()

# --- 4.4 模板方法模式 (Template Method) ---
print("\n--- 4.4 模板方法模式 ---")

class DataProcessor(ABC):
    """数据处理模板"""
    def process(self):
        """模板方法 - 定义算法骨架"""
        data = self.load_data()
        result = self.transform(data)
        self.save(result)

    @abstractmethod
    def load_data(self):
        pass

    @abstractmethod
    def transform(self, data):
        pass

    @abstractmethod
    def save(self, result):
        pass

class CsvProcessor(DataProcessor):
    def load_data(self):
        print(" 加载 CSV 数据")
        return ["row1", "row2", "row3"]

    def transform(self, data):
        print(" 转换 CSV 数据")
        return [d.upper() for d in data]

    def save(self, result):
        print(" 保存处理结果: {}".format(result))

class JsonProcessor(DataProcessor):
    def load_data(self):
        print(" 加载 JSON 数据")
        return {"name": "test", "value": 123}

    def transform(self, data):
        print(" 转换 JSON 数据")
        return {k: str(v) for k, v in data.items()}

    def save(self, result):
        print(" 保存处理结果: {}".format(result))

print("CSV 处理器:")
CsvProcessor().process()
print("\nJSON 处理器:")
JsonProcessor().process()

# --- 4.5 责任链模式 (Chain of Responsibility) ---
print("\n--- 4.5 责任链模式 ---")

class Handler(ABC):
    def __init__(self):
        self._next = None

    def set_next(self, handler):
        self._next = handler
        return handler

    def handle(self, request):
        if self._can_handle(request):
            self._process(request)
        elif self._next:
            self._next.handle(request)
        else:
            print(" 无人处理: {}".format(request))

    @abstractmethod
    def _can_handle(self, request):
        pass

    @abstractmethod
    def _process(self, request):
        pass

class Level1Support(Handler):
    def _can_handle(self, request):
        return request == "简单问题"
    def _process(self, request):
        print(" L1支持处理: {}".format(request))

class Level2Support(Handler):
    def _can_handle(self, request):
        return request == "技术问题"
    def _process(self, request):
        print(" L2支持处理: {}".format(request))

class Level3Support(Handler):
    def _can_handle(self, request):
        return request == "复杂问题"
    def _process(self, request):
        print(" L3支持处理: {}".format(request))

# 构建责任链
l1 = Level1Support()
l2 = Level2Support()
l3 = Level3Support()
l1.set_next(l2).set_next(l3)

for req in ["简单问题", "技术问题", "复杂问题", "未知问题"]:
    l1.handle(req)

# ============================================================
# 五、Python 特色设计模式
# ============================================================

print("\n" + "=" * 60)
print("五、Python 特色设计模式")
print("=" * 60)

# --- 5.1 Python 装饰器 ---
print("\n--- 5.1 Python 装饰器 ---")

import time
import functools

def timer(func):
    """计时装饰器"""
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        start = time.time()
        result = func(*args, **kwargs)
        elapsed = time.time() - start
        print(" [timer] {} 耗时 {:.4f}s".format(func.__name__, elapsed))
        return result
    return wrapper

def log_call(func):
    """日志装饰器"""
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        print(" [log] 调用 {}(args={}, kwargs={})".format(
            func.__name__, args, kwargs))
        result = func(*args, **kwargs)
        print(" [log] {} 返回 {}".format(func.__name__, result))
        return result
    return wrapper

@timer
@log_call
def add(a, b):
    return a + b

add(3, 5)

# --- 5.2 带参数的装饰器 ---
print("\n--- 5.2 带参数的装饰器 ---")

def repeat(n):
    """重复执行 n 次的装饰器"""
    def decorator(func):
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            results = []
            for _ in range(n):
                results.append(func(*args, **kwargs))
            return results
        return wrapper
    return decorator

@repeat(3)
def greet(name):
    return "Hello, {}!".format(name)

print(greet("Python"))

# --- 5.3 上下文管理器 ---
print("\n--- 5.3 上下文管理器 ---")

class FileManager:
    """文件管理上下文管理器"""
    def __init__(self, filename, mode):
        self._filename = filename
        self._mode = mode
        self._file = None

    def __enter__(self):
        print(" 打开文件: {}".format(self._filename))
        self._file = open(self._filename, self._mode)
        return self._file

    def __exit__(self, exc_type, exc_val, exc_tb):
        if self._file:
            self._file.close()
            print(" 关闭文件: {}".format(self._filename))
        if exc_type:
            print(" 异常: {}".format(exc_val))
        return True # 吞掉异常

import tempfile, os
tmp = tempfile.NamedTemporaryFile(delete=False, suffix=".txt")
tmp_path = tmp.name
tmp.close()

with FileManager(tmp_path, "w") as f:
    f.write("Hello Context Manager")
    print(" 写入完成")

with FileManager(tmp_path, "r") as f:
    content = f.read()
    print(" 读取: {}".format(content))

os.unlink(tmp_path)

# --- 5.4 生成器模式 ---
print("\n--- 5.4 生成器模式 ---")

def fibonacci():
    """无限斐波那契生成器"""
    a, b = 0, 1
    while True:
        yield a
        a, b = b, a + b

def take(n, gen):
    """取生成器前 n 个值"""
    result = []
    for _ in range(n):
        result.append(next(gen))
    return result

fib = fibonacci()
print("斐波那契前10项: {}".format(take(10, fib)))

# --- 5.5 Mixin 模式 ---
print("\n--- 5.5 Mixin 模式 ---")

class JsonMixin:
    """JSON 序列化 Mixin"""
    def to_json(self):
        import json
        return json.dumps(self.__dict__, ensure_ascii=False)

class LogMixin:
    """日志 Mixin"""
    def log(self, message):
        print("[{}] {}".format(self.__class__.__name__, message))

class User(JsonMixin, LogMixin):
    def __init__(self, name, age):
        self.name = name
        self.age = age

user = User("张三", 25)
print("JSON: {}".format(user.to_json()))
user.log("用户已创建")


# ============================================================
# 六、架构模式
# ============================================================

print("\n" + "=" * 60)
print("六、架构模式")
print("=" * 60)

# --- 6.1 MVC 模式 ---
print("\n--- 6.1 MVC 模式 ---")

class UserModel:
    """Model - 数据和业务逻辑"""
    users = []

    @classmethod
    def add_user(cls, name, email):
        user = {"id": len(cls.users) + 1, "name": name, "email": email}
        cls.users.append(user)
        return user

    @classmethod
    def get_users(cls):
        return list(cls.users)

class UserView:
    """View - 展示"""
    @staticmethod
    def show_users(users):
        print(" 用户列表:")
        for u in users:
            print(" #{} {} ({})".format(u["id"], u["name"], u["email"]))

    @staticmethod
    def show_message(message):
        print(" [消息] {}".format(message))

class UserController:
    """Controller - 协调 Model 和 View"""
    def __init__(self, model, view):
        self._model = model
        self._view = view

    def add_user(self, name, email):
        user = self._model.add_user(name, email)
        self._view.show_message("添加成功: {}".format(user["name"]))

    def list_users(self):
        users = self._model.get_users()
        self._view.show_users(users)

controller = UserController(UserModel, UserView())
controller.add_user("张三", "zhangsan@test.com")
controller.add_user("李四", "lisi@test.com")
controller.list_users()

# --- 6.2 分层架构 ---
print("\n--- 6.2 分层架构 ---")

"""
分层架构 (Layered Architecture):
┌──────────────────┐
│ Presentation │ 展示层 (Controller/API)
├──────────────────┤
│ Business │ 业务层 (Service)
├──────────────────┤
│ Data Access │ 数据访问层 (Repository/DAO)
├──────────────────┤
│ Data Store │ 数据存储 (Database)
└──────────────────┘

规则:
- 每层只与相邻层通信
- 上层依赖下层，不反过来
"""
print("分层架构: Presentation -> Business -> Data Access -> Data Store")

# --- 6.3 事件驱动架构 ---
print("\n--- 6.3 事件驱动架构 ---")

class EventBus:
    """事件总线"""
    def __init__(self):
        self._handlers = {}

    def subscribe(self, event_type, handler):
        if event_type not in self._handlers:
            self._handlers[event_type] = []
        self._handlers[event_type].append(handler)

    def publish(self, event_type, data):
        if event_type in self._handlers:
            for handler in self._handlers[event_type]:
                handler(data)

# 使用事件总线
bus = EventBus()

def on_order_created(data):
    print(" [库存] 扣减库存: {}".format(data["product"]))

def on_order_created_notify(data):
    print(" [通知] 发送邮件给 {}: 订单 {}".format(data["user"], data["order_id"]))

def on_order_created_accounting(data):
    print(" [财务] 记录收入: {}元".format(data["amount"]))

bus.subscribe("order_created", on_order_created)
bus.subscribe("order_created", on_order_created_notify)
bus.subscribe("order_created", on_order_created_accounting)

print("发布事件: order_created")
bus.publish("order_created", {
    "order_id": "ORD-001",
    "user": "zhangsan@test.com",
    "product": "Python 编程书",
    "amount": 59.9
})

# --- 6.4 微服务架构概念 ---
print("\n--- 6.4 微服务架构概念 ---")

"""
微服务架构 (Microservices):

单体架构:
┌─────────────────────┐
│ 一个大应用 │
│ (所有功能在一起) │
└─────────────────────┘
优点: 简单、部署方便
缺点: 耦合重、扩展难、技术栈受限

微服务架构:
┌──────┐ ┌──────┐ ┌──────┐ ┌──────┐
│ 用户 │ │ 订单 │ │ 支付 │ │ 库存 │
│ 服务 │ │ 服务 │ │ 服务 │ │ 服务 │
└──┬───┘ └──┬───┘ └──┬───┘ └──┬───┘
│ │ │ │
┌──┴────────┴────────┴────────┴──┐
│ API 网关 / 服务注册 │
└─────────────────────────────────┘

特点:
1. 每个服务独立部署
2. 每个服务有自己的数据库
3. 服务间通过 HTTP/gRPC/消息队列通信
4. 技术栈可异构
5. 独立扩展

Python 微服务框架:
- FastAPI (推荐)
- Flask + Connexion
- Nameko
"""
print("微服务架构: 独立部署、独立数据库、HTTP/gRPC通信")

# --- 6.5 六边形架构 (Hexagonal) ---
print("\n--- 6.5 六边形架构 ---")

"""
六边形架构 (Hexagonal / Ports and Adapters):

┌─────────────────────────────┐
│ Application Core │
│ ┌───────────────────────┐ │
│ │ Domain (业务核心) │ │
│ └───────────────────────┘ │
│ Port (接口) │
└─────────────────────────────┘
↑ ↓
┌──┴──┐ ┌──┴──┐
│ 适配器│ │ 适配器│
│ (输入)│ │ (输出)│
└─────┘ └─────┘
HTTP API MySQL
gRPC Redis
CLI Elasticsearch

核心思想: 业务逻辑不依赖外部技术
"""
print("六边形架构: Port(接口) + Adapter(实现)，业务核心与基础设施解耦")


# ============================================================
# 七、项目工程化最佳实践
# ============================================================

print("\n" + "=" * 60)
print("七、项目工程化最佳实践")
print("=" * 60)

# --- 7.1 项目目录结构 ---
print("\n--- 7.1 项目目录结构 ---")

project_structure = """
my_project/
├── src/ # 源代码
│ ├── __init__.py
│ ├── models/ # 数据模型
│ │ ├── __init__.py
│ │ ├── user.py
│ │ └── order.py
│ ├── services/ # 业务逻辑
│ │ ├── __init__.py
│ │ ├── auth.py
│ │ └── payment.py
│ ├── repositories/ # 数据访问
│ │ ├── __init__.py
│ │ ├── user_repo.py
│ │ └── order_repo.py
│ ├── controllers/ # 控制器
│ │ ├── __init__.py
│ │ ├── user_controller.py
│ │ └── order_controller.py
│ ├── utils/ # 工具函数
│ │ ├── __init__.py
│ │ ├── logger.py
│ │ └── validators.py
│ └── config.py # 配置
├── tests/ # 测试
│ ├── __init__.py
│ ├── conftest.py # pytest fixtures
│ ├── test_auth.py
│ └── test_payment.py
├── docs/ # 文档
├── scripts/ # 脚本
├── pyproject.toml # 项目配置
├── requirements.txt # 依赖
├── .gitignore
└── README.md
"""
print(project_structure)

# --- 7.2 依赖注入 ---
print("\n--- 7.2 依赖注入 ---")

class Database:
    """数据库抽象"""
    @abstractmethod
    def query(self, sql):
        pass

class MySQLDatabase(Database):
    """MySQL 实现"""
    def query(self, sql):
        return "MySQL: {}".format(sql)

class SqliteDatabase(Database):
    """SQLite 实现"""
    def query(self, sql):
        return "SQLite: {}".format(sql)

class ServiceContainer:
    """简单的依赖注入容器"""
    def __init__(self):
        self._services = {}
        self._instances = {}

    def register(self, name, factory):
        """注册服务工厂"""
        self._services[name] = factory

    def resolve(self, name):
        """获取服务实例"""
        if name not in self._instances:
            if name in self._services:
                self._instances[name] = self._services[name]()
        return self._instances.get(name)

container = ServiceContainer()
container.register("db", lambda: MySQLDatabase())

db = container.resolve("db")
print("数据库查询: {}".format(db.query("SELECT * FROM users")))

# 切换实现
container.register("db", lambda: SqliteDatabase())
container._instances.clear() # 清除缓存实例
db = container.resolve("db")
print("数据库查询: {}".format(db.query("SELECT * FROM users")))

# --- 7.3 配置管理 ---
print("\n--- 7.3 配置管理 ---")

import json

class Config:
    """配置管理"""
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._config = {
                "DEBUG": False,
                "DATABASE_URL": "sqlite:///app.db",
                "SECRET_KEY": "dev-secret-key",
                "MAX_CONNECTIONS": 10,
            }
        return cls._instance

    def get(self, key, default=None):
        return self._config.get(key, default)

    def set(self, key, value):
        self._config[key] = value

    def all(self):
        return dict(self._config)

    @classmethod
    def from_env(cls):
        """从环境变量加载"""
        import os
        config = cls()
        for key in config._config:
            env_val = os.environ.get(key)
            if env_val is not None:
                config._config[key] = env_val
        return config

config = Config()
print("配置: {}".format(json.dumps(config.all(), ensure_ascii=False)))
config.set("DEBUG", True)
print("DEBUG 已设为: {}".format(config.get("DEBUG")))

# --- 7.4 错误处理架构 ---
print("\n--- 7.4 错误处理架构 ---")

class AppError(Exception):
    """应用错误基类"""
    def __init__(self, code, message, status_code=500):
        self.code = code
        self.message = message
        self.status_code = status_code
        super().__init__(message)

class ValidationError(AppError):
    def __init__(self, message):
        super().__init__("VALIDATION_ERROR", message, 400)

class NotFoundError(AppError):
    def __init__(self, resource):
        super().__init__("NOT_FOUND", "{} 不存在".format(resource), 404)

class AuthError(AppError):
    def __init__(self, message="认证失败"):
        super().__init__("AUTH_ERROR", message, 401)

class BusinessError(AppError):
    def __init__(self, message):
        super().__init__("BUSINESS_ERROR", message, 422)

def handle_error(func):
    """错误处理装饰器"""
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        try:
            return func(*args, **kwargs)
        except AppError as e:
            return {"ok": False, "code": e.code, "message": e.message,
                    "status": e.status_code}
        except Exception as e:
            return {"ok": False, "code": "INTERNAL_ERROR",
                    "message": str(e), "status": 500}
    return wrapper

@handle_error
def get_user(user_id):
    if user_id <= 0:
        raise ValidationError("用户ID必须大于0")
    if user_id > 100:
        raise NotFoundError("用户#{}".format(user_id))
    return {"ok": True, "data": {"id": user_id, "name": "张三"}}

print("正常请求: {}".format(get_user(1)))
print("验证错误: {}".format(get_user(0)))
print("未找到: {}".format(get_user(200)))


# ============================================================
# 八、最佳实践总结
# ============================================================

print("\n" + "=" * 60)
print("八、最佳实践总结")
print("=" * 60)

print("""
设计模式选择指南:
创建对象:
- 固定类型 → 工厂方法
- 多族相关产品 → 抽象工厂
- 复杂对象分步构建 → 建造者
- 需要唯一实例 → 单例
- 需要克隆 → 原型

组合对象:
- 接口不兼容 → 适配器
- 动态增强功能 → 装饰器
- 延迟加载 → 代理
- 简化子系统 → 外观
- 树形结构 → 组合

对象交互:
- 一对多通知 → 观察者
- 算法可替换 → 策略
- 请求/撤销 → 命令
- 算法骨架固定 → 模板方法
- 多级处理 → 责任链

Python 特色:
- 装饰器（@语法）替代很多传统模式
- 上下文管理器（with）管理资源
- 生成器替代迭代器模式
- Mixin 替代多重继承
- 鸭子类型减少接口需求

架构模式选择:
- 小项目 → 单体 MVC
- 中型项目 → 分层架构
- 大型项目 → 微服务
- 核心业务独立 → 六边形架构
- 事件驱动 → 事件总线 + 消息队列

原则:
1. KISS (Keep It Simple, Stupid) - 不过度设计
2. DRY (Don't Repeat Yourself) - 消除重复
3. YAGNI (You Aren't Gonna Need It) - 不提前设计不需要的
4. SOLID - 面向对象设计五大原则
5. 组合优于继承

学习建议:
1. 先学常用的 5 个模式: 工厂、单例、观察者、策略、装饰器
2. 在实际项目中刻意练习
3. 阅读优秀开源项目源码
4. 理解模式背后的思想，而非生搬硬套
""")

print("=" * 60)
print("设计模式与架构完整学习指南 - 全部内容执行完毕！")
print("=" * 60)
