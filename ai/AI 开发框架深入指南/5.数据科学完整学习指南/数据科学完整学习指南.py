# -*- coding: utf-8 -*-
"""
数据科学完整学习指南
从 numpy 到 pandas、可视化的系统性示例和详细说明

对应总纲(0.py) 第十三章: 数据科学方向

目录:
  一、numpy 多维数组运算
  二、pandas DataFrame 数据处理
  三、数据清洗与预处理
  四、数据聚合与分组分析
  五、matplotlib 可视化基础
  六、seaborn 统计可视化
  七、数据读取与导出
  八、实战项目：数据分析流程

兼容性说明:
  - 目标 Python 版本: 3.6.8
  - 第三方库以模拟/教学示例为主（纯 Python 实现核心概念）
  - 实际使用: pip install numpy pandas matplotlib seaborn
"""

# ============================================================
# 一、numpy 多维数组运算
# ============================================================

# --- 1.1 numpy 概述 ---
"""
numpy (Numerical Python) 是 Python 科学计算的基础库

核心对象: ndarray (N-dimensional array) - N维数组

特点:
  - 高性能数值计算（C 语言底层）
  - 向量化运算（无需循环）
  - 广播机制（Broadcasting）
  - 内存连续存储，比列表高效

安装: pip install numpy
"""

# --- 1.2 简易数组实现（模拟 numpy 核心概念） ---
class SimpleArray(object):
    """简易多维数组（模拟 numpy ndarray 核心概念）"""

    def __init__(self, data, dtype=None):
        if isinstance(data, list):
            if data and isinstance(data[0], list):
                self.ndim = 2
                self.shape = (len(data), len(data[0]))
            else:
                self.ndim = 1
                self.shape = (len(data),)
            self.data = data
        else:
            self.ndim = 0
            self.shape = ()
            self.data = data
        self.size = 1
        for s in self.shape:
            self.size *= s
        self.dtype = dtype or 'float'

    def __repr__(self):
        return "SimpleArray(shape={}, dtype={})".format(self.shape, self.dtype)

    def __len__(self):
        return self.shape[0] if self.ndim >= 1 else 0

    def __getitem__(self, idx):
        return self.data[idx]

    def __setitem__(self, idx, value):
        self.data[idx] = value

    def to_list(self):
        return self.data

    # 向量化运算
    def __add__(self, other):
        if isinstance(other, SimpleArray):
            return SimpleArray(_element_wise(self.data, other.data, lambda a, b: a + b))
        return SimpleArray(_scalar_op(self.data, other, lambda a, b: a + b))

    def __sub__(self, other):
        if isinstance(other, SimpleArray):
            return SimpleArray(_element_wise(self.data, other.data, lambda a, b: a - b))
        return SimpleArray(_scalar_op(self.data, other, lambda a, b: a - b))

    def __mul__(self, other):
        if isinstance(other, SimpleArray):
            return SimpleArray(_element_wise(self.data, other.data, lambda a, b: a * b))
        return SimpleArray(_scalar_op(self.data, other, lambda a, b: a * b))

    def __truediv__(self, other):
        if isinstance(other, SimpleArray):
            return SimpleArray(_element_wise(self.data, other.data, lambda a, b: a / b))
        return SimpleArray(_scalar_op(self.data, other, lambda a, b: a / b))

    # 统计方法
    def sum(self):
        return _recursive_sum(self.data)

    def mean(self):
        return self.sum() / self.size

    def max(self):
        return _recursive_max(self.data)

    def min(self):
        return _recursive_min(self.data)

    def std(self):
        m = self.mean()
        return (_recursive_sum([[(x - m) ** 2 for x in row] if isinstance(row, list) else (row - m) ** 2
        for row in (self.data if self.ndim == 1 else [self.data])][0]) / self.size) ** 0.5

    # 矩阵运算
    def dot(self, other):
        """矩阵乘法"""
        if self.ndim == 1 and other.ndim == 1:
            return sum(a * b for a, b in zip(self.data, other.data))
        elif self.ndim == 2 and other.ndim == 2:
            rows_a, cols_a = self.shape
            rows_b, cols_b = other.shape
            if cols_a != rows_b:
                raise ValueError("矩阵维度不匹配: {} x {}".format(self.shape, other.shape))
            result = []
            for i in range(rows_a):
                row = []
                for j in range(cols_b):
                    val = sum(self.data[i][k] * other.data[k][j] for k in range(cols_a))
                    row.append(val)
                result.append(row)
            return SimpleArray(result)
        raise ValueError("不支持的操作")

    def T(self):
        """转置"""
        if self.ndim != 2:
            return self
        rows, cols = self.shape
        return SimpleArray([[self.data[i][j] for i in range(rows)] for j in range(cols)])

def _element_wide(a, b, op):
    """逐元素运算"""
    if isinstance(a, list) and isinstance(b, list):
        return [_element_wide(x, y, op) for x, y in zip(a, b)]
    return op(a, b)

def _element_wise(a, b, op):
    """逐元素运算（支持嵌套）"""
    if isinstance(a, list) and isinstance(b, list):
        if a and isinstance(a[0], list):
            return [_element_wise(row_a, row_b, op) for row_a, row_b in zip(a, b)]
        return [op(x, y) for x, y in zip(a, b)]
    return op(a, b)

def _scalar_op(data, scalar, op):
    """标量运算"""
    if isinstance(data, list):
        if data and isinstance(data[0], list):
            return [[op(x, scalar) for x in row] for row in data]
        return [op(x, scalar) for x in data]
    return op(data, scalar)

def _recursive_sum(data):
    """递归求和"""
    if isinstance(data, list):
        return sum(_recursive_sum(x) for x in data)
    return data

def _recursive_max(data):
    """递归求最大值"""
    if isinstance(data, list):
        return max(_recursive_max(x) for x in data)
    return data

def _recursive_min(data):
    """递归求最小值"""
    if isinstance(data, list):
        return min(_recursive_min(x) for x in data)
    return data

# 创建数组工具函数
def arange(start, stop, step=1):
    """模拟 numpy.arange"""
    result = []
    val = start
    while val < stop:
        result.append(val)
        val += step
    return SimpleArray(result)

def linspace(start, stop, num=50):
    """模拟 numpy.linspace"""
    if num == 1:
        return SimpleArray([start])
    step = (stop - start) / (num - 1)
    return SimpleArray([start + step * i for i in range(num)])

def zeros(shape):
    """模拟 numpy.zeros"""
    if isinstance(shape, int):
        return SimpleArray([0.0] * shape)
    rows, cols = shape
    return SimpleArray([[0.0] * cols for _ in range(rows)])

def ones(shape):
    """模拟 numpy.ones"""
    if isinstance(shape, int):
        return SimpleArray([1.0] * shape)
    rows, cols = shape
    return SimpleArray([[1.0] * cols for _ in range(rows)])

# --- 1.3 数组操作示例 ---
print("=" * 60)
print("一、numpy 多维数组运算")
print("=" * 60)

# 一维数组
a = SimpleArray([1, 2, 3, 4, 5])
b = SimpleArray([10, 20, 30, 40, 50])

print("\n--- 一维数组 ---")
print("a:", a.to_list(), "shape:", a.shape)
print("b:", b.to_list(), "shape:", b.shape)

# 向量化运算
print("\n--- 向量化运算 ---")
print("a + b:", (a + b).to_list())
print("a * 2:", (a * 2).to_list())
print("b - a:", (b - a).to_list())
print("b / 10:", (b / 10).to_list())

# 统计
print("\n--- 统计 ---")
print("a.sum():", a.sum())
print("a.mean():", a.mean())
print("a.max():", a.max())
print("a.min():", a.min())

# 二维数组（矩阵）
print("\n--- 二维数组 ---")
m1 = SimpleArray([[1, 2], [3, 4]])
m2 = SimpleArray([[5, 6], [7, 8]])
print("m1:", m1.to_list(), "shape:", m1.shape)
print("m1 + m2:", (m1 + m2).to_list())
print("m1 * 2:", (m1 * 2).to_list())

# 矩阵乘法
print("\n--- 矩阵乘法 ---")
result = m1.dot(m2)
print("m1 . m2:", result.to_list())

# 转置
print("\n--- 转置 ---")
print("m1:", m1.to_list())
print("m1.T:", m1.T().to_list())

# 工具函数
print("\n--- 工具函数 ---")
print("arange(0, 5):", arange(0, 5).to_list())
print("linspace(0, 1, 5):", linspace(0, 1, 5).to_list())
print("zeros((2, 3)):", zeros((2, 3)).to_list())
print("ones((2, 3)):", ones((2, 3)).to_list())


# ============================================================
# 二、pandas DataFrame 数据处理
# ============================================================

# --- 2.1 pandas 概述 ---
"""
pandas 是 Python 数据分析的核心库

核心数据结构:
  Series:     一维带标签数组（类似带索引的列表）
  DataFrame:  二维表格（类似 Excel/SQL 表）
  Index:      行索引
  GroupBy:    分组聚合

安装: pip install pandas

常用操作:
  读取: read_csv, read_excel, read_json, read_sql
  查看: head, tail, info, describe
  选择: loc, iloc, 列名
  过滤: 布尔索引
  处理: fillna, dropna, drop_duplicates
  聚合: groupby, agg, pivot_table
  合并: merge, concat, join
  导出: to_csv, to_excel
"""

# --- 2.2 简易 DataFrame 实现 ---
class Series(object):
    """一维数据序列（模拟 pandas.Series）"""

    def __init__(self, data, index=None, name=None):
        if isinstance(data, dict):
            self._index = list(data.keys())
            self._data = list(data.values())
        else:
            self._data = list(data)
            self._index = index or list(range(len(data)))
        self.name = name

    def __len__(self):
        return len(self._data)

    def __getitem__(self, key):
        if isinstance(key, list):
            indices = [self._index.index(k) for k in key]
            return Series([self._data[i] for i in indices],
            [self._index[i] for i in indices], self.name)
        elif isinstance(key, int):
            return self._data[key]
        else:
            return self._data[self._index.index(key)]

    def __setitem__(self, key, value):
        if key in self._index:
            self._data[self._index.index(key)] = value
        else:
            self._index.append(key)
            self._data.append(value)

    def __iter__(self):
        return iter(self._data)

    def to_list(self):
        return list(self._data)

    def to_dict(self):
        return dict(zip(self._index, self._data))

    @property
    def index(self):
        return list(self._index)

    @property
    def values(self):
        return list(self._data)

    # 统计
    def sum(self):
        return sum(x for x in self._data if x is not None and isinstance(x, (int, float)))

    def mean(self):
        vals = [x for x in self._data if x is not None and isinstance(x, (int, float))]
        return sum(vals) / len(vals) if vals else 0

    def count(self):
        return sum(1 for x in self._data if x is not None)

    def min(self):
        vals = [x for x in self._data if x is not None]
        return min(vals) if vals else None

    def max(self):
        vals = [x for x in self._data if x is not None]
        return max(vals) if vals else None

    def __repr__(self):
        lines = []
        for idx, val in zip(self._index, self._data):
            lines.append("  {:<10} {}".format(str(idx), val))
        return "Name: {}, dtype: object\n{}".format(self.name, '\n'.join(lines))


class DataFrame(object):
    """二维数据表（模拟 pandas.DataFrame）"""

    def __init__(self, data, columns=None, index=None):
        """
        Args:
            data:    dict {列名: [值]} 或 list of dicts 或 list of lists
            columns: 列名列表
            index:   行索引
        """
        if isinstance(data, dict):
            self._columns = list(data.keys())
            self._data = {}
            for col, vals in data.items():
                self._data[col] = list(vals)
            length = len(self._data[self._columns[0]]) if self._columns else 0
        elif isinstance(data, list) and data and isinstance(data[0], dict):
            all_cols = set()
            for row in data:
                all_cols.update(row.keys())
            self._columns = columns or sorted(all_cols)
            self._data = {col: [row.get(col) for row in data] for col in self._columns}
            length = len(data)
        elif isinstance(data, list) and data:
            self._columns = columns or list(range(len(data[0])))
            self._data = {col: [row[i] for row in data] for i, col in enumerate(self._columns)}
            length = len(data)
        else:
            self._columns = columns or []
            self._data = {}
            length = 0

        self._index = index or list(range(length))

    @property
    def columns(self):
        return list(self._columns)

    @property
    def index(self):
        return list(self._index)

    @property
    def shape(self):
        return (len(self._index), len(self._columns))

    def __len__(self):
        return len(self._index)

    def __getitem__(self, key):
        """选择列"""
        if isinstance(key, str):
            return Series(self._data[key], self._index, name=key)
        elif isinstance(key, list):
            return DataFrame({col: self._data[col] for col in key}, columns=key, index=self._index)
        return None

    def head(self, n=5):
        """前 n 行"""
        return self._slice(slice(0, min(n, len(self._index))))

    def tail(self, n=5):
        """后 n 行"""
        start = max(0, len(self._index) - n)
        return self._slice(slice(start, len(self._index)))

    def _slice(self, s):
        """切片"""
        new_index = self._index[s]
        new_data = {col: vals[s] for col, vals in self._data.items()}
        return DataFrame(new_data, columns=self._columns, index=new_index)

    def loc(self, label):
        """按标签选择行"""
        if label in self._index:
            idx = self._index.index(label)
            return {col: self._data[col][idx] for col in self._columns}
        return None

    def iloc(self, i):
        """按位置选择行"""
        if 0 <= i < len(self._index):
            return {col: self._data[col][i] for col in self._columns}
        return None

    def filter_rows(self, condition_func):
        """条件过滤（模拟布尔索引）"""
        new_data = {}
        keep_indices = []
        for i, idx in enumerate(self._index):
            row = {col: self._data[col][i] for col in self._columns}
            if condition_func(row):
                keep_indices.append((idx, i))

        new_index = [x[0] for x in keep_indices]
        for col in self._columns:
            new_data[col] = [self._data[col][x[1]] for x in keep_indices]

        return DataFrame(new_data, columns=self._columns, index=new_index)

    def sort_values(self, by, ascending=True):
        """按列排序"""
        col_data = self._data[by]
        indices = sorted(range(len(col_data)),
                        key=lambda i: (col_data[i] is None, col_data[i]),
                        reverse=not ascending)
        new_index = [self._index[i] for i in indices]
        new_data = {col: [self._data[col][i] for i in indices] for col in self._columns}
        return DataFrame(new_data, columns=self._columns, index=new_index)

    def add_column(self, name, values):
        """添加列"""
        self._columns.append(name)
        self._data[name] = list(values)

    def apply_col(self, col, func):
        """对列应用函数"""
        self._data[col] = [func(v) for v in self._data[col]]

    def to_dict_list(self):
        """转为字典列表"""
        result = []
        for i in range(len(self._index)):
            row = {'_index': self._index[i]}
            for col in self._columns:
                row[col] = self._data[col][i]
            result.append(row)
        return result

    def __repr__(self):
        lines = []
        header = "{:<8} {}".format("", "  ".join("{:<12}".format(c) for c in self._columns))
        lines.append(header)
        lines.append("-" * len(header))
        for i, idx in enumerate(self._index):
            row = "{:<8} ".format(str(idx)[:8])
            row += "  ".join("{:<12}".format(str(self._data[c][i])[:12]) for c in self._columns)
            lines.append(row)
        return '\n'.join(lines)

    # 统计
    def describe(self):
        """统计摘要"""
        result = {}
        for col in self._columns:
            vals = [v for v in self._data[col] if v is not None and isinstance(v, (int, float))]
            if vals:
                result[col] = {
                    'count': len(vals),
                    'mean': sum(vals) / len(vals),
                    'min': min(vals),
                    'max': max(vals),
                }
            else:
                result[col] = {'count': 0, 'mean': 0, 'min': None, 'max': None}
        return result

    def info(self):
        """数据概要"""
        print("DataFrame: {} rows x {} columns".format(len(self._index), len(self._columns)))
        print("Columns:", self._columns)
        for col in self._columns:
            null_count = sum(1 for v in self._data[col] if v is None)
            print("  {:<20} non-null: {}, null: {}".format(col, len(self._data[col]) - null_count, null_count))


# ============================================================
# 三、数据清洗与预处理
# ============================================================

print("\n" + "=" * 60)
print("二~三、DataFrame 与数据清洗")
print("=" * 60)

# 创建 DataFrame
students_data = [
    {"name": "Alice", "age": 25, "score": 85.5, "city": "Beijing"},
    {"name": "Bob", "age": 30, "score": 92.0, "city": "Shanghai"},
    {"name": "Charlie", "age": None, "score": 78.5, "city": "Guangzhou"},
    {"name": "Diana", "age": 28, "score": None, "city": "Beijing"},
    {"name": "Eve", "age": 22, "score": 95.0, "city": None},
    {"name": "Alice", "age": 25, "score": 85.5, "city": "Beijing"},  # 重复行
]

df = DataFrame(students_data)

print("\n--- 原始数据 ---")
print(df)
print("shape:", df.shape)

# head / tail
print("\n--- head(3) ---")
print(df.head(3))

print("\n--- tail(2) ---")
print(df.tail(2))

# info
print("\n--- info ---")
df.info()

# describe
print("\n--- describe ---")
desc = df.describe()
for col, stats in desc.items():
    print("  {}: count={}, mean={:.1f}, min={}, max={}".format(
        col, stats['count'], stats['mean'], stats['min'], stats['max']))

# --- 3.1 缺失值处理 ---
print("\n--- 缺失值处理 ---")

# 填充缺失值
def fillna(df_obj, col, value):
    """填充缺失值"""
    for i, v in enumerate(df_obj._data[col]):
        if v is None:
            df_obj._data[col][i] = value

fillna(df, "age", df.describe()["age"]["mean"])
fillna(df, "score", df.describe()["score"]["mean"])
fillna(df, "city", "Unknown")
print("填充后:")
df.info()

# --- 3.2 去重 ---
print("\n--- 去重 ---")

def drop_duplicates(df_obj, subset=None):
    """去除重复行"""
    subset = subset or df_obj._columns
    seen = set()
    keep_indices = []
    for i in range(len(df_obj._index)):
        key = tuple(df_obj._data[col][i] for col in subset)
        if key not in seen:
            seen.add(key)
            keep_indices.append(i)

    new_index = [df_obj._index[i] for i in keep_indices]
    new_data = {col: [df_obj._data[col][i] for i in keep_indices] for col in df_obj._columns}
    return DataFrame(new_data, columns=df_obj._columns, index=new_index)

df_clean = drop_duplicates(df, subset=["name"])
print("去重后 ({}行 -> {}行):".format(len(df), len(df_clean)))
print(df_clean)

# ============================================================
# 四、数据聚合与分组分析
# ============================================================

print("\n" + "=" * 60)
print("四、数据聚合与分组分析")
print("=" * 60)

# 创建销售数据
sales_data = [
    {"product": "Phone", "category": "Electronics", "quantity": 10, "revenue": 29990.0, "region": "North"},
    {"product": "Laptop", "category": "Electronics", "quantity": 5, "revenue": 49995.0, "region": "South"},
    {"product": "Headphone", "category": "Electronics", "quantity": 20, "revenue": 5980.0, "region": "North"},
    {"product": "Book", "category": "Education", "quantity": 50, "revenue": 1500.0, "region": "South"},
    {"product": "Pen", "category": "Education", "quantity": 100, "revenue": 500.0, "region": "East"},
    {"product": "Phone", "category": "Electronics", "quantity": 8, "revenue": 23992.0, "region": "South"},
    {"product": "Book", "category": "Education", "quantity": 30, "revenue": 900.0, "region": "East"},
    {"product": "Tablet", "category": "Electronics", "quantity": 12, "revenue": 17988.0, "region": "West"},
    ]

sales_df = DataFrame(sales_data)
print("\n--- 销售数据 ---")
print(sales_df)

# --- 4.1 groupby 分组聚合 ---
print("\n--- GroupBy 分组聚合 ---")

class GroupBy(object):
    """简易分组聚合（模拟 pandas.groupby）"""

    def __init__(self, df_obj, by):
        self.df = df_obj
        self.by = by if isinstance(by, list) else [by]
        self.groups = self._group()

    def _group(self):
        """分组"""
        groups = {}
        for i in range(len(self.df._index)):
            key = tuple(self.df._data[col][i] for col in self.by)
            if key not in groups:
                groups[key] = []
            groups[key].append(i)
        return groups

    def agg(self, **aggs):
        """聚合: agg(col1='sum', col2='mean')"""
        result_data = {}
        cols = list(self.by) + list(aggs.keys())

        for col in cols:
            result_data[col] = []

        for key, indices in self.groups.items():
            # 分组键
            for i, col in enumerate(self.by):
                result_data[col].append(key[i])

            # 聚合值
            for col, func in aggs.items():
                if func == 'count':
                    result_data[col].append(len(indices))
                else:
                    vals = [self.df._data[col][i] for i in indices]
                    if func == 'sum':
                        result_data[col].append(sum(vals))
                    elif func == 'mean':
                        result_data[col].append(sum(vals) / len(vals))
                    elif func == 'max':
                        result_data[col].append(max(vals))
                    elif func == 'min':
                        result_data[col].append(min(vals))
                    elif callable(func):
                        result_data[col].append(func(vals))

        return DataFrame(result_data, columns=cols)

# 按类别聚合
print("\n按 category 分组:")
gb = GroupBy(sales_df, "category")
result = gb.agg(quantity="sum", revenue="sum")
print(result)

# 按地区聚合
print("\n按 region 分组:")
gb2 = GroupBy(sales_df, "region")
result2 = gb2.agg(quantity="sum", revenue="mean", count="count")
print(result2)

# 多级分组
print("\n按 category + region 分组:")
gb3 = GroupBy(sales_df, ["category", "region"])
result3 = gb3.agg(quantity="sum", revenue="sum")
print(result3)

# --- 4.2 透视表 ---
print("\n--- 透视表 ---")

def pivot_table(df_obj, index, columns, values, aggfunc='sum'):
    """简易透视表"""
    # 获取唯一值
    index_vals = sorted(set(df_obj._data[index]))
    col_vals = sorted(set(df_obj._data[columns]))

    # 构建透视数据
    data = {columns: index_vals}
    for cv in col_vals:
        data[cv] = []

    for iv in index_vals:
        for cv in col_vals:
            vals = []
            for i in range(len(df_obj._index)):
                if df_obj._data[index][i] == iv and df_obj._data[columns][i] == cv:
                    vals.append(df_obj._data[values][i])

            if vals:
                if aggfunc == 'sum':
                    data[cv].append(sum(vals))
                elif aggfunc == 'mean':
                    data[cv].append(sum(vals) / len(vals))
                elif aggfunc == 'count':
                    data[cv].append(len(vals))
            else:
                data[cv].append(0)

    return DataFrame(data, columns=[columns] + col_vals)

print("\n透视表 (index=category, columns=region, values=revenue):")
pivot = pivot_table(sales_df, index="category", columns="region", values="revenue", aggfunc="sum")
print(pivot)


# ============================================================
# 五、matplotlib 可视化基础
# ============================================================

print("\n" + "=" * 60)
print("五、matplotlib 可视化基础")
print("=" * 60)

# --- 5.1 matplotlib 概述 ---
"""
matplotlib 是 Python 最基础的绘图库

核心概念:
Figure: 画布（整个图）
Axes: 子图（坐标系）
Plot: 折线图
Bar: 柱状图
Scatter: 散点图
Hist: 直方图

安装: pip install matplotlib

基本流程:
1. import matplotlib.pyplot as plt
2. 创建数据
3. plt.plot() / plt.bar() / plt.scatter()
4. 添加标题、标签、图例
5. plt.show() 或 plt.savefig()
"""

# --- 5.2 ASCII 图表（终端可视化） ---
# 由于终端环境无法显示图形，这里用 ASCII 字符画模拟

def ascii_bar_chart(labels, values, width=40):
    """ASCII 柱状图"""
    max_val = max(values) if values else 1
    print("\n 柱状图:")
    for label, val in zip(labels, values):
        bar_len = int(val / max_val * width) if max_val > 0 else 0
        bar = "█" * bar_len
        print(" {:<12} |{} {:.1f}".format(str(label)[:12], bar, val))

def ascii_line_chart(x_vals, y_vals, width=50, height=15):
    """ASCII 折线图"""
    if not y_vals:
        return

    min_y = min(y_vals)
    max_y = max(y_vals)
    y_range = max_y - min_y if max_y != min_y else 1

    # 采样到 width 个点
    step = max(1, len(y_vals) // width)
    sampled = y_vals[::step][:width]

    print("\n 折线图:")
    for row in range(height, 0, -1):
        threshold = min_y + y_range * row / height
        line = ""
        for val in sampled:
            if val >= threshold:
                line += ""
            else:
                line += " "
        label_val = min_y + y_range * (row - 1) / height
        print(" {:>8.1f} |{}".format(label_val, line))

    print(" " + "-" * (width + 10))

def ascii_scatter(x_vals, y_vals, width=50, height=15):
    """ASCII 散点图"""
    if not x_vals or not y_vals:
        return

    min_x, max_x = min(x_vals), max(x_vals)
    min_y, max_y = min(y_vals), max(y_vals)
    x_range = max_x - min_x if max_x != min_x else 1
    y_range = max_y - min_y if max_y != min_y else 1

    grid = [[' ' for _ in range(width)] for _ in range(height)]

    for x, y in zip(x_vals, y_vals):
        col = int((x - min_x) / x_range * (width - 1))
        row = int((max_y - y) / y_range * (height - 1))
        if 0 <= row < height and 0 <= col < width:
            grid[row][col] = ''

    print("\n 散点图:")
    for row in range(height):
        y_label = max_y - y_range * row / (height - 1)
        print(" {:>8.1f} |{}".format(y_label, ''.join(grid[row])))
    print(" " + "-" * (width + 10))

# --- 5.3 可视化示例 ---
# 柱状图: 各产品收入
products = ["Phone", "Laptop", "Headphone", "Book", "Pen", "Tablet"]
revenues = [29990, 49995, 5980, 1500, 500, 17988]
ascii_bar_chart(products, revenues)

# 折线图: 月度趋势
months = list(range(1, 13))
sales_trend = [120, 135, 140, 155, 160, 180, 190, 175, 165, 170, 185, 200]
ascii_line_chart(months, sales_trend)

# 散点图: 年龄 vs 分数
ages = [22, 25, 28, 30, 35, 40, 45, 50]
scores = [65, 70, 78, 82, 85, 80, 75, 68]
ascii_scatter(ages, scores)

# --- 5.4 matplotlib 实际代码示例 ---
MATPLOTLIB_CODE = """
# 实际使用 matplotlib 的代码:

import matplotlib.pyplot as plt
import numpy as np

# 折线图
fig, axes = plt.subplots(2, 2, figsize=(12, 8))

# 1. 折线图
x = np.linspace(0, 10, 100)
axes[0, 0].plot(x, np.sin(x), label='sin(x)', color='blue')
axes[0, 0].plot(x, np.cos(x), label='cos(x)', color='red')
axes[0, 0].set_title('Trigonometric Functions')
axes[0, 0].set_xlabel('x')
axes[0, 0].set_ylabel('y')
axes[0, 0].legend()
axes[0, 0].grid(True)

# 2. 柱状图
categories = ['A', 'B', 'C', 'D']
values = [25, 40, 30, 55]
axes[0, 1].bar(categories, values, color=['skyblue', 'orange', 'green', 'red'])
axes[0, 1].set_title('Bar Chart')

# 3. 散点图
x_scatter = np.random.rand(50) * 10
y_scatter = x_scatter * 2 + np.random.randn(50) * 3
axes[1, 0].scatter(x_scatter, y_scatter, alpha=0.6, color='purple')
axes[1, 0].set_title('Scatter Plot')

# 4. 直方图
data = np.random.randn(1000)
axes[1, 1].hist(data, bins=30, color='teal', alpha=0.7)
axes[1, 1].set_title('Histogram')

plt.tight_layout()
plt.savefig('charts.png', dpi=150)
plt.show()
"""
print("\n--- matplotlib 实际代码（注释模式）---")
print("详见代码注释中的 matplotlib 使用示例")


# ============================================================
# 六、seaborn 统计可视化
# ============================================================

print("\n" + "=" * 60)
print("六、seaborn 统计可视化")
print("=" * 60)

SEABORN_CODE = """
seaborn 基于 matplotlib 的高级统计绘图库

特点:
- 更美观的默认样式
- 内置统计图表（无需手动计算）
- 直接支持 DataFrame 数据
- 一行代码出复杂图表

安装: pip install seaborn

import seaborn as sns
import matplotlib.pyplot as plt

# 设置样式
sns.set_theme(style='whitegrid')

# 1. 散点图 + 回归线
tips = sns.load_dataset('tips')
sns.regplot(data=tips, x='total_bill', y='tip')
plt.show()

# 2. 箱线图（查看分布和异常值）
sns.boxplot(data=tips, x='day', y='total_bill', hue='smoker')
plt.show()

# 3. 小提琴图（分布形状）
sns.violinplot(data=tips, x='day', y='tip')
plt.show()

# 4. 热力图（相关性矩阵）
flights = sns.load_dataset('flights')
flights_pivot = flights.pivot('month', 'year', 'passengers')
sns.heatmap(flights_pivot, annot=True, fmt='d', cmap='YlOrRd')
plt.show()

# 5. 分对图（多变量关系）
sns.pairplot(tips, hue='time')
plt.show()

# 6. 计数图
sns.countplot(data=tips, x='day')
plt.show()
"""
print("\nseaborn 是基于 matplotlib 的高级可视化库")
print("特点: 更美观、内置统计、支持 DataFrame、一行出图")
print("支持图表: regplot, boxplot, violinplot, heatmap, pairplot, countplot 等")


# ============================================================
# 七、数据读取与导出
# ============================================================

print("\n" + "=" * 60)
print("七、数据读取与导出")
print("=" * 60)

# --- 7.1 CSV 读取 ---
import csv
import json

def read_csv_simple(filepath):
    """简易 CSV 读取器"""
    with open(filepath, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        data = list(reader)
    return DataFrame(data)

def write_csv_simple(filepath, df_obj):
    """简易 CSV 写入器"""
    with open(filepath, 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=df_obj._columns)
        writer.writeheader()
        for i in range(len(df_obj._index)):
            row = {col: df_obj._data[col][i] for col in df_obj._columns}
            writer.writerow(row)

# 写入 CSV
test_data = [
    {"name": "Alice", "age": "25", "city": "Beijing"},
    {"name": "Bob", "age": "30", "city": "Shanghai"},
    {"name": "Charlie", "age": "35", "city": "Guangzhou"},
]

df_test = DataFrame(test_data)
write_csv_simple("test_data.csv", df_test)
print("CSV 已写入: test_data.csv")

# 读取 CSV
df_read = read_csv_simple("test_data.csv")
print("CSV 读取结果:")
print(df_read)

# --- 7.2 JSON 读取 ---
print("\n--- JSON 读取 ---")

# 写入 JSON
json_data = [{"name": "Alice", "age": 25, "scores": [85, 90, 78]},
    {"name": "Bob", "age": 30, "scores": [92, 88, 95]}]
with open("test_data.json", "w", encoding="utf-8") as f:
    json.dump(json_data, f, ensure_ascii=False, indent=2)
print("JSON 已写入: test_data.json")

# 读取 JSON
with open("test_data.json", "r", encoding="utf-8") as f:
    loaded = json.load(f)

df_json = DataFrame(loaded)
print("JSON 读取结果:")
print(df_json)

# 清理
import os
os.remove("test_data.csv") if os.path.exists("test_data.csv") else None
os.remove("test_data.json") if os.path.exists("test_data.json") else None

# --- 7.3 pandas 读取方式汇总 ---
print("\n--- pandas 读取方式汇总 ---")
PANDAS_READ_METHODS = {
    "read_csv": "CSV 文件",
    "read_excel": "Excel 文件 (需 openpyxl)",
    "read_json": "JSON 文件",
    "read_sql": "SQL 查询结果",
    "read_html": "HTML 表格",
    "read_parquet": "Parquet 文件",
    "read_feather": "Feather 文件",
    "read_hdf": "HDF5 文件",
    "read_pickle": "Pickle 序列化",
    "read_stata": "Stata 文件",
    "read_sas": "SAS 文件",
    "read_sql_query": "SQL 查询",
    "read_sql_table": "SQL 表",
}
for method, desc in PANDAS_READ_METHODS.items():
    print(" {:<20} {}".format(method, desc))


# ============================================================
# 八、实战项目：数据分析流程
# ============================================================

print("\n" + "=" * 60)
print("八、实战项目：数据分析流程")
print("=" * 60)

# --- 8.1 完整数据分析流程 ---
"""
标准数据分析流程:

1. 数据获取
- CSV/Excel 文件
- 数据库查询
- API 接口
- 爬虫采集

2. 数据探索 (EDA)
- 查看数据概览: head, info, describe
- 查看分布: 直方图、箱线图
- 查看关系: 散点图、相关矩阵
- 发现异常值

3. 数据清洗
- 处理缺失值: 填充/删除
- 处理重复值
- 处理异常值
- 类型转换
- 格式标准化

4. 数据变换
- 特征工程: 新建/转换列
- 编码: 分类->数值
- 标准化/归一化
- 离散化

5. 数据分析
- 分组聚合
- 透视表
- 时间序列分析
- 相关性分析

6. 可视化
- 趋势图
- 对比图
- 分布图
- 关系图

7. 结论与报告
- 汇总发现
- 建议措施
"""

# --- 8.2 完整流程示例 ---
print("\n--- 电商销售数据分析 ---")

# Step 1: 数据获取
ecommerce_data = [
    {"date": "2024-01", "product": "Phone", "category": "Electronics", "quantity": 50, "revenue": 149950, "region": "North"},
    {"date": "2024-01", "product": "Laptop", "category": "Electronics", "quantity": 20, "revenue": 119980, "region": "North"},
    {"date": "2024-01", "product": "Book", "category": "Education", "quantity": 200, "revenue": 6000, "region": "South"},
    {"date": "2024-02", "product": "Phone", "category": "Electronics", "quantity": 60, "revenue": 179940, "region": "North"},
    {"date": "2024-02", "product": "Laptop", "category": "Electronics", "quantity": 15, "revenue": 89985, "region": "South"},
    {"date": "2024-02", "product": "Pen", "category": "Education", "quantity": 500, "revenue": 2500, "region": "South"},
    {"date": "2024-03", "product": "Phone", "category": "Electronics", "quantity": 45, "revenue": 134955, "region": "East"},
    {"date": "2024-03", "product": "Tablet", "category": "Electronics", "quantity": 30, "revenue": 44970, "region": "East"},
    {"date": "2024-03", "product": "Book", "category": "Education", "quantity": 150, "revenue": 4500, "region": "West"},
]

df_ec = DataFrame(ecommerce_data)

# Step 2: 数据探索
print("\n[Step 2] 数据探索:")
print(df_ec.head(5))
df_ec.info()

# Step 3: 数据清洗（检查缺失值）
print("\n[Step 3] 数据清洗:")
has_null = False
for col in df_ec._columns:
    nulls = sum(1 for v in df_ec._data[col] if v is None)
    if nulls > 0:
        print(" {} 有 {} 个缺失值".format(col, nulls))
        has_null = True
if not has_null:
    print(" 无缺失值，数据完整")

# Step 4: 添加计算列
print("\n[Step 4] 特征工程:")
df_ec.add_column("unit_price", [r / q if q else 0 for r, q in
    zip(df_ec._data["revenue"], df_ec._data["quantity"])])
df_ec.add_column("month", [d.split("-")[1] for d in df_ec._data["date"]])
print(" 已添加: unit_price, month 列")

# Step 5: 分组分析
print("\n[Step 5] 分组分析:")

# 按类别分析
print("\n 按类别:")
gb_cat = GroupBy(df_ec, "category")
cat_result = gb_cat.agg(quantity="sum", revenue="sum", order_count="count")
print(cat_result)

# 按月份分析
print("\n 按月份:")
gb_month = GroupBy(df_ec, "month")
month_result = gb_month.agg(revenue="sum", quantity="sum")
print(month_result)

# 按地区分析
print("\n 按地区:")
gb_region = GroupBy(df_ec, "region")
region_result = gb_region.agg(revenue="sum", quantity="sum", orders="count")
print(region_result)

# Step 6: 可视化
print("\n[Step 6] 可视化:")

# 各类别收入柱状图
cat_names = ["Electronics", "Education"]
cat_revenues = []
for cat in cat_names:
    rev = sum(df_ec._data["revenue"][i] for i in range(len(df_ec))
    if df_ec._data["category"][i] == cat)
    cat_revenues.append(rev)
ascii_bar_chart(cat_names, cat_revenues)

# 月度趋势
months_sorted = sorted(set(df_ec._data["month"]))
month_revenues = []
for m in months_sorted:
    rev = sum(df_ec._data["revenue"][i] for i in range(len(df_ec))
    if df_ec._data["month"][i] == m)
    month_revenues.append(rev)
ascii_line_chart(months_sorted, month_revenues)

# Step 7: 结论
print("\n[Step 7] 分析结论:")
total_revenue = sum(df_ec._data["revenue"])
total_qty = sum(df_ec._data["quantity"])
print(" 总收入: {:.0f} 元".format(total_revenue))
print(" 总销量: {} 件".format(total_qty))
print(" 电子类产品占比: {:.1f}%".format(cat_revenues[0] / total_revenue * 100))
print(" 月均收入: {:.0f} 元".format(total_revenue / len(months_sorted)))
best_month = months_sorted[month_revenues.index(max(month_revenues))]
print(" 最佳月份: {}月 ({}元)".format(best_month, max(month_revenues)))


# ============================================================
# 总结
# ============================================================

print("\n" + "=" * 60)
print("数据科学完整学习指南 - 全部内容执行完毕！")
print("=" * 60)

"""
数据科学学习路线推荐:

入门阶段:
1. numpy: 数组运算、向量化、矩阵运算
2. pandas: DataFrame、数据读取、清洗
3. matplotlib: 基础绘图

进阶阶段:
4. 数据清洗: 缺失值、重复值、异常值
5. 数据聚合: groupby、pivot_table
6. seaborn: 统计可视化

高级阶段:
7. 时间序列: 日期处理、趋势分析
8. 特征工程: 特征构造、编码、标准化
9. 交互式可视化: plotly、bokeh

实践项目建议:
1. 销售数据分析: CSV -> 清洗 -> 分组 -> 可视化 -> 报告
2. 用户行为分析: 日志 -> 处理 -> 漏斗分析
3. 股票数据分析: API获取 -> 时间序列 -> 趋势预测
"""
