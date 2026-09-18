"""
Python 零基础学习路线总纲
从入门到 AI 应用方向的完整知识体系

学习顺序: 基础语法 → 流程控制 → 数据结构 → 函数 → 文件操作
         → 面向对象 → 异常处理 → 模块包 → 进阶内容 → 方向选学

详细代码示例见: 2.py
基础练习见: 1.py
Web开发示例见: 3.py
"""

# ============================================================
# 一、基础语法
# ============================================================
"""
1.1 变量与数据类型
    - int, float, str, bool, NoneType
    - 动态类型，无需声明
    - 多重赋值: a, b, c = 1, 2, 3
    - 类型转换: int(), float(), str(), bool()

1.2 运算符
    - 算术: +, -, *, /, //, %, **
    - 比较: ==, !=, >, <, >=, <=
    - 逻辑: and, or, not
    - 成员: in, not in
    - 身份: is, is not

1.3 字符串操作
    - 切片: s[0], s[-1], s[0:5], s[::-1]
    - 方法: upper(), lower(), strip(), replace(), split(), join(), find()
    - 格式化: f-string (推荐), format()

1.4 输入与输出
    - input() 获取用户输入（返回字符串）
    - print() 输出，sep/end 参数
    - isdigit() 判断字符串是否全为数字

1.5 注释
    - 单行: #
    - 多行: \"\"\" 或 \'\'\'
    
1.6 变量作用域
    - 局部变量、全局变量
    - global 关键字
"""


# ============================================================
# 二、流程控制
# ============================================================
"""
2.1 条件语句
    - if / elif / else
    - 三元表达式: "及格" if score >= 60 else "不及格"
    - 嵌套条件

2.2 for 循环
    - 遍历列表/字符串
    - range(start, stop, step)
    - enumerate() 获取索引和值
    - zip() 同时遍历多个序列
    - 嵌套循环（九九乘法表）

2.3 while 循环
    - 基本用法
    - while + else

2.4 循环控制
    - break: 跳出整个循环
    - continue: 跳过本次
    - pass: 空操作占位

2.5 match-case (Python 3.10+)
    - 类似 switch-case 的模式匹配
"""

# ============================================================
# 三、数据结构
# ============================================================
"""
3.1 列表 (list) - 有序、可变
    - 增删改查: append, insert, extend, remove, pop
    - 排序: sort(), sorted()
    - 切片: lst[start:stop:step]
    - 列表推导式: [x**2 for x in range(10) if x % 2 == 0]

3.2 元组 (tuple) - 有序、不可变
    - 创建: (1, 2, 3) 或 1, 2, 3
    - 解包: x, y, z = (1, 2, 3)
    - 扩展解包: first, *rest = [1, 2, 3, 4, 5]

3.3 字典 (dict) - 键值对
    - 访问: d["key"], d.get("key", default)
    - 遍历: items(), keys(), values()
- 字典推导式: {x: x**2 for x in range(5)}
    - 合并(Python 3.9+): d1 | d2

3.4 集合 (set) - 无序、不重复
    - 去重: list(set(lst))
    - 运算: 交集 &, 并集 |, 差集 -, 对称差 ^
    - 集合推导式: {x for x in range(10)}

3.5 collections 模块
    - OrderedDict: 有序字典
    - defaultdict: 带默认值的字典
    - Counter: 计数器
    - namedtuple: 命名元组
"""

# ============================================================
# 四、函数
# ============================================================
"""
4.1 函数定义
    - def 关键字
    - 文档字符串 (docstring)
    - return 返回值（可多返回值）

4.2 参数类型
    - 位置参数
    - 默认参数: def f(a, b=2)
    - 关键字参数: f(a=1, b=2)
    - 可变位置参数: *args
    - 可变关键字参数: **kwargs
    - 仅限关键字参数: def f(a, *, key)

4.3 Lambda 表达式
    - 匿名函数: lambda x: x ** 2
    - 配合 map(), filter(), sorted() 使用

4.4 高阶函数
    - 函数作为参数/返回值
    - 闭包: 内层函数引用外层变量
    - map(), filter(), reduce()

4.5 装饰器
    - @decorator 语法糖
    - 计时、日志、缓存等增强功能
    - 带参数的装饰器

4.6 递归
    - 函数调用自身
    - 阶乘、斐波那契
    - lru_cache 缓存优化

4.7 生成器
    - yield 关键字，惰性生成
    - 生成器表达式: (x**2 for x in range(10))
4.8 类型提示 (Type Hints)
    - def add(a: int, b: int) -> int:
    - List[int], Dict[str, int], Optional[str]
"""

# ============================================================
# 五、文件操作与异常处理
# ============================================================
"""
5.1 文件读写
    - open() + with 语句
    - 模式: r(读), w(写), a(追加), b(二进制)
    - read(), readline(), readlines(), write()

5.2 文件路径
    - os.path: join, exists, isfile, isdir
    - pathlib (推荐): Path 对象

5.3 JSON 文件
    - json.dumps() / json.loads()
    - json.dump() / json.load()

5.4 CSV 文件
    - csv.writer / csv.reader
    - csv.DictWriter / csv.DictReader

5.5 异常处理
    - try / except / else / finally
    - 捕获多种异常: except (ValueError, TypeError)
    - 抛出异常: raise
    - 自定义异常: class MyError(Exception)
    - 异常链: raise ... from ...

5.6 上下文管理器
    - __enter__ / __exit__ 协议
    - contextlib.contextmanager 装饰器

5.7 断言
    - assert condition, "错误消息"
"""

# ============================================================
# 六、面向对象编程 (OOP)
# ============================================================
"""
6.1 类与对象
    - class 关键字
    - __init__ 构造函数
    - 实例变量 vs 类变量
    - 实例方法、类方法(@classmethod)、静态方法(@staticmethod)

6.2 封装
    - _protected (约定)
    - __private (名称重整)
    - @property getter/setter

6.3 继承
    - 单继承: class Child(Parent)
    - super() 调用父类方法
    - 多级继承

6.4 多重继承与 MRO
    - 多个父类
    - Method Resolution Order (方法解析顺序)

6.5 多态
    - 同一接口，不同行为
    - 方法重写

6.6 魔术方法
    - __str__, __repr__: 字符串表示
    - __add__, __sub__: 运算符重载
    - __eq__, __lt__: 比较运算
    - __len__, __iter__: 长度与迭代
    - __enter__, __exit__: 上下文管理

6.7 抽象基类 (ABC)
    - from abc import ABC, abstractmethod
    - 强制子类实现抽象方法

6.8 dataclass (Python 3.7+)
    - 自动生成 __init__, __repr__, __eq__
    - @dataclass(frozen=True) 不可变

6.9 枚举
    - from enum import Enum, IntEnum
"""

# ============================================================
# 七、模块与包
# ============================================================
"""
7.1 导入方式
    - import module
    - from module import func
    - import module as alias

7.2 常用标准库
    - math: 数学运算 (sqrt, pi)
- random: 随机数 (randint, choice, shuffle)
    - datetime: 日期时间 (now, strftime, timedelta)
    - calendar: 日历 (isleap 判断闰年)
    - os: 操作系统接口
    - sys: 系统参数
    - json: JSON 处理
    - re: 正则表达式
    - logging: 日志系统
    - functools: reduce, lru_cache, partial
    - itertools: chain, permutations, combinations
    - collections: Counter, defaultdict, namedtuple

7.3 正则表达式 (re)
    - search, match, findall, sub, split
    - 编译: re.compile()

7.4 包结构
    - 包 = 含 __init__.py 的目录
    - from package.module import func

7.5 if __name__ == "__main__"
    - 直接运行 vs 被导入
"""

# ============================================================
# 八、进阶内容
# ============================================================
"""
8.1 迭代器协议
    - __iter__ + __next__
    - iter(), next(), StopIteration

8.2 装饰器进阶
    - 类属性描述符
    - 带参数装饰器

8.3 元类 (Metaclass)
    - type 是所有类的元类
    - 自定义元类控制类创建
    - 单例模式元类

8.4 描述符 (Descriptor)
    - __get__, __set__, __set_name__
    - 类型检查描述符

8.5 多线程
    - threading 模块
    - threading.Lock 线程锁
- queue.Queue 线程安全队列
    - GIL (全局解释器锁) 限制

8.6 asyncio 异步编程
    - async / await
    - asyncio.gather() 并发执行
    - 事件循环

8.7 并发池
    - ThreadPoolExecutor: IO 密集型
    - ProcessPoolExecutor: CPU 密集型

8.8 闭包与 nonlocal
    - 保存函数状态

8.9 函数缓存
    - @lru_cache, @cache

8.10 __slots__ 优化
    - 限制动态属性，节省内存

8.11 常用内置函数
    - enumerate, zip, map, filter, sorted, reversed
    - any, all, sum, min, max, abs, round, pow, divmod

8.12 typing 类型提示进阶
    - TypeVar, Generic: 泛型
    - Protocol: 结构化子类型
    - NewType: 类型别名
    - Callable: 可调用类型
"""

# ============================================================
# 九、工程化与项目规范
# ============================================================
"""
9.1 代码规范
    - PEP 8 规范
    - black 自动格式化
    - flake8 代码检查

9.2 类型注解
    - type hints + mypy 静态检查

9.3 单元测试
    - pytest, unittest
    - 测试覆盖率

9.4 项目结构
    - pyproject.toml 配置
    - 项目目录规范

9.5 版本管理
    - git 工作流
"""

# ============================================================
# 十、数据库操作
# ============================================================
"""
10.1 SQL 基础
    - 增删改查、多表连接、索引优化

10.2 Python 数据库操作
    - SQLite: 内置轻量数据库
    - MySQL: pymysql, mysql-connector
    - ORM: SQLAlchemy, Django ORM
    - 连接池管理
"""

# ============================================================
# 十一、网络编程
# ============================================================
"""
11.1 HTTP 协议
    - 请求/响应、RESTful API

11.2 网络请求库
    - requests: 发送 HTTP 请求
    - urllib: 标准库
    - socket: TCP/UDP 通信
    - WebSocket: 实时通信
"""

# ============================================================
# 十二、Web 框架（选一个深入）
# ============================================================
"""
12.1 Flask（轻量，适合入门）
    - 路由 → 模板渲染(Jinja2) → 表单 → 数据库 → 部署

12.2 FastAPI（现代，高性能）
    - 路由 → Pydantic 校验 → 异步 → 自动API文档 → 部署

12.3 Django（全栈，功能完善）
    - MTV 架构 → ORM → Admin → 模板 → 中间件 → 部署

详细代码示例见: 3.py (Python Web 开发完整学习指南)
"""

# ============================================================
# 十三、数据科学方向
# ============================================================
"""
13.1 numpy: 多维数组、矩阵运算
13.2 pandas: DataFrame、数据清洗、分析
13.3 matplotlib: 折线图、柱状图、散点图
13.4 seaborn: 统计可视化
13.5 数据处理: CSV/Excel、聚合、透视表
"""

# ============================================================
# 十四、爬虫与数据采集
# ============================================================
"""
14.1 requests + BeautifulSoup: 基础爬虫
14.2 lxml / xpath: 高效 HTML 解析
14.3 selenium: 动态页面抓取
14.4 scrapy: 企业级爬虫框架
14.5 反爬策略: 代理IP、UA伪装、验证码
14.6 数据存储: CSV、数据库、JSON
"""

# ============================================================
# 十五、自动化与运维
# ============================================================
"""
15.1 自动化办公: openpyxl(Excel), python-docx(Word), PyPDF2(PDF)
15.2 定时任务: schedule, APScheduler, crontab
15.3 系统运维: subprocess, os, 文件监控
15.4 日志系统: logging 模块
15.5 Docker: 容器化部署
"""

# ============================================================
# 十六、并发与异步编程
# ============================================================
"""
16.1 多线程: threading, GIL 限制
16.2 多进程: multiprocessing, 进程池
16.3 异步 IO: asyncio, async/await
16.4 协程: gevent, 事件循环
16.5 并发 vs 并行: 区别与选择
"""

# ============================================================
# 十七、设计模式与架构
# ============================================================
"""
17.1 设计模式: 单例、工厂、观察者、策略、装饰器
17.2 架构思想: MVC/MTV、分层架构、微服务
17.3 设计原则: SOLID、DRY、KISS
"""

# ============================================================
# 十八、AI / 机器学习方向
# ============================================================
"""
18.1 scikit-learn: 分类、回归、聚类
18.2 数据预处理: 特征工程、数据标准化
18.3 深度学习: PyTorch / TensorFlow
18.4 NLP: 文本分类、情感分析
18.5 大模型应用: LangChain, RAG, Prompt Engineering
"""

# ============================================================
# 十九、AI 应用层开发（知识库/Agent/模型网关）
# ============================================================
"""
19.1 LLM 基础
    - 大语言模型原理: Transformer, Token, 上下文窗口
    - Prompt Engineering: 提示词设计, Few-shot, Chain-of-Thought
    - OpenAI API / 开源模型调用
    - Function Calling

19.2 RAG（检索增强生成）
    - 文档加载 → 分块(Chunking) → 向量化(Embedding)
    - 向量数据库: Chroma, Milvus, FAISS, pgvector
    - 检索策略: 相似度检索, 混合检索, 重排序(Rerank)
    - 框架: LangChain, LlamaIndex

19.3 AI Agent 开发
    - Agent 架构: 规划 → 工具调用 → 记忆
- 框架: LangChain, LangGraph, AutoGen, CrewAI
    - 工具调用: Function Calling, MCP 协议
    - 多 Agent 协作: 角色分工, 消息传递, 任务编排
    - 记忆管理: 短期/长期/向量记忆

19.4 模型网关 / 服务化
    - API 网关: FastAPI, 多模型路由
    - 负载均衡: 轮询, 加权, 最少连接
    - 限流与鉴权: 令牌桶, JWT
    - 流式响应: SSE, WebSocket

19.5 知识工程
    - 知识图谱: 实体抽取, 关系抽取, Neo4j
    - 文档智能: OCR, 版面分析, 表格识别
    - 信息抽取: NER, 事件抽取
"""

# ============================================================
# 学习路线总结
# ============================================================
"""
基础阶段:
  基础语法 → 流程控制 → 数据结构 → 函数 → 文件操作 → 面向对象

进阶阶段:
  异常处理 → 模块包 → 装饰器 → 生成器 → 并发编程 → 元类

工程化阶段:
  代码规范 → 单元测试 → 数据库 → 网络编程 → Web 框架

方向选学:
  ┌────────────┬───────────┬───────────┬──────────────┐
  │ 数据科学   │ 爬虫方向   │ 自动化运维 │ AI 应用开发  │
  │ numpy     │ requests  │ openpyxl  │ LangChain   │
  │ pandas    │ BS4       │ schedule  │ RAG         │
  │ matplotlib│ scrapy    │ Docker    │ Agent       │
  │ sklearn   │ selenium  │ logging   │ 模型网关     │
  └────────────┴───────────┴───────────┴──────────────┘
详细代码示例: 见 2.py
基础练习: 见 1.py
"""

# ============================================================
# 二十、AI 应用工程方向总纲（完整技能体系）
# ============================================================
"""
本章节是 AI 应用工程方向的完整技能/知识点总纲，
涵盖从基础工程能力到 AI 核心技术，再到生产化部署的全栈知识体系。

对应项目中的实际技术方向：
  - 知识库 (RAG)
  - AI Agent (智能体编排)
  - 模型网关 (LLM 服务管理)
  - 灵境/Cowork (多模态对话)
  - easyclaw (文档/知识抽取)
  - knowledge-engineering (知识工程)

技能架构分层:
  基础工程层 → AI 核心层 → 应用方向层 → 生产化层

┌──────────────────────────────────────────────────────────────┐
│                    AI 应用工程技能全景                        │
├──────────────┬──────────────┬───────────────┬────────────────┤
│ 基础工程层   │  AI 核心层    │ 应用方向层    │  生产化层       │
├──────────────┼──────────────┼───────────────┼────────────────┤
│ Python       │ LLM 基础     │ RAG 知识库    │ API 网关        │
│ FastAPI      │ Prompt Eng.  │ AI Agent     │ 负载均衡        │
│ 数据库       │ Function Call│ 模型网关      │ 限流鉴权        │
│ Docker       │ Embedding    │ 知识工程      │ 流式响应        │
│ Kafka        │ 向量数据库    │ 多模态对话    │ 监控告警        │
│ 消息队列      │ LangChain    │ 文档智能      │ CI/CD 部署      │
└──────────────┴──────────────┴───────────────┴────────────────┘

详细知识点如下:
"""

# ============================================================
# 二十(A). 基础工程层
# ============================================================
"""
A1. Python 编程能力
    - Python 3.8+ 语法（3.10+ 特性: match-case, 类型联合 | 语法）
    - OOP 面向对象: 类、继承、魔术方法、dataclass
    - 异步编程: async/await, asyncio 事件循环
    - 类型提示: type hints, Pydantic 数据校验
    - 虚拟环境: venv, poetry, conda

A2. Web 框架（FastAPI 为主）
    - FastAPI 路由、依赖注入、中间件
    - Pydantic 请求/响应模型定义
    - 异步处理: async endpoint
    - 自动 API 文档: Swagger/OpenAPI
    - WebSocket 支持: 流式对话场景
    - 备选: Flask（轻量场景）, Django（全栈场景）

A3. 数据库与存储
    - 关系型: MySQL 8.x, PostgreSQL
    - 缓存: Redis, Memcached
    - 全文搜索: Elasticsearch 7.x
    - 图数据库: Neo4j（知识图谱场景）
    - 对象存储: MinIO / S3
    - ORM: SQLAlchemy, Tortoise ORM

A4. 消息队列与事件驱动
    - Kafka: 生产者/消费者模型, Topic/Partition
    - 消息序列化: JSON, Protobuf
    - 异步任务: Celery, 任务编排
    - 事件驱动架构: 发布/订阅模式
A5. 容器化与部署
    - Docker: 镜像构建, 多阶段构建, Dockerfile
    - Docker Compose: 多服务编排
    - Kubernetes (K8s): Pod, Service, Deployment
    - Nginx 反向代理: 负载均衡, SSL 终止
    - CI/CD: GitLab CI, GitHub Actions
"""

# ============================================================
# 二十(B). AI 核心层
# ============================================================
"""
B1. LLM 大语言模型基础
    - Transformer 架构原理: 自注意力, 编码器-解码器
    - Token 与 Tokenizer: BPE, WordPiece
    - 上下文窗口 (Context Window): Token 长度限制
    - Temperature/Top-P 采样参数: 控制生成多样性
    - 主流模型: GPT-4, Claude, Llama, Qwen, DeepSeek
    - 模型部署: vLLM, Ollama, 本地推理

B2. Prompt Engineering（提示词工程）
    - 基础提示: Zero-shot, One-shot, Few-shot
    - Chain-of-Thought (CoT): 链式推理
    - 角色设定: System Prompt, 角色扮演
    - 结构化输出: JSON Mode, 结构化提示
    - 提示词模板管理: Jinja2 模板, 变量插值
    - 提示词安全: 注入防护, 越狱防御

B3. Function Calling（函数调用）
    - OpenAI Function Calling 规范
    - 工具定义: name, description, parameters (JSON Schema)
    - 调用流程: 模型决策 → 参数生成 → 执行 → 结果回传
    - 多工具选择: 模型自主选择工具
- 并行调用: 多函数同时执行

B4. Embedding（文本向量化）
    - Embedding 模型: text-embedding-ada-002, BGE, M3E
    - 向量维度与语义空间
    - 相似度计算: 余弦相似度, 点积, 欧氏距离
    - 多模态 Embedding: 图文对齐 (CLIP)

B5. 向量数据库
    - 选型对比:
      * Chroma: 轻量, 适合原型
      * Milvus: 分布式, 大规模生产
      * FAISS: Meta 开源, 内存高效
      * pgvector: PostgreSQL 扩展, 事务支持
      * Qdrant: Rust 实现, 高性能
    - 索引算法: HNSW, IVF, PQ
    - 元数据过滤: 结合向量检索与属性筛选

B6. AI 开发框架
    - LangChain: 链式编排, 工具调用, 记忆管理
    - LangGraph: 有状态多 Agent 图编排
    - LlamaIndex: RAG 专用框架, 文档索引
    - Semantic Kernel: 微软出品, 多语言支持
    - Dify: 开源 LLMOps 平台, 可视化编排
"""

# ============================================================
# 二十(C). 应用方向层
# ============================================================
"""
┌──────────────────────────────────────────────────────────────────────┐
│ C1. RAG 知识库系统                                                    │
│----------------------------------------------------------------------│
│                                                                      │
│ C1.1 文档处理管线                                                     │
│   - 文档加载: PDF, Word, Excel, HTML, Markdown                       │
│   - 解析工具: PyMuPDF, python-docx, Unstructured                     │
│   - 分块策略 (Chunking):                                              │
│     * 固定大小分块: 按字符/Token数                                    │
│     * 语义分块: 按段落/标题/句子边界                                   │
│     * 递归分块: 层次化分割                                            │
│     * 重叠分块: 保留上下文连续性                                       │
│   - 元数据提取: 标题, 页码, 作者, 时间                                │
│                                                                      │
│ C1.2 向量化与索引                                                     │
│   - Embedding 生成: 批量调用, 速率控制                                │
│   - 向量存储与索引构建                                                 │
│   - 增量更新: 新文档追加入库                                          │
│                                                                      │
│ C1.3 检索策略                                                          │
│   - 稠密检索 (Dense): 向量相似度                                      │
│   - 稀疏检索 (Sparse): BM25 关键词匹配                                │
│   - 混合检索 (Hybrid): 稠密 + 稀疏融合                                │
│   - 重排序 (Rerank): Cross-Encoder 精排                               │
│     * 模型: bge-reranker, cohere-rerank                              │
│   - 多路召回: 多策略并行, 分数融合                                    │
│                                                                      │
│ C1.4 生成与引用                                                        │
│   - 上下文组装: 检索结果 + 用户问题 → Prompt                         │
│   - 引用标注: 标注来源文档和段落                                       │
│   - 幻觉控制: 限制回答范围, "不知道"兜底                             │
│                                                                      │
│ C1.5 高级 RAG 技术                                                     │
│   - 查询改写: Query Rewrite, Sub-Query 分解                          │
│   - 查询扩展: Query Expansion, 同义词扩展                             │
│   - HyDE: 假设性文档生成 → 向量检索                                   │
│   - Self-RAG: 模型自主决策是否检索                                    │
│   - 多模态 RAG: 图表理解, 表格检索                                     │
│   - Graph RAG: 知识图谱增强检索                                       │
│                                                                      │
│ C1.6 评估与优化                                                        │
│   - 检索评估: Recall@K, MRR, NDCG                                    │
│   - 生成评估: 忠实度, 相关性, 完整性                                  │
│   - 框架: RAGAS, TruLens                                              │
└──────────────────────────────────────────────────────────────────────┘

┌──────────────────────────────────────────────────────────────────────┐
│ C2. AI Agent 智能体系统                                                │
│----------------------------------------------------------------------│
│                                                                      │
│ C2.1 Agent 核心架构                                                    │
│   - 规划 (Planning): 任务分解, 推理链, 反思                          │
│   - 工具调用 (Tool Use): 函数选择, 参数生成, 执行                     │
│   - 记忆 (Memory): 短期对话记忆 + 长期向量记忆                       │
│   - 行动循环: ReAct (Reason + Act) 循环                              │
│     * Observe → Think → Act → Observe ...                           │
│                                                                      │
│ C2.2 Agent 框架                                                        │
│   - LangGraph: 有状态图编排, 条件分支, 循环控制                       │
│   - AutoGen: 微软多 Agent 对话框架                                    │
│   - CrewAI: 角色化多 Agent 协作                                       │
│   - OpenAI Swarm: 轻量级 Agent 交接机制                               │
│   - 自研框架: 基于状态机实现                                          │
│                                                                      │
│ C2.3 工具集成                                                          │
│   - 工具注册: 标准化工具定义 (JSON Schema)                            │
│   - 工具类型:                                                         │
│     * 信息查询: 数据库查询, API 调用, 搜索引擎                        │
│     * 文件操作: 读写文件, 代码执行                                     │
│     * 业务操作: 发邮件, 创建任务, 调用内部系统                        │
│   - MCP 协议 (Model Context Protocol):                               │
│     * 标准化模型-工具通信协议                                          │
│     * 工具服务器 + 客户端架构                                         │
│                                                                      │
│ C2.4 多 Agent 协作                                                     │
│   - 角色分工: 规划者, 执行者, 审查者, 汇报者                         │
│   - 消息传递: Agent 间通信机制                                        │
│   - 任务编排: DAG 有向无环图, 并行/串行控制                           │
│   - 冲突解决: 投票机制, 仲裁 Agent                                    │
│                                                                      │
│ C2.5 记忆系统                                                          │
│   - 短期记忆: 对话历史窗口, Token 预算管理                            │
│   - 长期记忆: 向量存储, 摘要压缩, 关键事实提取                        │
│   - 工作记忆: 当前任务上下文, 中间结果                                │
│   - 记忆策略: LRU 淘汰, 重要性评分, 时间衰减                          │
│                                                                      │
│ C2.6 Agent 评估与调试                                                   │
│   - 轨迹追踪: 记录每步 Think/Act/Observation                         │
│   - 成功率评估: 端到端任务完成率                                      │
│   - LangSmith / LangFuse: 追踪与可观测性                             │
└──────────────────────────────────────────────────────────────────────┘

┌──────────────────────────────────────────────────────────────────────┐
│ C3. 模型网关 / LLM 服务管理                                            │
│----------------------------------------------------------------------│
│                                                                      │
│ C3.1 API 网关                                                         │
│   - FastAPI 实现统一入口                                              │
│   - 多模型路由: 按任务类型/成本/延迟选择模型                          │
│   - 兼容层: OpenAI API 格式兼容, 适配多厂商模型                       │
│   - API 版本管理                                                      │
│                                                                      │
│ C3.2 负载均衡                                                         │
│   - 策略: 轮询, 加权轮询, 最少连接, 延迟优先                          │
│   - 健康检查: 模型可用性探测                                          │
│   - 故障转移: 主备切换, 自动重试                                      │
│                                                                      │
│ C3.3 限流与鉴权                                                        │
│   - 限流算法: 令牌桶 (Token Bucket), 滑动窗口                        │
│   - 鉴权: JWT Token, API Key, OAuth 2.0                              │
│   - 租户隔离: 多租户配额管理                                          │
│   - 用量统计: Token 消耗计费                                          │
│                                                                      │
│ C3.4 流式响应                                                         │
│   - SSE (Server-Sent Events): 流式文本生成                           │
│   - WebSocket: 双向实时通信                                           │
│   - 背压控制: 客户端消费速度匹配                                      │
│   - 超时处理: 空闲断开, 心跳保活                                      │
│                                                                      │
│ C3.5 模型管理                                                          │
│   - 模型注册: 统一注册多厂商模型                                      │
│   - Prompt 模板管理: 版本化, A/B 测试                                 │
│   - 模型评估: 延迟, 质量, 成本三维评估                                │
│   - 灰度发布: 按比例切换新模型                                        │
└──────────────────────────────────────────────────────────────────────┘

┌──────────────────────────────────────────────────────────────────────┐
│ C4. 多模态对话系统 (灵境/Cowork)                                       │
│----------------------------------------------------------------------│
│                                                                      │
│ C4.1 流式输出                                                         │
│   - 打字机效果: 逐 Token 推送                                        │
│   - SSE 实现: Content-Type: text/event-stream                        │
│   - 前端消费: EventSource API, ReadableStream                        │
│   - Markdown 实时渲染: 流式内容增量解析                              │
│                                                                      │
│ C4.2 上下文管理                                                        │
│   - 会话历史: 多轮对话上下文维护                                      │
│   - Token 预算: 长对话截断与摘要                                      │
│   - 上下文压缩: 滚动窗口, 中间摘要                                    │
│                                                                      │
│ C4.3 多 Agent 对话编排                                                │
│   - 角色路由: 意图识别 → 路由到对应 Agent                            │
│   - 协作对话: 多 Agent 轮流发言                                       │
│   - 交接机制: Agent 间上下文传递                                       │
│                                                                      │
│ C4.4 多模态交互                                                        │
│   - 图片输入: Vision-Language Model (GPT-4V, Qwen-VL)               │
│   - 文件上传: PDF/Word/Excel 理解                                     │
│   - 语音输入/输出: STT (语音转文字), TTS (文字转语音)                │
└──────────────────────────────────────────────────────────────────────┘

┌──────────────────────────────────────────────────────────────────────┐
│ C5. 知识工程                                                           │
│----------------------------------------------------------------------│
│                                                                      │
│ C5.1 知识图谱                                                         │
│   - 图谱构建: 本体设计, Schema 定义                                   │
│   - 实体抽取 (NER): 人名/机构/地点/专业术语                           │
│   - 关系抽取: 实体间关系 (属于/位于/投资)                             │
│   - 图谱存储: Neo4j, Cypher 查询语言                                  │
│   - 图谱推理: 规则推理, 路径搜索                                      │
│   - LLM 增强知识图谱: 自动实体/关系抽取                               │
│                                                                      │
│ C5.2 文档智能 (easyclaw)                                               │
│   - OCR 识别: PaddleOCR, Tesseract, 云端 OCR                         │
│   - 版面分析: 文档区域分割 (标题/正文/表格/图片)                      │
│   - 表格识别: 表格结构化提取 (camelot, tabula)                        │
│   - 公式识别: LaTeX 公式提取                                          │
│   - 文档结构化: 层级标题树, 目录还原                                  │
│                                                                      │
│ C5.3 信息抽取                                                          │
│   - 命名实体识别 (NER): 序列标注, BIO/BIOES                          │
│   - 事件抽取: 触发词, 事件参数, 事件类型                              │
│   - 关系三元组: (主语, 谓语, 宾语)                                    │
│   - LLM 信息抽取: 利用大模型 Zero-shot/Few-shot 抽取                  │
└──────────────────────────────────────────────────────────────────────┘
"""

# ============================================================
# 二十(D). 生产化层
# ============================================================
"""
D1. 可观测性
    - 链路追踪: OpenTelemetry, LangSmith, LangFuse
    - 指标监控: Prometheus + Grafana
      * QPS, 延迟 P50/P95/P99
      * Token 消耗, 成本统计
      * 检索命中率, Agent 成功率
    - 日志收集: ELK Stack (Elasticsearch + Logstash + Kibana)
    - 告警: 异常检测, 降级通知

D2. 评估与测试
    - 评估框架: RAGAS (RAG 评估), DeepEval
    - 评估指标:
      * RAG: 上下文精确率/召回率, 忠实度, 答案相关性
      * Agent: 任务成功率, 平均步数, 工具选择准确率
      * 生成: BLEU, ROUGE, BERTScore (传统指标)
    - LLM-as-Judge: 用大模型评估大模型输出
    - 人工评估: 标注平台, 评分标准设计
    - 回归测试: Prompt 变更后的质量回归

D3. 安全与合规
    - Prompt 注入防护: 输入过滤, 系统提示加固
    - 敏感信息脱敏: PII 检测与过滤
    - 内容安全: 输出内容审核 (涉黄/涉政/暴力)
    - 数据隔离: 租户数据隔离, 向量库权限控制
    - 模型版权: 开源模型 License 合规
    - 审计日志: 完整调用链记录

D4. 性能优化
    - 推理加速: vLLM, TensorRT-LLM, 模型量化 (GPTQ/AWQ)
    - 缓存策略:
      * 语义缓存: 相似问题命中缓存
      * Embedding 缓存: 向量预计算
      * Prompt 缓存: 前缀缓存 (Prompt Caching)
    - 批处理: 多请求合并推理
    - 连接池: 数据库/向量库连接复用

D5. 部署架构
    - 单机部署: Docker Compose (开发/测试)
- 集群部署: K8s + Helm (生产)
    - 微服务拆分:
      * 网关服务, RAG 服务, Agent 服务, 向量服务
      * 服务间通信: gRPC / REST
      - 服务发现: Nacos, Consul
    - 弹性伸缩: HPA (水平自动扩容), GPU 资源调度

D6. LLMOps（大模型运维）
    - 模型版本管理: 模型注册表, 版本回滚
    - Prompt 版本管理: 模板版本化, 灰度发布
    - 数据管线: 文档更新 → 重新向量化 → 索引刷新
    - A/B 测试: 对比不同模型/Prompt 的效果
    - 成本优化: 模型选择策略, Token 预算控制
    - Dify / LangFlow: 可视化 LLM 应用编排平台
"""

# ============================================================
# 二十(E). AI 应用工程学习路线
# ============================================================
"""
阶段一: 基础工程能力 (4-6周)
  Python 进阶 → FastAPI → Docker → MySQL/Redis → Kafka

阶段二: LLM 核心理解 (2-3周)
  大模型原理 → Prompt Engineering → API 调用 → Function Calling

阶段三: RAG 知识库开发 (4-6周)
  文档处理 → Embedding → 向量数据库 → 检索策略 → 生成与引用 → 评估优化
  (这是最实用、最快落地的 AI 应用方向)

阶段四: Agent 智能体开发 (4-6周)
  ReAct 模式 → LangChain 工具调用 → LangGraph 状态图 → 多 Agent 协作

阶段五: 模型网关与服务化 (2-3周)
  API 网关 → 多模型路由 → 限流鉴权 → 流式响应

阶段六: 知识工程 (3-4周)
  知识图谱 → 文档智能 → 信息抽取

阶段七: 生产化部署 (持续)
  监控告警 → 评估测试 → 安全合规 → 性能优化 → LLMOps
推荐学习顺序（按优先级）:
  1. Python + FastAPI           ← 工程基础，必须扎实
  2. LLM API + Prompt Eng.      ← 理解 AI 核心，快速上手
  3. RAG 知识库                  ← 最实用方向，快速落地
  4. Agent 开发                  ← 进阶能力，核心竞争力
  5. 模型网关                    ← 工程化能力
  6. 知识工程                    ← 专业纵深
  7. 生产化部署                  ← 持续优化


核心工具/框架清单:
  ┌──────────────┬──────────────────────────────────────┐
  │ 分类         │ 工具/框架                             │
  ├──────────────┼──────────────────────────────────────┤
  │ Web 框架     │ FastAPI, Flask                        │
  │ LLM 调用     │ openai, anthropic SDK                │
  │ AI 框架      │ LangChain, LangGraph, LlamaIndex      │
  │ 向量数据库   │ Chroma, Milvus, FAISS, pgvector        │
  │ Embedding   │ sentence-transformers, OpenAI Embedding│
  │ 文档处理     │ PyMuPDF, Unstructured, python-docx     │
  │ OCR          │ PaddleOCR, Tesseract                   │
  │ 图数据库     │ Neo4j                                 │
  │ 消息队列     │ Kafka                                 │
  │ 容器化       │ Docker, Docker Compose, K8s           │
  │ 监控         │ Prometheus, Grafana, OpenTelemetry     │
  │ 评估         │ RAGAS, DeepEval, LangSmith            │
  │ LLMOps 平台  │ Dify, LangFlow                        │
  │ 模型部署     │ vLLM, Ollama                          │
  └──────────────┴──────────────────────────────────────┘
"""
