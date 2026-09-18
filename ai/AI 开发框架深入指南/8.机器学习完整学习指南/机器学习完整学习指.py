# -*- coding: utf-8 -*-
"""
机器学习完整学习指南
从数学基础到深度学习的系统示例和详细说明

对应总纲(0.py) 第十七章: 机器学习 + 二十(A6)

目录:
一、数学基础
二、数据处理与特征工程
三、监督学习
四、无监督学习
五、模型评估与选择
六、模型优化
七、深度学习基础
八、NLP 基础
九、CV 基础
十、ML 工程化
十一、最佳实践总结

兼容性说明:
- 目标 Python 版本: 3.6.8
- 使用纯 Python 实现核心算法（无第三方库依赖）
- 实际使用: pip install numpy scikit-learn pandas matplotlib
"""

import math
import random
import functools

# ============================================================
# 一、数学基础
# ============================================================

print("=" * 60)
print("一、数学基础")
print("=" * 60)

# --- 1.1 线性代数基础 ---
print("\n--- 1.1 线性代数基础 ---")

# 矩阵运算（纯 Python 实现）
def matrix_multiply(A, B):
    """矩阵乘法"""
    rows_A = len(A)
    cols_A = len(A[0])
    cols_B = len(B[0])
    result = [[0] * cols_B for _ in range(rows_A)]
    for i in range(rows_A):
        for j in range(cols_B):
            for k in range(cols_A):
                result[i][j] += A[i][k] * B[k][j]
    return result

def matrix_transpose(A):
    """矩阵转置"""
    return [[A[j][i] for j in range(len(A))] for i in range(len(A[0]))]

A = [[1, 2], [3, 4]]
B = [[5, 6], [7, 8]]
print("A * B = {}".format(matrix_multiply(A, B)))
print("A^T = {}".format(matrix_transpose(A)))

# --- 1.2 概率与统计 ---
print("\n--- 1.2 概率与统计 ---")

def mean(data):
    """均值"""
    return sum(data) / len(data)

def variance(data):
    """方差"""
    m = mean(data)
    return sum((x - m) ** 2 for x in data) / len(data)

def std_dev(data):
    """标准差"""
    return math.sqrt(variance(data))

def covariance(x, y):
    """协方差"""
    mx, my = mean(x), mean(y)
    return sum((xi - mx) * (yi - my) for xi, yi in zip(x, y)) / len(x)

def correlation(x, y):
    """皮尔逊相关系数"""
    cov = covariance(x, y)
    return cov / (std_dev(x) * std_dev(x)) if std_dev(x) > 0 else 0

data_x = [1, 2, 3, 4, 5]
data_y = [2, 4, 6, 8, 10]
print("均值: {}".format(mean(data_x)))
print("方差: {}".format(variance(data_x)))
print("标准差: {:.2f}".format(std_dev(data_x)))
print("协方差: {}".format(covariance(data_x, data_y)))
print("相关系数: {:.4f}".format(correlation(data_x, data_y)))

# --- 1.3 概率分布 ---
print("\n--- 1.3 概率分布 ---")

def normal_pdf(x, mu=0, sigma=1):
    """正态分布概率密度函数"""
    return (1 / (sigma * math.sqrt(2 * math.pi))) * \
        math.exp(-((x - mu) ** 2) / (2 * sigma ** 2))

print("正态分布 PDF:")
for x in [-2, -1, 0, 1, 2]:
    print(" N({}) = {:.4f}".format(x, normal_pdf(x)))

# 贝叶斯定理
print("\n贝叶斯定理:")
print(" P(A|B) = P(B|A) * P(A) / P(B)")
prior = 0.01 # P(生病) = 1%
sensitivity = 0.99 # P(检测阳性|生病) = 99%
false_positive = 0.05 # P(检测阳性|没病) = 5%
# P(生病|检测阳性)
posterior = (sensitivity * prior) / \
    (sensitivity * prior + false_positive * (1 - prior))
print(" 检测阳性时实际生病的概率: {:.4f} (约{:.1f}%)".format(
    posterior, posterior * 100))

# --- 1.4 导数与梯度 ---
print("\n--- 1.4 导数与梯度 ---")

def numerical_derivative(f, x, h=1e-5):
    """数值导数（差分近似）"""
    return (f(x + h) - f(x - h)) / (2 * h)

f = lambda x: x ** 2 # f(x) = x^2
print("f(x) = x^2")
print("f'(3) = {:.4f} (理论值: 6.0)".format(numerical_derivative(f, 3)))

# 梯度下降
print("\n梯度下降示例:")
def gradient_descent(f, df, x0, lr=0.1, max_iter=100, tol=1e-6):
    """梯度下降法"""
    x = x0
    history = [x]
    for i in range(max_iter):
        grad = df(x)
        x_new = x - lr * grad
        if abs(x_new - x) < tol:
            break
        x = x_new
        history.append(x)
    return x, history

# 求函数 f(x) = x^2 + 2x + 1 的最小值
# f'(x) = 2x + 2, 最小值在 x = -1
f_opt = lambda x: x**2 + 2*x + 1
df_opt = lambda x: 2*x + 2
min_x, history = gradient_descent(f_opt, df_opt, x0=5, lr=0.1)
print(" 最小值点: x = {:.4f} (理论值: -1)".format(min_x))
print(" 最小值: f(x) = {:.4f} (理论值: 0)".format(f_opt(min_x)))


# ============================================================
# 二、数据处理与特征工程
# ============================================================

print("\n" + "=" * 60)
print("二、数据处理与特征工程")
print("=" * 60)

# --- 2.1 数据标准化 ---
print("\n--- 2.1 数据标准化 ---")

def min_max_normalize(data):
    """Min-Max 标准化: 缩放到 [0, 1]"""
    mn, mx = min(data), max(data)
    if mx == mn:
        return [0.0] * len(data)
    return [(x - mn) / (mx - mn) for x in data]

def z_score_normalize(data):
    """Z-Score 标准化: 均值为0, 标准差为1"""
    m = mean(data)
    s = std_dev(data)
    if s == 0:
        return [0.0] * len(data)
    return [(x - m) / s for x in data]

data = [10, 20, 30, 40, 50]
print("原始数据: {}".format(data))
print("Min-Max: {}".format([round(x, 4) for x in min_max_normalize(data)]))
print("Z-Score: {}".format([round(x, 4) for x in z_score_normalize(data)]))

# --- 2.2 特征编码 ---
print("\n--- 2.2 特征编码 ---")

def label_encode(categories):
    """标签编码: 类别 → 整数"""
    unique = sorted(set(categories))
    mapping = {cat: i for i, cat in enumerate(unique)}
    return [mapping[c] for c in categories], mapping

def one_hot_encode(categories):
    """独热编码"""
    unique = sorted(set(categories))
    mapping = {cat: i for i, cat in enumerate(unique)}
    result = []
    for c in categories:
        vec = [0] * len(unique)
        vec[mapping[c]] = 1
        result.append(vec)
    return result, mapping

cats = ["猫", "狗", "猫", "鸟", "狗"]
labels, label_map = label_encode(cats)
print("标签编码: {} 映射: {}".format(labels, label_map))
onehot, _ = one_hot_encode(cats)
print("独热编码: {}".format(onehot))

# --- 2.3 特征选择 ---
print("\n--- 2.3 特征选择 ---")

def information_gain(data, labels, feature_idx):
    """信息增益（简化版）"""
    # 计算整体熵
    def entropy(values):
        from collections import Counter
        counts = Counter(values)
        total = len(values)
        return -sum((c / total) * math.log2(c / total) for c in counts.values())

    base_entropy = entropy(labels)

    # 按特征值分组
    feature_values = [row[feature_idx] for row in data]
    unique_vals = set(feature_values)

    weighted_entropy = 0
    for val in unique_vals:
        subset_labels = [labels[i] for i, fv in enumerate(feature_values) if fv == val]
        weight = len(subset_labels) / len(labels)
        weighted_entropy += weight * entropy(subset_labels)

    return base_entropy - weighted_entropy

data = [
    [1, "晴"], [2, "雨"], [3, "晴"], [4, "雨"], [5, "晴"]
]
labels = ["是", "否", "是", "否", "是"]
ig = information_gain(data, labels, 0)
print("特征0的信息增益: {:.4f}".format(ig))

# --- 2.4 数据集划分 ---
print("\n--- 2.4 数据集划分 ---")

def train_test_split(X, y, test_size=0.2, random_seed=None):
    """划分训练集和测试集"""
    if random_seed:
        random.seed(random_seed)
    indices = list(range(len(X)))
    random.shuffle(indices)
    split = int(len(X) * (1 - test_size))
    train_idx = indices[:split]
    test_idx = indices[split:]
    X_train = [X[i] for i in train_idx]
    X_test = [X[i] for i in test_idx]
    y_train = [y[i] for i in train_idx]
    y_test = [y[i] for i in test_idx]
    return X_train, X_test, y_train, y_test

X = [[i] for i in range(20)]
y = [i * 2 for i in range(20)]
X_tr, X_te, y_tr, y_te = train_test_split(X, y, test_size=0.2, random_seed=42)
print("训练集大小: {}, 测试集大小: {}".format(len(X_tr), len(X_te)))


# ============================================================
# 三、监督学习
# ============================================================

print("\n" + "=" * 60)
print("三、监督学习")
print("=" * 60)

# --- 3.1 线性回归 ---
print("\n--- 3.1 线性回归 ---")

class LinearRegression:
    """线性回归（梯度下降实现）"""
    def __init__(self, lr=0.01, n_iter=1000):
        self.lr = lr
        self.n_iter = n_iter
        self.weights = None
        self.bias = None

    def fit(self, X, y):
        n_samples = len(X)
        n_features = len(X[0]) if X else 0
        self.weights = [0.0] * n_features
        self.bias = 0.0

        for _ in range(self.n_iter):
            # 前向传播
            y_pred = [self._predict_one(x) for x in X]

            # 计算梯度
            dw = [0.0] * n_features
            db = 0.0
            for i in range(n_samples):
                error = y_pred[i] - y[i]
                for j in range(n_features):
                    dw[j] += error * X[i][j]
                db += error

            # 更新参数
            for j in range(n_features):
                self.weights[j] -= self.lr * dw[j] / n_samples
                self.bias -= self.lr * db / n_samples

    def _predict_one(self, x):
        return sum(w * xi for w, xi in zip(self.weights, x)) + self.bias

    def predict(self, X):
        return [self._predict_one(x) for x in X]

    def score(self, X, y):
        """R^2 分数"""
        y_pred = self.predict(X)
        y_mean = mean(y)
        ss_res = sum((yi - yp) ** 2 for yi, yp in zip(y, y_pred))
        ss_tot = sum((yi - y_mean) ** 2 for yi in y)
        return 1 - ss_res / ss_tot if ss_tot > 0 else 0

# 训练: 房价预测
X_train = [[50], [60], [70], [80], [90], [100], [110], [120]]
y_train = [50, 58, 66, 74, 82, 90, 98, 106] # 每平米1万 + 基础

model = LinearRegression(lr=0.0001, n_iter=10000)
model.fit(X_train, y_train)
print("权重: {:.4f}, 偏差: {:.4f}".format(model.weights[0], model.bias))
print("R² 分数: {:.4f}".format(model.score(X_train, y_train)))
print("预测 65m²: {:.1f}万".format(model.predict([[65]])[0]))

# --- 3.2 逻辑回归（分类）---
print("\n--- 3.2 逻辑回归 ---")

def sigmoid(z):
    """Sigmoid 函数"""
    if z >= 0:
        return 1 / (1 + math.exp(-z))
    else:
        ez = math.exp(z)
        return ez / (1 + ez)

class LogisticRegression:
    """逻辑回归（二分类）"""
    def __init__(self, lr=0.1, n_iter=1000):
        self.lr = lr
        self.n_iter = n_iter
        self.weights = None
        self.bias = None

    def fit(self, X, y):
        n_samples = len(X)
        n_features = len(X[0]) if X else 0
        self.weights = [0.0] * n_features
        self.bias = 0.0

        for _ in range(self.n_iter):
            y_pred = [sigmoid(self._net_input(x)) for x in X]
            dw = [0.0] * n_features
            db = 0.0
            for i in range(n_samples):
                error = y_pred[i] - y[i]
                for j in range(n_features):
                    dw[j] += error * X[i][j]
                db += error
            for j in range(n_features):
                self.weights[j] -= self.lr * dw[j] / n_samples
                self.bias -= self.lr * db / n_samples

    def _net_input(self, x):
        return sum(w * xi for w, xi in zip(self.weights, x)) + self.bias

    def predict_proba(self, X):
        return [sigmoid(self._net_input(x)) for x in X]

    def predict(self, X, threshold=0.5):
        return [1 if p >= threshold else 0 for p in self.predict_proba(X)]

# 示例: 考试通过预测（学习时间 vs 是否通过）
X = [[1], [2], [3], [4], [5], [6], [7], [8]]
y = [0, 0, 0, 0, 1, 1, 1, 1]

lr_model = LogisticRegression(lr=0.1, n_iter=5000)
lr_model.fit(X, y)
print("预测结果: {}".format(lr_model.predict(X)))
print("概率: {}".format([round(p, 3) for p in lr_model.predict_proba(X)]))
print("学习3.5小时通过概率: {:.3f}".format(lr_model.predict_proba([[3.5]])[0]))
print("学习5.5小时通过概率: {:.3f}".format(lr_model.predict_proba([[5.5]])[0]))

# --- 3.3 KNN (K-近邻) ---
print("\n--- 3.3 KNN (K-近邻) ---")

def euclidean_distance(a, b):
    """欧氏距离"""
    return math.sqrt(sum((ai - bi) ** 2 for ai, bi in zip(a, b)))

class KNN:
    """K-近邻分类器"""
    def __init__(self, k=3):
        self.k = k

    def fit(self, X, y):
        self.X_train = X
        self.y_train = y

    def predict(self, X):
        return [self._predict_one(x) for x in X]

    def _predict_one(self, x):
        distances = [(euclidean_distance(x, xt), self.y_train[i])
            for i, xt in enumerate(self.X_train)]
        distances.sort(key=lambda d: d[0])
        k_nearest = distances[:self.k]
        # 多数投票
        from collections import Counter
        votes = [label for _, label in k_nearest]
        return Counter(votes).most_common(1)[0][0]

# 示例: 水果分类（重量, 直径）
X_fruit = [[150, 7], [160, 7.5], [170, 8], [140, 6.5],
    [5, 2], [6, 2.5], [7, 3], [4, 2]]
y_fruit = ["苹果", "苹果", "苹果", "苹果",
    "葡萄", "葡萄", "葡萄", "葡萄"]

knn = KNN(k=3)
knn.fit(X_fruit, y_fruit)
print("分类 (100, 5): {}".format(knn.predict([[100, 5]])))
print("分类 (6, 2.2): {}".format(knn.predict([[6, 2.2]])))

# --- 3.4 决策树 ---
print("\n--- 3.4 决策树 ---")

class DecisionTreeNode:
    """决策树节点"""
    def __init__(self):
        self.feature = None
        self.threshold = None
        self.left = None
        self.right = None
        self.label = None

class DecisionTreeClassifier:
    """简化版决策树（ID3算法）"""
    def __init__(self, max_depth=5):
        self.max_depth = max_depth
        self.root = None

    def fit(self, X, y, depth=0):
        self.root = self._build_tree(X, y, 0)

    def _build_tree(self, X, y, depth):
        node = DecisionTreeNode()
        from collections import Counter
        # 纯节点
        if len(set(y)) == 1:
            node.label = y[0]
            return node
        # 达到最大深度或无特征
        if depth >= self.max_depth or not X or not X[0]:
            node.label = Counter(y).most_common(1)[0][0]
            return node

        # 选择最佳分裂特征
        n_features = len(X[0])
        best_feature = self._best_feature(X, y)
        if best_feature is None:
            node.label = Counter(y).most_common(1)[0][0]
            return node

        # 分裂数据
        node.feature = best_feature
        feature_values = sorted(set(row[best_feature] for row in X))

        if len(feature_values) < 2:
            node.label = Counter(y).most_common(1)[0][0]
            return node

        # 中位数作为阈值
        node.threshold = feature_values[len(feature_values) // 2]

        left_X, left_y, right_X, right_y = [], [], [], []
        for i, row in enumerate(X):
            if row[best_feature] <= node.threshold:
                left_X.append(row)
                left_y.append(y[i])
            else:
                right_X.append(row)
                right_y.append(y[i])

        if left_X:
            node.left = self._build_tree(left_X, left_y, depth + 1)
        if right_X:
            node.right = self._build_tree(right_X, right_y, depth + 1)

        return node

    def _best_feature(self, X, y):
        """选择信息增益最大的特征"""
        from collections import Counter
        n_features = len(X[0])
        # 基础熵
        counts = Counter(y)
        total = len(y)
        base_entropy = -sum((c / total) * math.log2(c / total) for c in counts.values())

        best_gain = -1
        best_feature = None

        for f in range(n_features):
            feature_vals = [row[f] for row in X]
            unique_vals = set(feature_vals)
            if len(unique_vals) < 2:
                continue
            # 信息增益
            weighted_entropy = 0
            for val in unique_vals:
                subset_y = [y[i] for i, fv in enumerate(feature_vals) if fv == val]
                sub_counts = Counter(subset_y)
                sub_total = len(subset_y)
                weight = sub_total / total
                sub_entropy = -sum((c / sub_total) * math.log2(c / sub_total)
                    for c in sub_counts.values()) if sub_total > 0 else 0
                weighted_entropy += weight * sub_entropy
            gain = base_entropy - weighted_entropy
            if gain > best_gain:
                best_gain = gain
                best_feature = f

        return best_feature

    def predict_one(self, x, node=None):
        if node is None:
            node = self.root
        if node.label is not None:
            return node.label
        if x[node.feature] <= node.threshold:
            return self.predict_one(x, node.left) if node.left else node.label
        else:
            return self.predict_one(x, node.right) if node.right else node.label

    def predict(self, X):
        return [self.predict_one(x) for x in X]

# 示例: 是否去打网球（天气, 温度, 湿度, 风速）
# 简化: 只用2个数值特征（温度数值化, 湿度数值化）
X_dt = [[25, 80], [22, 90], [28, 70], [20, 85], [26, 75], [24, 82]]
y_dt = ["否", "否", "是", "否", "是", "是"]

dt = DecisionTreeClassifier(max_depth=3)
dt.fit(X_dt, y_dt)
predictions = dt.predict(X_dt)
print("预测: {}".format(predictions))
print("新样本(27, 72): {}".format(dt.predict([[27, 72]])))

# --- 3.5 朴素贝叶斯 ---
print("\n--- 3.5 朴素贝叶斯 ---")

class NaiveBayesClassifier:
    """高斯朴素贝叶斯"""
    def fit(self, X, y):
        from collections import defaultdict
        self.classes = list(set(y))
        self.stats = defaultdict(dict)
        for cls in self.classes:
            X_cls = [X[i] for i in range(len(X)) if y[i] == cls]
            n_features = len(X[0])
            for f in range(n_features):
                vals = [row[f] for row in X_cls]
                self.stats[cls][f] = {"mean": mean(vals), "std": std_dev(vals)}
            self.stats[cls]["prior"] = len(X_cls) / len(X)

    def _gaussian_prob(self, x, mu, sigma):
        if sigma == 0:
            return 1.0 if x == mu else 0.0001
        return (1 / (sigma * math.sqrt(2 * math.pi))) * \
            math.exp(-((x - mu) ** 2) / (2 * sigma ** 2))

    def predict(self, X):
        results = []
        for x in X:
            best_class = None
            best_prob = -1
            for cls in self.classes:
                prob = self.stats[cls]["prior"]
                for f in range(len(x)):
                    s = self.stats[cls][f]
                    prob *= self._gaussian_prob(x[f], s["mean"], s["std"])
                if prob > best_prob:
                    best_prob = prob
                    best_class = cls
            results.append(best_class)
        return results

# 示例
X_nb = [[1.0, 2.0], [1.5, 1.8], [5.0, 8.0], [6.0, 8.5],
    [1.0, 0.6], [4.5, 9.0], [5.5, 8.0]]
y_nb = ["A", "A", "B", "B", "A", "B", "B"]
nb = NaiveBayesClassifier()
nb.fit(X_nb, y_nb)
print("预测 [1.2, 1.5]: {}".format(nb.predict([[1.2, 1.5]])))
print("预测 [5.5, 8.2]: {}".format(nb.predict([[5.5, 8.2]])))

# ============================================================
# 四、无监督学习
# ============================================================

print("\n" + "=" * 60)
print("四、无监督学习")
print("=" * 60)

# --- 4.1 K-Means 聚类 ---
print("\n--- 4.1 K-Means 聚类 ---")

class KMeans:
    """K-Means 聚类算法"""
    def __init__(self, k=2, max_iter=100):
        self.k = k
        self.max_iter = max_iter
        self.centroids = None

    def fit(self, X):
        # 随机初始化中心点
        random.seed(42)
        indices = random.sample(range(len(X)), self.k)
        self.centroids = [list(X[i]) for i in indices]

        for _ in range(self.max_iter):
            # 分配样本到最近的中心
            clusters = [[] for _ in range(self.k)]
            for x in X:
                distances = [euclidean_distance(x, c) for c in self.centroids]
                closest = distances.index(min(distances))
                clusters[closest].append(x)

            # 更新中心点
            new_centroids = []
            for i, cluster in enumerate(clusters):
                if cluster:
                    n_features = len(cluster[0])
                    centroid = [mean([row[f] for row in cluster])
                        for f in range(n_features)]
                    new_centroids.append(centroid)
                else:
                    new_centroids.append(self.centroids[i])

            # 收敛检查
            moved = sum(euclidean_distance(old, new)
                for old, new in zip(self.centroids, new_centroids))
            self.centroids = new_centroids
            if moved < 1e-6:
                break

        self.clusters = clusters

    def predict(self, X):
        results = []
        for x in X:
            distances = [euclidean_distance(x, c) for c in self.centroids]
            results.append(distances.index(min(distances)))
        return results

# 示例: 客户分群（消费金额, 频率）
X_kmeans = [[100, 2], [120, 3], [90, 2], [500, 10],
    [520, 12], [480, 8], [300, 5], [280, 4]]

kmeans = KMeans(k=3, max_iter=100)
kmeans.fit(X_kmeans)
print("聚类中心:")
for i, c in enumerate(kmeans.centroids):
    print(" 簇{}: ({:.0f}, {:.1f})".format(i, c[0], c[1]))
labels = kmeans.predict(X_kmeans)
print("样本归属: {}".format(labels))

# --- 4.2 层次聚类 ---
print("\n--- 4.2 层次聚类（概念） ---")

"""
层次聚类:
凝聚法（自底向上）:
1. 每个样本初始为一个簇
2. 合并最近的两个簇
3. 重复直到只剩一个簇

分裂法（自顶向下）:
1. 所有样本为一个簇
2. 分裂最不相似的簇
3. 重复直到每个簇一个样本

簇间距离度量:
- 单链接: 最近距离
- 全链接: 最远距离
- 平均链接: 平均距离
- Ward: 最小方差
"""
print("层次聚类: 自底向上逐层合并，可用树状图可视化")

# --- 4.3 PCA 降维（概念）---
print("\n--- 4.3 PCA 降维（概念） ---")

"""
主成分分析 (PCA):
1. 标准化数据
2. 计算协方差矩阵
3. 求特征值和特征向量
4. 选取最大的 k 个特征值对应的特征向量
5. 投影到新空间

目的: 降维、去相关、可视化
"""
print("PCA: 找到方差最大的方向，降维同时保留最多信息")


# ============================================================
# 五、模型评估与选择
# ============================================================

print("\n" + "=" * 60)
print("五、模型评估与选择")
print("=" * 60)

# --- 5.1 分类指标 ---
print("\n--- 5.1 分类评估指标 ---")

def confusion_matrix(y_true, y_pred):
    """混淆矩阵（二分类）"""
    tp = sum(1 for t, p in zip(y_true, y_pred) if t == 1 and p == 1)
    fp = sum(1 for t, p in zip(y_true, y_pred) if t == 0 and p == 1)
    fn = sum(1 for t, p in zip(y_true, y_pred) if t == 1 and p == 0)
    tn = sum(1 for t, p in zip(y_true, y_pred) if t == 0 and p == 0)
    return {"TP": tp, "FP": fp, "FN": fn, "TN": tn}

def accuracy(cm):
    total = cm["TP"] + cm["FP"] + cm["FN"] + cm["TN"]
    return (cm["TP"] + cm["TN"]) / total if total > 0 else 0

def precision(cm):
    return cm["TP"] / (cm["TP"] + cm["FP"]) if (cm["TP"] + cm["FP"]) > 0 else 0

def recall(cm):
    return cm["TP"] / (cm["TP"] + cm["FN"]) if (cm["TP"] + cm["FN"]) > 0 else 0

def f1_score(cm):
    p, r = precision(cm), recall(cm)
    return 2 * p * r / (p + r) if (p + r) > 0 else 0

y_true = [1, 1, 1, 0, 0, 0, 1, 0, 1, 0]
y_pred = [1, 0, 1, 0, 0, 1, 1, 0, 1, 0]
cm = confusion_matrix(y_true, y_pred)
print("混淆矩阵: {}".format(cm))
print("准确率 (Accuracy): {:.4f}".format(accuracy(cm)))
print("精确率 (Precision): {:.4f}".format(precision(cm)))
print("召回率 (Recall): {:.4f}".format(recall(cm)))
print("F1分数 (F1-Score): {:.4f}".format(f1_score(cm)))

# --- 5.2 回归指标 ---
print("\n--- 5.2 回归评估指标 ---")

def mse(y_true, y_pred):
    """均方误差"""
    return sum((t - p) ** 2 for t, p in zip(y_true, y_pred)) / len(y_true)

def rmse(y_true, y_pred):
    """均方根误差"""
    return math.sqrt(mse(y_true, y_pred))

def mae(y_true, y_pred):
    """平均绝对误差"""
    return sum(abs(t - p) for t, p in zip(y_true, y_pred)) / len(y_true)

def r2(y_true, y_pred):
    """R² 决定系数"""
    y_mean = mean(y_true)
    ss_res = sum((t - p) ** 2 for t, p in zip(y_true, y_pred))
    ss_tot = sum((t - y_mean) ** 2 for t in y_true)
    return 1 - ss_res / ss_tot if ss_tot > 0 else 0

y_true_reg = [3, 5, 7, 9, 11]
y_pred_reg = [2.8, 5.2, 6.8, 9.1, 10.9]
print("MSE: {:.4f}".format(mse(y_true_reg, y_pred_reg)))
print("RMSE: {:.4f}".format(rmse(y_true_reg, y_pred_reg)))
print("MAE: {:.4f}".format(mae(y_true_reg, y_pred_reg)))
print("R²: {:.4f}".format(r2(y_true_reg, y_pred_reg)))

# --- 5.3 交叉验证 ---
print("\n--- 5.3 K折交叉验证 ---")

def k_fold_cv(X, y, k=5):
    """K折交叉验证数据划分"""
    n = len(X)
    fold_size = n // k
    folds = []
    for i in range(k):
        start = i * fold_size
        end = start + fold_size if i < k - 1 else n
        val_idx = list(range(start, end))
        train_idx = list(range(0, start)) + list(range(end, n))
        folds.append((train_idx, val_idx))
    return folds

folds = k_fold_cv(list(range(20)), list(range(20)), k=5)
print("5折交叉验证:")
for i, (train_idx, val_idx) in enumerate(folds):
    print(" Fold{}: 训练{}个, 验证{}个".format(i, len(train_idx), len(val_idx)))


# ============================================================
# 六、模型优化
# ============================================================

print("\n" + "=" * 60)
print("六、模型优化")
print("=" * 60)

# --- 6.1 正则化 ---
print("\n--- 6.1 正则化 ---")

"""
L1 正则化 (Lasso): 损失 + λ * Σ|w|
- 产生稀疏权重，可用于特征选择
- 部分权重变为0

L2 正则化 (Ridge): 损失 + λ * Σw²
- 权重衰减，防止过拟合
- 所有权重变小但不为0

ElasticNet: α * L1 + (1-α) * L2
"""
print("L1 (Lasso): 稀疏权重，特征选择")
print("L2 (Ridge): 权重衰减，防过拟合")

# --- 6.2 超参数调优 ---
print("\n--- 6.2 超参数调优 ---")

def grid_search(param_grid, evaluate_fn):
    """网格搜索"""
    import itertools
    keys = list(param_grid.keys())
    values = list(param_grid.values())
    best_score = -float('inf')
    best_params = None
    for combo in itertools.product(*values):
        params = dict(zip(keys, combo))
        score = evaluate_fn(params)
        if score > best_score:
            best_score = score
            best_params = params
    return best_params, best_score

# 示例
def dummy_eval(params):
    return -abs(params["lr"] - 0.01) + params["n_estimators"] * 0.001

best, score = grid_search(
    {"lr": [0.001, 0.01, 0.1], "n_estimators": [50, 100, 200]},
    dummy_eval
)
print("最佳参数: {}, 得分: {:.4f}".format(best, score))

# --- 6.3 集成学习 ---
print("\n--- 6.3 集成学习 ---")

"""
Bagging (装袋):
- 并行训练多个模型
- 投票/平均得到结果
- 代表: 随机森林

Boosting (提升):
- 串行训练，每个模型关注前一个的错误
- 加权组合
- 代表: AdaBoost, GBDT, XGBoost

Stacking (堆叠):
- 多个基模型 + 一个元模型
- 元模型学习如何组合基模型输出
"""
print("Bagging: 并行 + 投票（随机森林）")
print("Boosting: 串行 + 加权（XGBoost）")
print("Stacking: 基模型 + 元模型")

# 简单 Bagging 投票
class MajorityVote:
    def __init__(self, models):
        self.models = models

    def fit(self, X, y):
        for m in self.models:
            m.fit(X, y)

    def predict(self, X):
        from collections import Counter
        all_preds = [m.predict(X) for m in self.models]
        results = []
        for i in range(len(X)):
            votes = [all_preds[j][i] for j in range(len(self.models))]
            results.append(Counter(votes).most_common(1)[0][0])
        return results

# 使用 KNN、决策树、朴素贝叶斯做投票
vote_model = MajorityVote([
    KNN(k=3),
    DecisionTreeClassifier(max_depth=3),
    NaiveBayesClassifier(),
])
vote_model.fit(X_nb, y_nb)
print("集成投票结果: {}".format(vote_model.predict(X_nb)))


# ============================================================
# 七、深度学习基础
# ============================================================

print("\n" + "=" * 60)
print("七、深度学习基础")
print("=" * 60)

# --- 7.1 神经网络 ---
print("\n--- 7.1 神经网络（前馈） ---")

class NeuralNetwork:
    """简化版神经网络（2层，用于教学）"""
    def __init__(self, input_size, hidden_size, output_size, lr=0.1):
        self.lr = lr
        # 初始化权重
        random.seed(42)
        self.w1 = [[random.gauss(0, 1) for _ in range(input_size)]
            for _ in range(hidden_size)]
        self.b1 = [0.0] * hidden_size
        self.w2 = [[random.gauss(0, 1) for _ in range(hidden_size)]
            for _ in range(output_size)]
        self.b2 = [0.0] * output_size

    def _forward(self, x):
        """前向传播"""
        # 隐藏层
        self.z1 = [sum(w * xi for w, xi in zip(self.w1[j], x)) + self.b1[j]
            for j in range(len(self.w1))]
        self.a1 = [sigmoid(z) for z in self.z1]
        # 输出层
        self.z2 = [sum(w * ai for w, ai in zip(self.w2[j], self.a1)) + self.b2[j]
            for j in range(len(self.w2))]
        self.a2 = [sigmoid(z) for z in self.z2]
        return self.a2

    def fit(self, X, y, epochs=1000):
        for epoch in range(epochs):
            for i in range(len(X)):
                # 前向
                output = self._forward(X[i])
                # 反向传播（简化）
                target = y[i]
                # 输出层误差
                delta2 = [(output[j] - target[j]) * output[j] * (1 - output[j])
                    for j in range(len(output))]
                # 隐藏层误差
                delta1 = [sum(delta2[k] * self.w2[k][j] for k in range(len(delta2)))
                    * self.a1[j] * (1 - self.a1[j])
                    for j in range(len(self.a1))]
                # 更新权重
                for j in range(len(self.w2)):
                    for k in range(len(self.w2[j])):
                        self.w2[j][k] -= self.lr * delta2[j] * self.a1[k]
                        self.b2[j] -= self.lr * delta2[j]
                for j in range(len(self.w1)):
                    for k in range(len(self.w1[j])):
                        self.w1[j][k] -= self.lr * delta1[j] * X[i][k]
                        self.b1[j] -= self.lr * delta1[j]

    def predict(self, X):
        return [self._forward(x) for x in X]

# XOR 问题
X_nn = [[0, 0], [0, 1], [1, 0], [1, 1]]
y_nn = [[0], [1], [1], [0]]

nn = NeuralNetwork(input_size=2, hidden_size=4, output_size=1, lr=0.5)
nn.fit(X_nn, y_nn, epochs=5000)
print("XOR 预测:")
for x, y in zip(X_nn, y_nn):
    pred = nn._forward(x)
    print(" 输入{} -> 输出{:.4f} (目标{})".format(x, pred[0], y[0]))

# --- 7.2 激活函数 ---
print("\n--- 7.2 常用激活函数 ---")

def relu(x):
    """ReLU"""
    return max(0, x)

def leaky_relu(x, alpha=0.01):
    return x if x > 0 else alpha * x

def tanh(x):
    return math.tanh(x)

def softmax(values):
    """Softmax"""
    exp_values = [math.exp(v) for v in values]
    total = sum(exp_values)
    return [v / total for v in exp_values]

print("激活函数值:")
for x in [-2, -1, 0, 1, 2]:
    print(" x={}: ReLU={:.2f}, LReLU={:.2f}, tanh={:.4f}, sigmoid={:.4f}".format(
        x, relu(x), leaky_relu(x), tanh(x), sigmoid(x)))

print("\nSoftmax([1, 2, 3]): {}".format(
    [round(p, 4) for p in softmax([1, 2, 3])]))

# --- 7.3 损失函数 ---
print("\n--- 7.3 常用损失函数 ---")

def cross_entropy_loss(y_true, y_pred):
    """交叉熵损失"""
    eps = 1e-15
    return -sum(t * math.log(max(p, eps) if p > 0 else eps)
        for t, p in zip(y_true, y_pred) if t > 0) / len(y_true)

def hinge_loss(y_true, y_pred):
    """合页损失（SVM用）"""
    return sum(max(0, 1 - t * p) for t, p in zip(y_true, y_pred)) / len(y_true)

print("交叉熵: {:.4f}".format(cross_entropy_loss([1, 0, 0], [0.9, 0.05, 0.05])))
print("合页损失: {:.4f}".format(hinge_loss([1, -1, -1], [0.9, -0.5, -0.3])))

# --- 7.4 优化器 ---
print("\n--- 7.4 常用优化器 ---")

print("""
优化器:
SGD: 基础随机梯度下降
Momentum: SGD + 动量（惯性）
AdaGrad: 自适应学习率（累积梯度平方）
RMSprop: AdaGrad 改进（指数衰减平均）
Adam: Momentum + RMSprop（最常用）

学习率调度:
StepLR: 固定步长衰减
CosineAnnealing: 余弦退火
ReduceOnPlateau: 验证集不提升时衰减
Warmup: 先升温后降温
""")


# ============================================================
# 八、NLP 基础
# ============================================================

print("\n" + "=" * 60)
print("八、NLP 基础")
print("=" * 60)

# --- 8.1 文本预处理 ---
print("\n--- 8.1 文本预处理 ---")

import re

def tokenize(text):
    """分词"""
    return re.findall(r'\w+', text.lower())

def remove_stopwords(tokens, stopwords=None):
    """去除停用词"""
    default_stopwords = {"the", "a", "an", "is", "are", "was", "were",
        "in", "on", "at", "to", "for", "of", "and", "or"}
    stopwords = stopwords or default_stopwords
    return [t for t in tokens if t not in stopwords]

text = "The quick brown fox jumps over the lazy dog"
tokens = tokenize(text)
print("原文: {}".format(text))
print("分词: {}".format(tokens))
print("去停用词: {}".format(remove_stopwords(tokens)))

# --- 8.2 词袋模型 ---
print("\n--- 8.2 词袋模型 ---")

def bag_of_words(docs):
    """词袋模型"""
    vocab = set()
    for doc in docs:
        vocab.update(tokenize(doc))
    vocab = sorted(vocab)
    vectors = []
    for doc in docs:
        tokens = tokenize(doc)
        vector = [tokens.count(word) for word in vocab]
        vectors.append(vector)
    return vectors, vocab

docs = ["the cat sat on the mat", "the dog sat on the log"]
vectors, vocab = bag_of_words(docs)
print("词表: {}".format(vocab))
for i, vec in enumerate(vectors):
    print("文档{}: {}".format(i, dict(zip(vocab, vec))))

# --- 8.3 TF-IDF ---
print("\n--- 8.3 TF-IDF ---")

def tf_idf(docs):
    """TF-IDF"""
    tokenized = [tokenize(doc) for doc in docs]
    # 词表
    vocab = sorted(set(w for doc in tokenized for w in doc))
    n_docs = len(docs)

    # IDF
    idf = {}
    for word in vocab:
        df = sum(1 for doc in tokenized if word in doc)
        idf[word] = math.log((n_docs + 1) / (df + 1)) + 1

    # TF-IDF
    results = []
    for doc_tokens in tokenized:
        tf = {}
        for word in doc_tokens:
            tf[word] = tf.get(word, 0) + 1
        total = len(doc_tokens) if doc_tokens else 1
        vector = {word: (tf.get(word, 0) / total) * idf[word] for word in vocab}
        results.append(vector)
    return results, vocab

tfidf_vectors, vocab = tf_idf(docs)
print("TF-IDF:")
for i, vec in enumerate(tfidf_vectors):
    non_zero = {k: round(v, 3) for k, v in vec.items() if v > 0}
    print(" 文档{}: {}".format(i, non_zero))

# --- 8.4 文本相似度 ---
print("\n--- 8.4 文本相似度 ---")

def jaccard_similarity(set1, set2):
    """Jaccard 相似度"""
    intersection = set1 & set2
    union = set1 | set2
    return len(intersection) / len(union) if union else 0

def cosine_similarity(vec1, vec2):
    """余弦相似度"""
    dot = sum(a * b for a, b in zip(vec1, vec2))
    norm1 = math.sqrt(sum(a * a for a in vec1))
    norm2 = math.sqrt(sum(b * b for b in vec2))
    return dot / (norm1 * norm2) if norm1 > 0 and norm2 > 0 else 0

s1 = {"cat", "sat", "mat"}
s2 = {"cat", "sat", "log"}
print("Jaccard相似度: {:.4f}".format(jaccard_similarity(s1, s2)))

vec1 = [1, 2, 3]
vec2 = [2, 4, 6]
print("余弦相似度 [1,2,3] vs [2,4,6]: {:.4f}".format(cosine_similarity(vec1, vec2)))


# ============================================================
# 九、CV 基础
# ============================================================

print("\n" + "=" * 60)
print("九、CV 基础（概念）")
print("=" * 60)

print("""
计算机视觉核心任务:
1. 图像分类: 这是什么?
2. 目标检测: 有什么? 在哪里?
3. 语义分割: 每个像素属于什么类别?
4. 实例分割: 每个物体实例的像素级分割
5. 关键点检测: 人脸/人体关键点

常用模型:
分类: ResNet, VGG, MobileNet, EfficientNet
检测: YOLO, SSD, Faster R-CNN
分割: U-Net, Mask R-CNN, DeepLab
生成: GAN, VAE, Diffusion
ViT: Vision Transformer (近年主流)

图像预处理:
- 缩放/裁剪
- 归一化 (像素值/255 → [0,1])
- 标准化 (减均值除标准差)
- 数据增强 (翻转、旋转、色彩抖动)

特征提取:
传统: SIFT, SURF, HOG, Haar
深度: CNN 卷积层自动提取
""")


# ============================================================
# 十、ML 工程化
# ============================================================

print("\n" + "=" * 60)
print("十、ML 工程化")
print("=" * 60)

# --- 10.1 模型持久化 ---
print("\n--- 10.1 模型持久化 ---")

import pickle

class ModelRegistry:
    """模型注册表"""
    def __init__(self):
        self._models = {}

    def register(self, name, model, version="1.0", metrics=None):
        self._models[name] = {
            "model": model,
            "version": version,
            "metrics": metrics or {},
            "created_at": "2024-01-01",
        }

    def get(self, name):
        return self._models.get(name)

    def list_models(self):
        return {name: {"version": v["version"], "metrics": v["metrics"]}
            for name, v in self._models.items()}

    def save(self, filepath):
        with open(filepath, 'wb') as f:
            pickle.dump(self._models, f)

    def load(self, filepath):
        with open(filepath, 'rb') as f:
            self._models = pickle.load(f)

registry = ModelRegistry()
knn_model = KNN(k=3)
knn_model.fit(X_nb, y_nb)
registry.register("knn_fruit", knn_model, metrics={"accuracy": 0.85})
print("注册的模型: {}".format(registry.list_models()))

# --- 10.2 特征管道 ---
print("\n--- 10.2 特征处理管道 ---")

class FeaturePipeline:
    """特征处理管道"""
    def __init__(self, steps=None):
        self.steps = steps or []

    def add_step(self, name, func):
        self.steps.append((name, func))

    def fit(self, X):
        for name, func in self.steps:
            if hasattr(func, 'fit'):
                func.fit(X)
        return self

    def transform(self, X):
        result = X
        for name, func in self.steps:
            result = func(result) if callable(func) else func.transform(result)
        return result

    def fit_transform(self, X):
        self.fit(X)
        return self.transform(X)

# 使用管道
class StandardScaler:
    def __init__(self):
        self.mean_ = None
        self.std_ = None
    def fit(self, X):
        self.mean_ = [mean(col) for col in zip(*X)]
        self.std_ = [std_dev(col) for col in zip(*X)]
        return self
    def transform(self, X):
        result = []
        for row in X:
            result.append([(x - m) / (s if s > 0 else 1)
                for x, m, s in zip(row, self.mean_, self.std_)])
        return result

scaler = StandardScaler()
scaler.fit(X_kmeans)
scaled = scaler.transform(X_kmeans)
print("标准化后第一行: {}".format([round(x, 4) for x in scaled[0]]))

# --- 10.3 A/B 测试 ---
print("\n--- 10.3 A/B 测试（概念） ---")

print("""
A/B 测试流程:
1. 定义指标（点击率、转化率等）
2. 随机分组: 控制组(A) vs 实验组(B)
3. 运行实验，收集数据
4. 统计检验 (t-test / chi-square)
5. 判断显著性 (p < 0.05)
6. 决策: 推广或放弃

注意事项:
- 样本量计算 (power analysis)
- 实验时长 (避免周期性偏差)
- 分组均衡 (用户特征均衡)
""")

# --- 10.4 MLOps ---
print("\n--- 10.4 MLOps 概念 ---")

print("""
MLOps = ML + DevOps

核心环节:
1. 数据版本管理: DVC, Pachyderm
2. 实验追踪: MLflow, Weights & Biases
3. 模型注册: MLflow Model Registry
4. 模型服务: FastAPI, BentoML, TorchServe
5. 监控: 数据漂移检测、性能监控
6. CI/CD: 自动化训练 → 评估 → 部署
7. 特征存储: Feast, Tecton

常用工具:
MLflow: 实验追踪 + 模型管理
Kubeflow: K8s 上的 ML 平台
Airflow: 工作流调度
DVC: 数据版本控制
Weights & Biases: 实验可视化
""")


# ============================================================
# 十一、最佳实践总结
# =========================================

print("\n" + "=" * 60)
print ("XI. Summary of Best Practices")
print("=" * 60)
print("""
机器学习项目流程:
  1. 问题定义: 明确目标（分类/回归/聚类?）
  2. 数据收集: 获取训练数据
  3. EDA: 探索性数据分析
  4. 数据清洗: 处理缺失值、异常值
  5. 特征工程: 编码、标准化、特征选择
  6. 模型选择: 基线模型 → 复杂模型
  7. 训练: 交叉验证
  8. 调优: 网格搜索/贝叶斯优化
  9. 评估: 多指标综合评估
  10. 部署: API 服务 + 监控

常见陷阱:
  - 数据泄露: 测试信息泄露到训练
  - 过拟合: 训练好但泛化差
  - 欠拟合: 模型太简单
  - 类别不平衡: 少数类被忽略
  - 数据漂移: 线上数据分布变化

防过拟合方法:
  1. 增加数据
  2. 正则化 (L1/L2)
  3. Dropout
  4. Early Stopping
  5. 数据增强
  6. Batch Normalization
  7. 降低模型复杂度

学习路线:
  入门: scikit-learn → 基础算法
  进阶: PyTorch/TensorFlow → 深度学习
  应用: NLP (HuggingFace) / CV (OpenCV)
  工程: MLflow → 模型管理 → 部署
  前沿: Transformer → 大模型 (GPT/BERT)

常用库速查:
  数据处理: numpy, pandas
  传统ML:   scikit-learn
  深度学习: PyTorch, TensorFlow
  NLP:     transformers, NLTK, spaCy
  CV:      OpenCV, Pillow, Albumentations
  可视化:  matplotlib, seaborn, plotly
  实验管理: MLflow, W&B
""")

print("=" * 60)
print("机器学习完整学习指南 - 全部内容执行完毕！")
print("=" * 60)
