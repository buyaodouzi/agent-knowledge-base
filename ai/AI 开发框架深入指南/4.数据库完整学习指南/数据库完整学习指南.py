# -*- coding: utf-8 -*-
"""
数据库操作完整学习指南
从 SQL 基础到 ORM、缓存、搜索引擎的系统示例和详细说明

对应总纲(0.py) 第十章: 数据库操作 + 二十(A3): 数据库与存储

目录:
一、SQL 基础
二、SQLite - Python 内置数据库
三、MySQL - pymysql 连接
四、SQLAlchemy ORM
五、Redis 缓存
六、Elasticsearch 全文搜索
七、Neo4j 图数据库
八、MinIO / S3 对象存储
九、连接池管理
十、数据库迁移与最佳实践

兼容性说明:
- 目标 Python 版本: 3.6.8
- 不使用 match-case, walrus operator, dict 合并 | 等高版本语法
- 第三方库以模拟/教学示例为主
- 安装依赖: pip install pymysql redis elasticsearch
"""

# ============================================================
# 一、SQL 基础
# ============================================================

# --- 1.1 SQL 概述 ---
"""
SQL (Structured Query Language) 结构化查询语言

四大分类:
DDL (Data Definition Language) - 数据定义
CREATE, ALTER, DROP, TRUNCATE

DML (Data Manipulation Language) - 数据操作
INSERT, UPDATE, DELETE

DQL (Data Query Language) - 数据查询
SELECT

DCL (Data Control Language) - 数据控制
GRANT, REVOKE, COMMIT, ROLLBACK

常见数据库:
关系型: MySQL, PostgreSQL, SQLite, Oracle, SQL Server
键值型: Redis, Memcached
文档型: MongoDB, CouchDB
搜索型: Elasticsearch
图 型: Neo4j
列式型: ClickHouse, HBase
时序型: InfluxDB, TDengine
"""

# --- 1.2 DDL 数据定义 ---
DDL_EXAMPLES = """
-- 创建数据库
CREATE DATABASE IF NOT EXISTS mydb
DEFAULT CHARACTER SET utf8mb4
DEFAULT COLLATE utf8mb4_unicode_ci;

-- 创建表
CREATE TABLE IF NOT EXISTS users (
id INT AUTO_INCREMENT PRIMARY KEY,
username VARCHAR(50) NOT NULL UNIQUE,
email VARCHAR(100) NOT NULL UNIQUE,
age INT DEFAULT 0,
status TINYINT DEFAULT 1 COMMENT '1=active, 0=disabled',
created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- 修改表
ALTER TABLE users ADD COLUMN phone VARCHAR(20) AFTER email;
ALTER TABLE users MODIFY COLUMN age SMALLINT;
ALTER TABLE users DROP COLUMN phone;

-- 创建索引
CREATE INDEX idx_username ON users(username);
CREATE UNIQUE INDEX idx_email ON users(email);

-- 删除表
DROP TABLE IF EXISTS users;

-- 清空表（保留结构，重置自增）
TRUNCATE TABLE users;
"""
print("--- DDL 示例 ---")
print(DDL_EXAMPLES[:120] + "...")

# --- 1.3 DML 数据操作 ---
DML_EXAMPLES = """
-- INSERT 插入
INSERT INTO users (username, email, age) VALUES ('alice', 'alice@example.com', 25);
INSERT INTO users (username, email, age) VALUES
('bob', 'bob@example.com', 30),
('charlie', 'charlie@example.com', 35);

-- UPDATE 更新
UPDATE users SET age = 26 WHERE username = 'alice';
UPDATE users SET status = 0 WHERE age > 80;

-- DELETE 删除
DELETE FROM users WHERE status = 0;
DELETE FROM users WHERE id = 1;
"""
print("\n--- DML 示例 ---")
print(DML_EXAMPLES[:120] + "...")

# --- 1.4 DQL 数据查询 ---
DQL_EXAMPLES = """
-- 基础查询
SELECT * FROM users;
SELECT id, username, email FROM users;
SELECT id, username FROM users WHERE age >= 25;

-- 排序、分页
SELECT * FROM users ORDER BY age DESC LIMIT 10 OFFSET 0;

-- 聚合
SELECT COUNT(*) AS total FROM users;
SELECT status, COUNT(*) AS cnt FROM users GROUP BY status;
SELECT MAX(age), MIN(age), AVG(age), SUM(age) FROM users;

-- JOIN 多表连接
SELECT u.username, o.order_id, o.amount
FROM users u
INNER JOIN orders o ON u.id = o.user_id
WHERE u.status = 1
ORDER BY o.amount DESC;

-- 子查询
SELECT username FROM users
WHERE id IN (SELECT user_id FROM orders WHERE amount > 1000);

-- EXISTS
SELECT username FROM users u
WHERE EXISTS (SELECT 1 FROM orders o WHERE o.user_id = u.id);

-- UNION
SELECT username FROM users WHERE status = 1
UNION
SELECT username FROM users WHERE age < 30;

-- CASE 条件表达式
SELECT
username,
CASE
WHEN age < 18 THEN 'minor'
WHEN age < 60 THEN 'adult'
ELSE 'senior'
END AS age_group
FROM users;
"""
print("\n--- DQL 示例 ---")
print(DQL_EXAMPLES[:120] + "...")

# --- 1.5 SQL 关键字速查 ---
SQL_KEYWORDS = {
    "SELECT": "查询数据",
    "FROM": "指定表",
    "WHERE": "过滤条件",
    "ORDER BY": "排序",
    "GROUP BY": "分组",
    "HAVING": "分组后过滤",
    "LIMIT": "限制行数",
    "OFFSET": "偏移量",
    "JOIN": "连接表 (INNER/LEFT/RIGHT/FULL)",
    "ON": "连接条件",
    "UNION": "合并结果集",
    "INSERT INTO": "插入数据",
    "VALUES": "插入值",
    "UPDATE": "更新数据",
    "SET": "设置新值",
    "DELETE FROM": "删除数据",
    "CREATE TABLE": "建表",
    "ALTER TABLE": "修改表",
    "DROP TABLE": "删表",
    "CREATE INDEX": "建索引",
    "PRIMARY KEY": "主键",
    "FOREIGN KEY": "外键",
    "UNIQUE": "唯一约束",
    "NOT NULL": "非空约束",
    "DEFAULT": "默认值",
    "AUTO_INCREMENT": "自增",
    "DISTINCT": "去重",
    "AS": "别名",
    "LIKE": "模糊匹配",
    "IN": "范围匹配",
    "BETWEEN": "范围查询",
    "IS NULL": "空值判断",
    "CASE WHEN": "条件表达式",
    "COMMIT": "提交事务",
    "ROLLBACK": "回滚事务",
    }
print("\n--- SQL 关键字 (共{}个) ---".format(len(SQL_KEYWORDS)))


# ============================================================
# 二、SQLite - Python 内置数据库
# ============================================================

# --- 2.1 SQLite 概述 ---
"""
SQLite 是 Python 标准库自带的轻量级文件数据库

特点:
- 无需安装，无需服务器
- 整个数据库存储在单个文件中
- 支持 SQL 语法
- 适合: 小型应用、原型开发、测试、本地工具
- 不适合: 高并发、大规模数据

使用模块: sqlite3 (Python 内置)
"""

import sqlite3
import os

# --- 2.2 创建数据库和表 ---
# 使用内存数据库（:memory:），也可指定文件路径如 "test.db"
conn = sqlite3.connect(":memory:")
conn.row_factory = sqlite3.Row # 使查询结果支持列名访问

cursor = conn.cursor()

# 创建表
cursor.executescript("""
CREATE TABLE IF NOT EXISTS users (
id INTEGER PRIMARY KEY AUTOINCREMENT,
username TEXT NOT NULL UNIQUE,
email TEXT NOT NULL,
age INTEGER DEFAULT 0,
created_at TEXT DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS posts (
id INTEGER PRIMARY KEY AUTOINCREMENT,
user_id INTEGER NOT NULL,
title TEXT NOT NULL,
content TEXT,
views INTEGER DEFAULT 0,
created_at TEXT DEFAULT CURRENT_TIMESTAMP,
FOREIGN KEY (user_id) REFERENCES users(id)
);

CREATE INDEX IF NOT EXISTS idx_posts_user_id ON posts(user_id);
""")
conn.commit()

print("\n--- SQLite 建表完成 ---")

# --- 2.3 插入数据 ---
# 单条插入
cursor.execute(
    "INSERT INTO users (username, email, age) VALUES (?, ?, ?)",
    ("alice", "alice@example.com", 25)
    )

# 多条批量插入
cursor.executemany(
    "INSERT INTO users (username, email, age) VALUES (?, ?, ?)",
    [
    ("bob", "bob@example.com", 30),
    ("charlie", "charlie@example.com", 35),
    ("diana", "diana@example.com", 28),
    ]
    )
conn.commit()

# 获取自增ID
print("alice 的 ID:", cursor.lastrowid)

# --- 2.4 查询数据 ---
print("\n--- 查询所有用户 ---")
cursor.execute("SELECT id, username, email, age FROM users ORDER BY id")
for row in cursor.fetchall():
    print(" id={} username={} email={} age={}".format(
        row["id"], row["username"], row["email"], row["age"]))

# 条件查询
print("\n--- 查询年龄>=30 ---")
cursor.execute("SELECT username, age FROM users WHERE age >= ? ORDER BY age DESC", (30,))
for row in cursor.fetchall():
    print(" {} ({}岁)".format(row["username"], row["age"]))

# 聚合查询
print("\n--- 统计 ---")
cursor.execute("SELECT COUNT(*) as total, AVG(age) as avg_age FROM users")
row = cursor.fetchone()
print(" 总数: {}, 平均年龄: {:.1f}".format(row["total"], row["avg_age"]))

# --- 2.5 插入帖子并 JOIN 查询 ---
cursor.executemany(
    "INSERT INTO posts (user_id, title, content, views) VALUES (?, ?, ?, ?)",
    [
    (1, "Python入门", "学习Python基础语法...", 100),
    (2, "数据库设计", "数据库三范式详解...", 200),
    (1, "Web开发", "Flask框架教程...", 150),
    (3, "AI Agent", "LangChain实践...", 300),
    ]
    )
conn.commit()

print("\n--- JOIN 查询 ---")
cursor.execute("""
SELECT u.username, p.title, p.views
FROM users u
INNER JOIN posts p ON u.id = p.user_id
ORDER BY p.views DESC
""")
for row in cursor.fetchall():
    print(" @{:<10} {} ({} views)".format(row["username"], row["title"], row["views"]))

# --- 2.6 更新和删除 ---
cursor.execute("UPDATE posts SET views = views + 50 WHERE title = ?", ("Python入门",))
conn.commit()
print("\n--- 更新后 ---")
cursor.execute("SELECT title, views FROM posts WHERE title = ?", ("Python入门",))
row = cursor.fetchone()
print(" {} ({} views)".format(row["title"], row["views"]))

cursor.execute("DELETE FROM posts WHERE views < ?", (100,))
conn.commit()
print("删除 views<100 的帖子，剩余:", cursor.execute("SELECT COUNT(*) FROM posts").fetchone()[0])

# --- 2.7 事务处理 ---
"""
SQLite 默认每条 SQL 自动提交
使用 conn.commit() 和 conn.rollback() 控制事务
"""
try:
    cursor.execute("INSERT INTO posts (user_id, title) VALUES (?, ?)", (999, "无效用户"))
    conn.commit()
except sqlite3.IntegrityError as e:
    conn.rollback()
    print("\n--- 事务回滚 ---")
    print(" 外键约束失败:", e)

# --- 2.8 上下文管理器 ---
"""
推荐使用 with 语句自动管理事务
"""
print("\n--- 上下文管理器 ---")
with conn:
    conn.execute("INSERT INTO users (username, email, age) VALUES (?, ?, ?)",
        ("eve", "eve@example.com", 22))

cursor.execute("SELECT username FROM users WHERE username = ?", ("eve",))
print(" 插入成功:", cursor.fetchone() is not None)

# --- 2.9 封装数据库操作类 ---
class SQLiteDB(object):
    """SQLite 数据库操作封装"""

    def __init__(self, db_path=":memory:"):
        self.conn = sqlite3.connect(db_path)
        self.conn.row_factory = sqlite3.Row
        self.cursor = self.conn.cursor()

    def execute(self, sql, params=None):
        """执行单条 SQL"""
        self.cursor.execute(sql, params or ())
        self.conn.commit()
        return self.cursor

    def query(self, sql, params=None):
        """查询返回字典列表"""
        self.cursor.execute(sql, params or ())
        rows = self.cursor.fetchall()
        return [dict(row) for row in rows]

    def query_one(self, sql, params=None):
        """查询单条"""
        self.cursor.execute(sql, params or ())
        row = self.cursor.fetchone()
        return dict(row) if row else None

    def executemany(self, sql, params_list):
        """批量执行"""
        self.cursor.executemany(sql, params_list)
        self.conn.commit()
        return self.cursor.rowcount

    def close(self):
        self.conn.close()

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        if exc_type:
            self.conn.rollback()
        else:
            self.conn.commit()
            self.conn.close()
        return False

# 使用封装类
print("\n--- SQLiteDB 封装 ---")
with SQLiteDB(":memory:") as db:
    db.execute("""
CREATE TABLE products (
id INTEGER PRIMARY KEY AUTOINCREMENT,
name TEXT NOT NULL,
price REAL NOT NULL,
stock INTEGER DEFAULT 0
)
""")
    db.executemany(
        "INSERT INTO products (name, price, stock) VALUES (?, ?, ?)",
        [("手机", 2999.0, 50), ("电脑", 5999.0, 30), ("耳机", 299.0, 100)]
        )
    products = db.query("SELECT * FROM products WHERE price > ? ORDER BY price", (500,))
    for p in products:
        print(" {} - {}元 (库存{})".format(p["name"], p["price"], p["stock"]))

conn.close()


# ============================================================
# 三、MySQL - pymysql 连接
# ============================================================

# --- 3.1 MySQL 概述 ---
"""
MySQL 是最流行的关系型数据库

Python 连接 MySQL 的方式:
- pymysql: 纯 Python 实现，最常用
- mysql-connector: MySQL 官方驱动
- mysqlclient: C 扩展，性能更好
- SQLAlchemy: ORM 方式（后续章节）

安装: pip install pymysql

连接参数:
host: 主机地址
port: 端口（默认 3306）
user: 用户名
password: 密码
database: 数据库名
charset: 字符集（推荐 utf8mb4）
"""

# --- 3.2 MySQL 连接模拟 ---
"""
# 实际使用 pymysql 的代码（需要安装和真实 MySQL）:

import pymysql

conn = pymysql.connect(
host='localhost',
port=3306,
user='root',
password='your_password',
database='mydb',
charset='utf8mb4',
cursorclass=pymysql.cursors.DictCursor
)

cursor = conn.cursor()

# 建表
cursor.execute('''
CREATE TABLE IF NOT EXISTS users (
id INT AUTO_INCREMENT PRIMARY KEY,
username VARCHAR(50) NOT NULL UNIQUE,
email VARCHAR(100) NOT NULL,
age INT DEFAULT 0,
created_at DATETIME DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
''')

# 插入（参数化防注入）
cursor.execute(
"INSERT INTO users (username, email, age) VALUES (%s, %s, %s)",
('alice', 'alice@example.com', 25)
)
conn.commit()
print("插入ID:", cursor.lastrowid)

# 批量插入
cursor.executemany(
"INSERT INTO users (username, email, age) VALUES (%s, %s, %s)",
[('bob', 'bob@example.com', 30),
('charlie', 'charlie@example.com', 35)]
)
conn.commit()

# 查询
cursor.execute("SELECT id, username, email FROM users WHERE age >= %s", (30))
rows = cursor.fetchall()
for row in rows:
print(row)

# 更新
cursor.execute("UPDATE users SET age = %s WHERE username = %s", (26, 'alice'))
conn.commit()

# 删除
cursor.execute("DELETE FROM users WHERE id = %s", (1,))
conn.commit()

conn.close()
"""
print("\n--- MySQL 连接示例（代码注释模式）---")
print("实际使用需安装 pymysql 并配置真实 MySQL 连接")


# --- 3.3 SQL 注入防护 ---
"""
SQL 注入是常见安全漏洞，必须使用参数化查询

危险写法（字符串拼接，容易被注入）:
cursor.execute("SELECT * FROM users WHERE username = '%s'" % username)
cursor.execute("SELECT * FROM users WHERE username = '{}'".format(username))

如果输入 username = "admin' OR '1'='1"
SQL 变成: SELECT * FROM users WHERE username = 'admin' OR '1'='1'
会返回所有用户数据！

安全写法（参数化查询）:
cursor.execute("SELECT * FROM users WHERE username = %s", (username,))
cursor.execute("SELECT * FROM users WHERE username = ?", (username,))
"""

# 模拟 SQL 注入演示
print("\n--- SQL 注入防护 ---")
dangerous_input = "admin' OR '1'='1"

dangerous_sql = "SELECT * FROM users WHERE username = '{}'".format(dangerous_input)
print("危险 SQL:", dangerous_sql)
print(" -> 会返回所有数据！")

safe_sql = "SELECT * FROM users WHERE username = ?"
print("安全 SQL:", safe_sql)
print(" 参数:", (dangerous_input,))
print(" -> 参数会被安全转义")


# ============================================================
# 四、SQLAlchemy ORM
# ============================================================

# --- 4.1 ORM 概念 ---
"""
ORM (Object-Relational Mapping) 对象关系映射

将数据库表映射为 Python 类:
表 users -> class User
列 name -> 属性 name
行数据 -> 实例 User()

优势:
- 用 Python 对象操作数据库，不写 SQL
- 自动参数化，防 SQL 注入
- 支持多种数据库，切换方便
- 代码可读性高

劣势:
- 性能略低于原生 SQL
- 复杂查询 ORM 写法更繁琐
- 有学习曲线

SQLAlchemy 是 Python 最流行的 ORM 框架
安装: pip install sqlalchemy
"""

# --- 4.2 SQLAlchemy 核心组件模拟 ---
"""
SQLAlchemy 两种模式:

1. Core 模式 (类似原生 SQL):
from sqlalchemy import create_engine, MetaData, Table, Column, Integer, String
engine = create_engine('sqlite:///mydb.db')
metadata = MetaData()
users = Table('users', metadata,
Column('id', Integer, primary_key=True),
Column('name', String(50), nullable=False),
)
metadata.create_all(engine)

2. ORM 模式 (面向对象):
from sqlalchemy.orm import declarative_base, sessionmaker
Base = declarative_base()

class User(Base):
__tablename__ = 'users'
id = Column(Integer, primary_key=True)
name = Column(String(50))

engine = create_engine('sqlite:///mydb.db')
Base.metadata.create_all(engine)
Session = sessionmaker(bind=engine)
session = Session()

# CRUD 操作
user = User(name='alice')
session.add(user)
session.commit()

users = session.query(User).filter(User.name.like('a%')).all()
"""

# --- 4.3 简易 ORM 模拟 ---
class Field(object):
    """字段定义"""
    def __init__(self, field_type, primary_key=False, nullable=True, default=None):
        self.field_type = field_type
        self.primary_key = primary_key
        self.nullable = nullable
        self.default = default
        self.name = None

    def __set_name__(self, owner, name):
        self.name = name

    def __get__(self, obj, objtype=None):
        if obj is None:
            return self
            return obj.__dict__.get(self.name)

    def __set__(self, obj, value):
        obj.__dict__[self.name] = value


class Integer(Field):
    def __init__(self, **kwargs):
        super(Integer, self).__init__('INTEGER', **kwargs)


class String(Field):
    def __init__(self, length=255, **kwargs):
        field_type = 'VARCHAR({})'.format(length)
        super(String, self).__init__(field_type, **kwargs)


class Real(Field):
    def __init__(self, **kwargs):
        super(Real, self).__init__('REAL', **kwargs)


class ModelMeta(type):
    """模型元类: 收集字段信息"""
    def __new__(mcs, name, bases, namespace):
        if name == 'Model':
            return super().__new__(mcs, name, bases, namespace)

        fields = {}
        for key, value in namespace.items():
            if isinstance(value, Field):
                fields[key] = value

        namespace['_fields'] = fields
        namespace['_table_name'] = namespace.get('__tablename__',
            name.lower() + 's')
        return super().__new__(mcs, name, bases, namespace)


class Model(object, metaclass=ModelMeta):
    """简易 ORM 基类"""
    _fields = {}
    _table_name = ''

    def __init__(self, **kwargs):
        for name, field in self._fields.items():
            value = kwargs.get(name, field.default)
            setattr(self, name, value)

    @classmethod
    def create_table_sql(cls):
        """生成建表 SQL"""
        cols = []
        for name, field in cls._fields.items():
            parts = [name, field.field_type]
            if field.primary_key:
                parts.append('PRIMARY KEY AUTOINCREMENT')
            if not field.nullable:
                parts.append('NOT NULL')
            if field.default is not None:
                parts.append('DEFAULT {}'.format(field.default))
                cols.append(' ' + ' '.join(parts))
            return 'CREATE TABLE IF NOT EXISTS {} (\n{}\n)'.format(
                cls._table_name, ',\n'.join(cols))

    @classmethod
    def insert_sql(cls):
        """生成插入 SQL"""
        fields = list(cls._fields.keys())
        placeholders = ', '.join(['?'] * len(fields))
        cols = ', '.join(fields)
        return 'INSERT INTO {} ({}) VALUES ({})'.format(
            cls._table_name, cols, placeholders)

    def to_values(self):
        """获取字段值列表"""
        return [getattr(self, name) for name in self._fields.keys()]

    def __repr__(self):
        cls_name = self.__class__.__name__
        fields = ', '.join('{}={!r}'.format(n, getattr(self, n))
            for n in self._fields)
        return '{}({})'.format(cls_name, fields)


# --- 4.4 使用 ORM ---
print("\n--- 简易 ORM ---")

class Product(Model):
    __tablename__ = 'products'

    id = Integer(primary_key=True)
    name = String(100, nullable=False)
    price = Real(nullable=False)
    stock = Integer(default=0)

# 生成 SQL
print("建表SQL:\n", Product.create_table_sql())
print("插入SQL:", Product.insert_sql())

# 创建实例
p1 = Product(name='iPhone', price=7999.0, stock=100)
p2 = Product(name='iPad', price=4999.0, stock=50)
print("\n实例:", p1)
print("实例:", p2)
print("值:", p1.to_values())

# --- 4.5 查询构建器模拟 ---
class QueryBuilder(object):
    """简易查询构建器"""

    def __init__(self, model):
        self.model = model
        self._where = []
        self._order = None
        self._limit = None
        self._params = []

    def where(self, condition, *params):
        self._where.append(condition)
        self._params.extend(params)
        return self

    def order_by(self, field, desc=False):
        self._order = '{} {}'.format(field, 'DESC' if desc else 'ASC')
        return self

    def limit(self, n):
        self._limit = n
        return self

    def build(self):
        """构建 SQL 和参数"""
        sql = 'SELECT * FROM {}'.format(self.model._table_name)

        if self._where:
            sql += ' WHERE ' + ' AND '.join(self._where)

        if self._order:
            sql += ' ORDER BY ' + self._order

        if self._limit:
            sql += ' LIMIT ?'
            self._params.append(self._limit)

        return sql, tuple(self._params)

# 使用查询构建器
print("\n--- 查询构建器 ---")
qb = QueryBuilder(Product)
qb.where('price > ?', 3000).where('stock > ?', 0).order_by('price', desc=True).limit(5)
sql, params = qb.build()
print("SQL:", sql)
print("参数:", params)


# ============================================================
# 五、Redis 缓存
# ============================================================

# --- 5.1 Redis 概述 ---
"""
Redis (Remote Dictionary Server) 内存键值数据库

特点:
- 数据存储在内存中，速度极快（10万+ QPS）
- 支持多种数据结构: String, List, Hash, Set, Sorted Set
- 支持持久化（RDB / AOF）
- 支持过期时间（TTL）
- 支持发布/订阅

常见用途:
- 缓存: 热点数据缓存、Session 存储
- 计数器: 浏览量、点赞数
- 排行榜: Sorted Set 实现
- 消息队列: List 实现
- 分布式锁: SETNX 实现

安装: pip install redis
"""

# --- 5.2 Redis 连接模拟 ---
"""
# 实际使用 redis 的代码:

import redis

# 连接
r = redis.Redis(host='localhost', port=6379, db=0, decode_responses=True)

# 或使用连接池
pool = redis.ConnectionPool(host='localhost', port=6379, db=0)
r = redis.Redis(connection_pool=pool)

# String 操作
r.set('name', 'alice', ex=3600) # 设置，过期时间3600秒
r.set('counter', 0)
r.incr('counter') # 自增
r.incrby('counter', 10) # 增加指定值
r.decr('counter') # 自减
value = r.get('name')
r.delete('name')
r.exists('name')
r.expire('name', 60) # 设置过期
r.ttl('name') # 查看剩余时间

# Hash 操作
r.hset('user:1', 'name', 'alice')
r.hset('user:1', 'age', 25)
r.hgetall('user:1')
r.hget('user:1', 'name')
r.hincrby('user:1', 'age', 1)

# List 操作
r.lpush('messages', 'hello')
r.rpush('messages', 'world')
r.lpop('messages')
r.lrange('messages', 0, -1)

# Set 操作
r.sadd('tags', 'python', 'web', 'ai')
r.smembers('tags')
r.sinter('tags1', 'tags2') # 交集
r.sunion('tags1', 'tags2') # 并集

# Sorted Set 操作（排行榜）
r.zadd('ranking', {'alice': 100, 'bob': 200, 'charlie': 150})
r.zrevrange('ranking', 0, 9, withscores=True) # Top 10

# 发布/订阅
pubsub = r.pubsub()
pubsub.subscribe('channel_name')
for message in pubsub.listen():
print(message)
"""
print("\n--- Redis 连接示例（代码注释模式）---")

# --- 5.3 内存缓存模拟 ---
class SimpleCache(object):
    """简易内存缓存（模拟 Redis 基本功能）"""

    def __init__(self):
        self._store = {}
        self._ttl = {}

    def set(self, key, value, ttl=None):
        """设置键值"""
        self._store[key] = value
        if ttl:
            import time
            self._ttl[key] = time.time() + ttl
        elif key in self._ttl:
            del self._ttl[key]

    def get(self, key, default=None):
        """获取值"""
        if self._is_expired(key):
            del self._store[key]
            self._ttl.pop(key, None)
            return default
        return self._store.get(key, default)

    def delete(self, key):
        """删除键"""
        self._store.pop(key, None)
        self._ttl.pop(key, None)

    def exists(self, key):
        """检查键是否存在"""
        if self._is_expired(key):
            self.delete(key)
            return False
        return key in self._store

    def incr(self, key, amount=1):
        """自增"""
        current = self.get(key, 0)
        new_value = current + amount
        self.set(key, new_value)
        return new_value

    def keys(self, pattern="*"):
        """获取所有键（简单版）"""
        import fnmatch
        return [k for k in self._store.keys()
            if fnmatch.fnmatch(k, pattern) and not self._is_expired(k)]

    def _is_expired(self, key):
        """检查是否过期"""
        if key not in self._ttl:
            return False
        import time
        return time.time() > self._ttl[key]

    def __repr__(self):
        return "SimpleCache(keys={})".format(len(self._store))

# 使用缓存
print("\n--- 内存缓存 ---")
cache = SimpleCache()
cache.set("user:1:name", "alice", ttl=10)
cache.set("user:1:age", 25)
cache.set("counter", 0)

print("缓存:", cache)
print("name:", cache.get("user:1:name"))
print("age:", cache.get("user:1:age"))
print("counter:", cache.incr("counter"))
print("counter:", cache.incr("counter"))
print("counter:", cache.incr("counter", 10))
print("keys:", cache.keys("user:*"))

# --- 5.4 缓存策略 ---
"""
常见缓存策略:

1. Cache-Aside (旁路缓存) - 最常用
读: 先查缓存 -> 命中返回 -> 未命中查数据库 -> 写入缓存 -> 返回
写: 更新数据库 -> 删除缓存

2. Write-Through (直写)
写: 同时写缓存和数据库

3. Write-Behind (异步写)
写: 先写缓存 -> 异步写数据库

4. 缓存穿透: 查不存在的数据，绕过缓存打穿数据库
解决: 缓存空值 / 布隆过滤器

5. 缓存雪崩: 大量缓存同时过期
解决: 随机过期时间 / 多级缓存

6. 缓存击穿: 热点 key 过期，大量请求打数据库
解决: 互斥锁 / 永不过期 + 后台刷新
"""

# Cache-Aside 模式实现
print("\n--- Cache-Aside 模式 ---")

class UserDB(object):
    """模拟数据库"""
    _data = {
        1: {"id": 1, "name": "alice", "age": 25},
        2: {"id": 2, "name": "bob", "age": 30},
        3: {"id": 3, "name": "charlie", "age": 35},
        }

    @classmethod
    def get_user(cls, user_id):
        """模拟数据库查询"""
        import time
        time.sleep(0.001) # 模拟数据库延迟
        return cls._data.get(user_id)

    @classmethod
    def update_user(cls, user_id, data):
        cls._data[user_id].update(data)

class UserCache(object):
    """Cache-Aside 模式"""

    def __init__(self):
        self.cache = SimpleCache()

    def get_user(self, user_id):
        """读流程: 缓存 -> 数据库 -> 缓存"""
        cache_key = "user:{}".format(user_id)

        # 1. 查缓存
        user = self.cache.get(cache_key)
        if user is not None:
            print(" [缓存命中] user_id={}".format(user_id))
            return user

        # 2. 缓存未命中，查数据库
        print(" [缓存未命中] 查数据库 user_id={}".format(user_id))
        user = UserDB.get_user(user_id)

        # 3. 写入缓存（5秒过期）
        if user is not None:
            self.cache.set(cache_key, user, ttl=5)
        else:
            # 缓存空值防穿透
            self.cache.set(cache_key, None, ttl=1)

        return user

    def update_user(self, user_id, data):
        """写流程: 更新数据库 -> 删除缓存"""
        UserDB.update_user(user_id, data)
        cache_key = "user:{}".format(user_id)
        self.cache.delete(cache_key)
        print(" [缓存已删除] user_id={}".format(user_id))

user_cache = UserCache()

# 第一次读（缓存未命中）
print("第一次读 user 1:", user_cache.get_user(1))
# 第二次读（缓存命中）
print("第二次读 user 1:", user_cache.get_user(1))
# 更新后读（缓存已删除，重新查数据库）
print("更新 user 1:", end=" ")
user_cache.update_user(1, {"age": 26})
print("重新读 user 1:", user_cache.get_user(1))


# ============================================================
# 六、Elasticsearch 全文搜索
# ============================================================

# --- 6.1 Elasticsearch 概述 ---
"""
Elasticsearch (ES) 分布式搜索引擎

特点:
- 基于 Lucene，全文检索能力强大
- RESTful API，JSON 格式交互
- 分布式架构，水平扩展
- 近实时搜索（1秒延迟）
- 支持中文分词（IK Analyzer）

核心概念:
Index (索引) ~= 数据库
Type (类型) ~= 表（ES 7+ 已移除）
Document (文档) ~= 行记录
Field (字段) ~= 列
Mapping ~= 表结构定义
Analyzer ~= 分词器

常见用途:
- 全文搜索: 商品搜索、文档搜索
- 日志分析: ELK Stack
- 数据聚合: 统计分析
- 地理搜索: 附近搜索

安装: pip install elasticsearch
"""

# --- 6.2 ES 操作模拟 ---
"""
# 实际使用 elasticsearch 的代码:

from elasticsearch import Elasticsearch

# 连接
es = Elasticsearch(['http://localhost:9200'])

# 创建索引
es.indices.create(index='articles', body={
'mappings': {
'properties': {
'title': {'type': 'text', 'analyzer': 'ik_max_word'},
'content': {'type': 'text', 'analyzer': 'ik_max_word'},
'author': {'type': 'keyword'},
'views': {'type': 'integer'},
'tags': {'type': 'keyword'},
'created_at': {'type': 'date'}
}
}
})

# 插入文档
es.index(index='articles', id=1, body={
'title': 'Python学习指南',
'content': '从基础到进阶的完整教程',
'author': 'alice',
'views': 100,
'tags': ['python', 'tutorial']
})

# 搜索
results = es.search(index='articles', body={
'query': {
'bool': {
'must': [
{'match': {'title': 'Python'}},
{'match': {'content': '进阶'}}
],
'filter': [
{'range': {'views': {'gte': 50}}}
]
}
},
'sort': [{'views': 'desc'}],
'from': 0,
'size': 10,
'highlight': {
'fields': {'title': {}, 'content': {}}
}
})

# 聚合
aggs = es.search(index='articles', body={
'size': 0,
'aggs': {
'by_author': {
'terms': {'field': 'author', 'size': 10},
'aggs': {
'avg_views': {'avg': {'field': 'views'}}
}
}
}
})
"""
print("\n--- Elasticsearch 示例（代码注释模式）---")

# --- 6.3 简易全文搜索模拟 ---
import re

class SimpleSearchEngine(object):
    """简易全文搜索引擎（模拟 ES 基本功能）"""

    def __init__(self):
        self.documents = []

    def index(self, doc_id, document):
        """索引文档"""
        self.documents.append({
            'id': doc_id,
            'title': document.get('title', ''),
            'content': document.get('content', ''),
            'author': document.get('author', ''),
            'views': document.get('views', 0),
            'tags': document.get('tags', [])
            })

    def _tokenize(self, text):
        """简单分词（按空格和标点分割）"""
        tokens = re.findall(r'\w+', text.lower())
        return tokens

    def search(self, query, fields=None, limit=10):
        """全文搜索"""
        query_tokens = set(self._tokenize(query))
        results = []

        for doc in self.documents:
            search_fields = fields or ['title', 'content']
            score = 0

            for field in search_fields:
                doc_tokens = set(self._tokenize(str(doc.get(field, ''))))
                matched = query_tokens & doc_tokens
                score += len(matched) / max(len(query_tokens), 1)

            if score > 0:
                doc_copy = dict(doc)
                doc_copy['score'] = round(score, 4)
                results.append(doc_copy)

        results.sort(key=lambda x: x['score'], reverse=True)
        return results[:limit]

    def aggregate(self, field, metric='count'):
        """简单聚合"""
        from collections import defaultdict
        groups = defaultdict(list)
        for doc in self.documents:
            key = doc.get(field)
            if isinstance(key, list):
                for k in key:
                    groups[k].append(doc)
            else:
                groups[key].append(doc)

        aggs = []
        for key, docs in groups.items():
            item = {'key': key, 'count': len(docs)}
            if metric == 'avg_views':
                views = [d.get('views', 0) for d in docs]
                item['avg_views'] = sum(views) / len(views) if views else 0
            aggs.append(item)

        aggs.sort(key=lambda x: x['count'], reverse=True)
        return aggs

# 使用搜索引擎
print("\n--- 全文搜索 ---")
engine = SimpleSearchEngine()
engine.index(1, {'title': 'Python Learning Guide',
    'content': 'Complete tutorial from basics to advanced',
    'author': 'alice', 'views': 100, 'tags': ['python', 'tutorial']})
engine.index(2, {'title': 'Web Development with Python',
    'content': 'Flask and Django tutorial',
    'author': 'bob', 'views': 200, 'tags': ['python', 'web']})
engine.index(3, {'title': 'Machine Learning Basics',
    'content': 'Introduction to ML with Python',
    'author': 'alice', 'views': 300, 'tags': ['python', 'ml']})

results = engine.search('Python tutorial')
print("搜索 'Python tutorial':")
for r in results:
    print(" score={} title='{}' views={}".format(r['score'], r['title'], r['views']))

print("\n按作者聚合:")
for agg in engine.aggregate('author', 'avg_views'):
    print(" {} ({}篇, 平均浏览{})".format(agg['key'], agg['count'], int(agg['avg_views'])))

# ============================================================
# 七、Neo4j 图数据库
# ============================================================

# --- 7.1 Neo4j 概述 ---
"""
Neo4j 图数据库 - 专门存储图结构数据

核心概念:
Node (节点) - 实体，如人、地点、概念
Relationship (关系) - 节点间的连接，如认识、投资
Property (属性) - 节点/关系的属性

Cypher 查询语言:
CREATE (n:Person {name: 'Alice'}) 创建节点
MATCH (n:Person) RETURN n 查询节点
MATCH (a)-[:KNOWS]->(b) RETURN a, b 查询关系

常见用途:
- 知识图谱: 实体关系
- 社交网络: 好友推荐
- 欺诈检测: 关联分析
- 推荐系统: 物品关联

安装: pip install neo4j
"""

# --- 7.2 简易图数据库模拟 ---
class GraphNode(object):
    """图节点"""
    def __init__(self, node_id, label, properties=None):
        self.id = node_id
        self.label = label
        self.properties = properties or {}

    def __repr__(self):
        return "Node({}, {})".format(self.label, self.properties)


class GraphEdge(object):
    """图关系"""
    def __init__(self, source, target, rel_type, properties=None):
        self.source = source
        self.target = target
        self.rel_type = rel_type
        self.properties = properties or {}


class SimpleGraphDB(object):
    """简易图数据库"""

    def __init__(self):
        self.nodes = {}
        self.edges = []
        self._next_id = 1

    def add_node(self, label, properties=None):
        """添加节点"""
        node = GraphNode(self._next_id, label, properties)
        self.nodes[node.id] = node
        self._next_id += 1
        return node

    def add_edge(self, source_id, target_id, rel_type, properties=None):
        """添加关系"""
        edge = GraphEdge(source_id, target_id, rel_type, properties)
        self.edges.append(edge)
        return edge

    def find_nodes(self, label=None, **props):
        """查找节点"""
        results = []
        for node in self.nodes.values():
            if label and node.label != label:
                continue
            if all(node.properties.get(k) == v for k, v in props.items()):
                results.append(node)
        return results

    def find_neighbors(self, node_id, rel_type=None):
        """查找邻居节点"""
        neighbors = []
        for edge in self.edges:
            if edge.source == node_id:
                if rel_type and edge.rel_type != rel_type:
                    continue
                    neighbors.append((self.nodes[edge.target], edge.rel_type))
            elif edge.target == node_id:
                if rel_type and edge.rel_type != rel_type:
                    continue
                    neighbors.append((self.nodes[edge.source], edge.rel_type))
        return neighbors

    def find_path(self, start_id, end_id, max_depth=5):
        """查找路径（BFS）"""
        from collections import deque

        queue = deque([(start_id, [start_id])])
        visited = {start_id}

        while queue:
            current_id, path = queue.popleft()
            if current_id == end_id:
                return path

            if len(path) > max_depth:
                continue

            for edge in self.edges:
                neighbor = None
                if edge.source == current_id:
                    neighbor = edge.target
                elif edge.target == current_id:
                    neighbor = edge.source

                if neighbor and neighbor not in visited:
                    visited.add(neighbor)
                    queue.append((neighbor, path + [neighbor]))

        return None

# 使用图数据库
print("\n--- 图数据库 ---")
graph = SimpleGraphDB()

# 添加节点（人物和公司）
alice = graph.add_node("Person", {"name": "Alice", "age": 30})
bob = graph.add_node("Person", {"name": "Bob", "age": 35})
charlie = graph.add_node("Person", {"name": "Charlie", "age": 28})
acme = graph.add_node("Company", {"name": "Acme", "industry": "Tech"})

# 添加关系
graph.add_edge(alice.id, bob.id, "KNOWS", {"since": 2020})
graph.add_edge(bob.id, charlie.id, "KNOWS", {"since": 2021})
graph.add_edge(alice.id, acme.id, "WORKS_AT")
graph.add_edge(bob.id, acme.id, "WORKS_AT")

# 查询
print("所有人物:")
for node in graph.find_nodes(label="Person"):
    print(" ", node)

print("\nAlice 的邻居:")
for neighbor, rel in graph.find_neighbors(alice.id):
    print(" -[{}]-> {}".format(rel, neighbor))

print("\nAlice 到 Charlie 的路径:")
path = graph.find_path(alice.id, charlie.id)
if path:
    path_names = [graph.nodes[nid].properties.get('name', str(nid)) for nid in path]
    print(" " + " -> ".join(path_names))


# ============================================================
# 八、MinIO / S3 对象存储
# ============================================================

# --- 8.1 对象存储概念 ---
"""
对象存储: 存储非结构化数据（图片、视频、文档等）

特点:
- 通过 API 操作文件（非文件系统）
- 水平扩展，容量无限
- 高可用、高持久性
- 按用量计费

常见服务:
- AWS S3: 云上最流行
- MinIO: 开源自建，兼容 S3 API
- 阿里云 OSS
- 腾讯云 COS

核心概念:
Bucket (桶) ~= 顶层目录
Object (对象) ~= 文件
Key (键) ~= 文件路径
URL ~= 访问地址

安装: pip install minio (兼容 S3 API)
"""

# --- 8.2 对象存储操作模拟 ---
"""
# 实际使用 minio 的代码:

from minio import Minio
from minio.error import S3Error

# 创建客户端
client = Minio(
'play.min.io',
access_key='your-access-key',
secret_key='your-secret-key',
secure=True
)

# 创建 bucket
if not client.bucket_exists('my-bucket'):
client.make_bucket('my-bucket')

# 上传文件
client.fput_object('my-bucket', 'photos/cat.jpg', '/local/cat.jpg')
client.put_object('my-bucket', 'data/config.json',
io.BytesIO(b'{"key": "value"}'),
length=16, content_type='application/json')

# 下载文件
client.fget_object('my-bucket', 'photos/cat.jpg', '/local/downloaded.jpg')
response = client.get_object('my-bucket', 'data/config.json')
data = response.read()

# 列出对象
objects = client.list_objects('my-bucket', recursive=True)
for obj in objects:
print(obj.object_name, obj.size)

# 删除对象
client.remove_object('my-bucket', 'photos/cat.jpg')

# 生成预签名 URL（临时访问链接）
from datetime import timedelta
url = client.presigned_get_object(
'my-bucket', 'photos/cat.jpg',
expires=timedelta(hours=1)
)
"""
print("\n--- MinIO/S3 示例（代码注释模式）---")

# --- 8.3 简易对象存储模拟 ---
class SimpleObjectStorage(object):
    """简易内存对象存储"""

    def __init__(self):
        self._buckets = {}

    def make_bucket(self, bucket_name):
        """创建桶"""
        if bucket_name not in self._buckets:
            self._buckets[bucket_name] = {}
        return True

    def put_object(self, bucket_name, key, data, content_type="application/octet-stream"):
        """上传对象"""
        if bucket_name not in self._buckets:
            self._buckets[bucket_name] = {}
            self._buckets[bucket_name][key] = {
                'data': data,
                'content_type': content_type,
                'size': len(data) if isinstance(data, (bytes, str)) else 0
                }
        return key

    def get_object(self, bucket_name, key):
        """下载对象"""
        bucket = self._buckets.get(bucket_name, {})
        obj = bucket.get(key)
        if obj is None:
            return None
        return obj['data']

    def list_objects(self, bucket_name, prefix=""):
        """列出对象"""
        bucket = self._buckets.get(bucket_name, {})
        return [(k, v) for k, v in bucket.items() if k.startswith(prefix)]

    def remove_object(self, bucket_name, key):
        """删除对象"""
        bucket = self._buckets.get(bucket_name, {})
        return bucket.pop(key, None) is not None

    def object_exists(self, bucket_name, key):
        """检查对象是否存在"""
        bucket = self._buckets.get(bucket_name, {})
        return key in bucket

# 使用对象存储
print("\n--- 对象存储 ---")
storage = SimpleObjectStorage()
storage.make_bucket("my-files")

storage.put_object("my-files", "docs/readme.txt", "Hello World!", "text/plain")
storage.put_object("my-files", "data/config.json", '{"key": "value"}', "application/json")
storage.put_object("my-files", "images/cat.txt", "fake image data", "text/plain")

print("列出 my-files 下所有对象:")
for key, obj in storage.list_objects("my-files"):
    print(" {} ({} bytes, {})".format(key, obj['size'], obj['content_type']))

print("\n读取 docs/readme.txt:", storage.get_object("my-files", "docs/readme.txt"))
print("对象存在?", storage.object_exists("my-files", "docs/readme.txt"))
storage.remove_object("my-files", "docs/readme.txt")
print("删除后存在?", storage.object_exists("my-files", "docs/readme.txt"))


# ============================================================
# 九、连接池管理
# ============================================================

# --- 9.1 连接池概念 ---
"""
连接池: 预创建一组数据库连接，重复使用

为什么不每次新建连接?
- 创建连接耗时（TCP握手+认证+初始化）
- 大量并发时连接数耗尽
- 频繁创建/销毁浪费资源

连接池参数:
pool_size: 连接池大小（默认 5~10）
max_overflow: 超出 pool_size 后最多再创建几个
pool_timeout: 获取连接超时时间（秒）
pool_recycle: 连接回收时间（秒），防止数据库端超时断开
pool_pre_ping: 获取连接前测试是否存活
"""

# --- 9.2 简易连接池实现 ---
import time
import threading
import queue

class ConnectionPool(object):
    """简易数据库连接池"""

    def __init__(self, create_conn_func, pool_size=5, max_overflow=10,
        timeout=30, recycle=3600):
        """
Args:
create_conn_func: 创建连接的函数
pool_size: 连接池基础大小
max_overflow: 超出基础大小后最多再创建几个
timeout: 获取连接超时
recycle: 连接回收时间（秒）
"""
        self._create_conn = create_conn_func
        self._pool_size = pool_size
        self._max_overflow = max_overflow
        self._timeout = timeout
        self._recycle = recycle

        self._pool = queue.Queue(maxsize=pool_size + max_overflow)
        self._created = 0 # 已创建连接数
        self._in_use = 0 # 正在使用的连接数
        self._lock = threading.Lock()

        # 预创建连接
        for _ in range(pool_size):
            conn = self._create_conn()
            conn._pool_created_at = time.time()
            self._pool.put(conn)
            self._created += 1

    def get_conn(self):
        """获取连接"""
        # 尝试从池中获取
        try:
            conn = self._pool.get(timeout=self._timeout)
        except queue.Empty:
            # 池中无可用连接，尝试新建
            with self._lock:
                if self._created < self._pool_size + self._max_overflow:
                    conn = self._create_conn()
                    conn._pool_created_at = time.time()
                    self._created += 1
                else:
                    raise Exception("连接池已满，获取连接超时")

        # 检查是否需要回收
        if hasattr(conn, '_pool_created_at'):
            if time.time() - conn._pool_created_at > self._recycle:
                conn = self._create_conn()
                conn._pool_created_at = time.time()

        with self._lock:
            self._in_use += 1

        return conn

    def put_conn(self, conn):
        """归还连接"""
        with self._lock:
            self._in_use -= 1
            self._pool.put(conn)

    def stats(self):
        """获取连接池状态"""
        return {
            'pool_size': self._pool_size,
            'max_overflow': self._max_overflow,
            'created': self._created,
            'in_use': self._in_use,
            'idle': self._pool.qsize()
            }

    def close_all(self):
        """关闭所有连接"""
        while not self._pool.empty():
            conn = self._pool.get_nowait()
            if hasattr(conn, 'close'):
                conn.close()
        self._created = 0
        self._in_use = 0

# --- 9.3 使用连接池 ---
class MockConnection(object):
    """模拟数据库连接"""
    _id_counter = 0

    def __init__(self):
        MockConnection._id_counter += 1
        self.conn_id = MockConnection._id_counter
        self._closed = False

    def execute(self, sql):
        if self._closed:
            raise Exception("连接已关闭")
        return "Conn#{}: 执行 '{}'".format(self.conn_id, sql[:30])

    def close(self):
        self._closed = True

    def __repr__(self):
        return "MockConnection(id={}, closed={})".format(self.conn_id, self._closed)

def create_mock_conn():
    """模拟创建连接函数"""
    return MockConnection()

print("\n--- 连接池 ---")
pool = ConnectionPool(create_mock_conn, pool_size=3, max_overflow=2)

# 获取连接
conn1 = pool.get_conn()
conn2 = pool.get_conn()
print("获取2个连接, 状态:", pool.stats())

# 执行操作
print(conn1.execute("SELECT 1"))
print(conn2.execute("SELECT 2"))

# 归还连接
pool.put_conn(conn1)
pool.put_conn(conn2)
print("归还后状态:", pool.stats())

# 再获取
conn3 = pool.get_conn()
print(conn3.execute("SELECT 3"))
pool.put_conn(conn3)

pool.close_all()
print("关闭后状态:", pool.stats())


# ============================================================
# 十、数据库迁移与最佳实践
# ============================================================

# --- 10.1 数据库迁移 ---
"""
数据库迁移: 管理数据库结构变更的版本控制

常用工具:
Alembic: SQLAlchemy 配套迁移工具
Flyway: Java 生态
Liquibase: 多数据库支持

Alembic 基本流程:
1. pip install alembic
2. alembic init migrations # 初始化
3. 修改 alembic.ini 配置数据库连接
4. alembic revision --autogenerate -m "create users table"
5. alembic upgrade head # 执行迁移
6. alembic downgrade -1 # 回退一步
7. alembic history # 查看迁移历史
"""

# --- 10.2 迁移脚本示例 ---
MIGRATION_EXAMPLE = """
# alembic/versions/001_create_users.py

revision = '001'
down_revision = None

def upgrade():
# 创建 users 表
op.create_table('users',
sa.Column('id', sa.Integer, primary_key=True),
sa.Column('username', sa.String(50), nullable=False, unique=True),
sa.Column('email', sa.String(100), nullable=False, unique=True),
sa.Column('age', sa.Integer, default=0),
sa.Column('created_at', sa.DateTime, server_default=sa.func.now()),
)
op.create_index('idx_users_username', 'users', ['username'])

def downgrade():
op.drop_index('idx_users_username', table_name='users')
op.drop_table('users')
"""
print("\n--- 迁移脚本示例 ---")
print(MIGRATION_EXAMPLE[:80] + "...")

# --- 10.3 数据库设计规范 ---
"""
数据库三范式 (3NF):

1NF: 每列不可再分（原子性）
❌ address: "北京市海淀区XX路"
✅ province: "北京市", city: "海淀区", street: "XX路"

2NF: 非主键字段完全依赖主键（消除部分依赖）
❌ orders(id, product_id, product_name, product_price)
product_name 只依赖 product_id，不依赖 order id
✅ orders(id, product_id), products(id, name, price)

3NF: 非主键字段不传递依赖（消除传递依赖）
❌ users(id, name, dept_id, dept_name, dept_manager)
dept_name 依赖 dept_id，dept_id 依赖 user id
✅ users(id, name, dept_id), departments(id, name, manager)

反范式: 为性能故意违反范式
- 冗余字段减少 JOIN
- 用空间换时间
- 适用于读多写少的场景
"""

# --- 10.4 索引优化 ---
"""
索引类型:
主键索引 (PRIMARY KEY): 自动创建
唯一索引 (UNIQUE): 确保唯一
普通索引 (INDEX): 加速查询
复合索引: 多列组合
全文索引 (FULLTEXT): 全文搜索

索引原则:
1. 在 WHERE/JOIN/ORDER BY/GROUP BY 的列上建索引
2. 区分度高的列适合建索引（性别不适合，用户名适合）
3. 复合索引遵循最左前缀原则
INDEX(a, b, c) 可以用于: a / a,b / a,b,c
不能用于: b / c / b,c
4. 索引不是越多越好（占用空间，影响写性能）
5. 避免索引失效:
❌ WHERE YEAR(created_at) = 2024 (函数导致索引失效)
✅ WHERE created_at >= '2024-01-01' AND created_at < '2025-01-01'
❌ WHERE name LIKE '%abc' (前导通配符导致索引失效)
✅ WHERE name LIKE 'abc%' (后导通配符可使用索引)

EXPLAIN 查看执行计划:
EXPLAIN SELECT * FROM users WHERE username = 'alice';
关注字段:
type: 访问类型 (const > eq_ref > ref > range > index > ALL)
key: 实际使用的索引
rows: 预估扫描行数
Extra: Using index (索引覆盖), Using filesort (需优化), Using temporary (需优化)
"""
print("\n--- 索引优化 ---")
print("索引原则详见注释")


# --- 10.5 数据库最佳实践 ---
"""
1. 连接管理
- 使用连接池（不要每次创建/关闭）
- 设置合理的 pool_size
- 使用 pool_recycle 防止连接超时
- 使用 pool_pre_ping 检测连接存活

2. 查询优化
- 避免 SELECT *（只查需要的列）
- 使用 LIMIT 分页
- 避免 N+1 查询
- 大数据量使用批量操作

3. 事务管理
- 事务范围尽量小
- 避免长事务（锁表、阻塞）
- 合理设置隔离级别
- 使用适当的锁策略

4. 数据安全
- 参数化查询（防注入）
- 敏感数据加密存储
- 备份策略（全量+增量）
- 访问权限控制

5. 监控
- 慢查询日志
- 连接数监控
- 磁盘空间监控
- 主从延迟监控（如有）
"""

# ============================================================
# 总结
# ============================================================

print("\n" + "=" * 60)
print("数据库操作完整学习指南 - 全部内容执行完毕！")
print("=" * 60)

"""
数据库学习路线推荐:

入门阶段:
1. SQL 基础: SELECT, INSERT, UPDATE, DELETE, JOIN
2. SQLite: Python 内置，无需安装
3. MySQL: pymysql 连接和操作

进阶阶段:
4. ORM: SQLAlchemy，面向对象操作数据库
5. 缓存: Redis，内存缓存
6. 搜索: Elasticsearch，全文检索

高级阶段:
7. 图数据库: Neo4j，知识图谱
8. 对象存储: MinIO/S3，文件存储
9. 连接池: 性能优化
10. 迁移: Alembic，版本管理

实践项目建议:
1. 个人博客: SQLite + Flask
2. 电商后端: MySQL + Redis 缓存
3. 文档搜索: Elasticsearch 全文检索
4. 知识图谱: Neo4j 实体关系
"""
