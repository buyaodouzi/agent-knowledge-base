# -*- coding: utf-8 -*-
"""
向量数据库专项完整学习指南
从 Embedding 原理到生产级向量检索系统

对应总纲(0.py) 二十(B5): 向量数据库 + C1(RAG) 检索层

目录:
一、向量数据库基础
二、Embedding 深入
三、相似度度量
四、精确检索（暴力搜索）
五、近似最近邻算法（ANN）
六、向量索引实现
七、混合检索（BM25 + Vector + Rerank）
八、主流向量数据库对比与选型
九、生产级架构与实践
十、与 RAG 系统集成
十一、最佳实践总结

兼容性说明:
- 目标 Python 版本: 3.6.8
- 全部使用标准库实现核心算法，无第三方依赖
- 实际使用: pip install chromadb faiss-cpu pymilvus numpy
"""

import math
import random
import time
import json
import heapq
from collections import defaultdict, Counter

# ============================================================
# 一、向量数据库基础
# ============================================================

print("=" * 60)
print("一、向量数据库基础")
print("=" * 60)

print("""
向量数据库 (Vector Database):
专门用于存储、索引和检索高维向量的数据库系统

为什么需要向量数据库?
传统数据库: 精确匹配查询 (WHERE id = 100)
向量数据库: 相似度查询 (找到和查询向量最接近的 Top-K)

┌─────────────┐ ┌──────────────┐
│ 查询文本 │ → Embed │ 查询向量 │
│ "如何投资" │ │ [0.12, ...] │
└─────────────┘ └──────┬───────┘
│
↓
┌──────────────────────┐
│ 向量数据库 │
│ ┌──┐ ┌──┐ ┌──┐ │
│ │v1│ │v2│ │v3│ ... │
│ └──┘ └──┘ └──┘ │
│ 相似度计算 + 排序 │
└──────────┬───────────┘
│
↓
┌──────────────────────┐
│ Top-K 最相似结果 │
│ 1. "基金投资策略" 0.92│
│ 2. "理财产品推荐" 0.85│
│ 3. "股票入门指南" 0.78│
└──────────────────────┘

核心概念:
- 向量 (Vector): 高维浮点数数组，如 [0.12, 0.45, ...] (通常 384~3072 维)
- 嵌入 (Embedding): 将文本/图片/音频转为向量的过程
- 相似度 (Similarity): 衡量两个向量接近程度的指标
- 最近邻 (NN): 与查询向量最相似的向量
- ANN (Approximate Nearest Neighbor): 近似最近邻，用精度换速度
- Top-K 检索: 返回最相似的 K 个结果
- 索引 (Index): 加速向量检索的数据结构
- 元数据过滤 (Metadata Filtering): 先按属性过滤再做向量检索

向量数据库 vs 传统数据库:
┌────────────┬──────────────────────┬──────────────────────┐
│ 维度 │ 传统数据库 │ 向量数据库 │
├────────────┼──────────────────────┼──────────────────────┤
│ 存储内容 │ 结构化数据 (表/行/列) │ 高维向量 + 元数据 │
│ 查询方式 │ SQL 精确匹配 │ 相似度 Top-K 检索 │
│ 索引类型 │ B-Tree, Hash, 全文索引 │ HNSW, IVF, PQ │
│ 查询结果 │ 精确匹配的记录 │ 相似度排序的结果列表 │
│ 性能瓶颈 │ 磁盘 I/O │ CPU 计算 (距离计算) │
│ 典型场景 │ 用户查询, 订单查询 │ 语义搜索, 推荐系统 │
└────────────┴──────────────────────┴──────────────────────┘
""")


# ============================================================
# 二、Embedding 深入
# ============================================================

print("=" * 60)
print("二、Embedding 深入")
print("=" * 60)

# --- 2.1 Embedding 原理 ---
print("\n--- 2.1 Embedding 原理 ---")

print("""
Embedding (嵌入):
将离散对象（文本/图片/用户/商品）映射为连续稠密向量

"猫" → [0.12, 0.85, 0.33, ...] (768维)
"狗" → [0.15, 0.82, 0.30, ...] (768维) ← 和"猫"很接近
"汽车" → [0.91, 0.05, 0.70, ...] (768维) ← 和"猫"很远

为什么有效?
- 语义相近 → 向量空间距离近
- 向量运算有意义: king - man + woman ≈ queen
- 固定维度: 不同长度输入 → 相同维度输出

Embedding 模型演进:
Word2Vec (2013) → 词级别，静态向量
GloVe (2014) → 词级别，全局统计
BERT (2018) → 句子级别，动态向量
Sentence-BERT → 句子嵌入专用
text-embedding → OpenAI 商用 API
BGE / m3e → 中文优化开源模型
E5 / GTE → 多语言通用嵌入

常见模型参数:
┌────────────────────────┬────────┬──────────┬──────────┐
│ 模型 │ 维度 │ 语言 │ 开源 │
├────────────────────────┼────────┼──────────┼──────────┤
│ all-MiniLM-L6-v2 │ 384 │ 英文 │ 是 │
│ all-mpnet-base-v2 │ 768 │ 英文 │ 是 │
│ bge-large-zh-v1.5 │ 1024 │ 中文 │ 是 │
│ m3e-base │ 768 │ 中文 │ 是 │
│ multilingual-e5-large │ 1024 │ 多语言 │ 是 │
│ text-embedding-3-small │ 1536 │ 多语言 │ API │
│ text-embedding-3-large │ 3072 │ 多语言 │ API │
└────────────────────────┴────────┴──────────┴──────────┘
""")

# --- 2.2 模拟 Embedding 生成 ---
print("--- 2.2 模拟 Embedding 生成 ---")

def mock_embedding(text, dim=128):
    """模拟 Embedding 生成（基于文本哈希的伪向量）

实际使用: from sentence_transformers import SentenceTransformer
model = SentenceTransformer('all-MiniLM-L6-v2')
vector = model.encode('Hello')
"""
    random.seed(hash(text) & 0xFFFFFFFF)
    return [random.gauss(0, 1) for _ in range(dim)]

def l2_normalize(vec):
    """L2 归一化: 使向量长度为1，便于余弦相似度计算"""
    norm = math.sqrt(sum(x * x for x in vec))
    if norm == 0:
        return [0.0] * len(vec)
    return [x / norm for x in vec]

texts = ["基金投资策略", "股票投资方法", "美食烹饪指南"]
print("模拟 Embedding（128维，归一化后）:")
for t in texts:
    vec = l2_normalize(mock_embedding(t, 128))
    print(" '{}': [{:.4f}, {:.4f}, {:.4f}, ...] ({}维)".format(
        t, vec[0], vec[1], vec[2], len(vec)))

# --- 2.3 Embedding 质量评估 ---
print("\n--- 2.3 Embedding 质量评估 ---")

class EmbeddingEvaluator:
    """Embedding 质量评估"""

    @staticmethod
    def cosine_sim(v1, v2):
        dot = sum(a * b for a, b in zip(v1, v2))
        n1 = math.sqrt(sum(a * a for a in v1))
        n2 = math.sqrt(sum(b * b for b in v2))
        return dot / (n1 * n2) if n1 > 0 and n2 > 0 else 0

    @staticmethod
    def evaluate_pairs(embeddings, positive_pairs, negative_pairs):
        """评估正例对和负例对的相似度分布"""
        pos_scores = [EmbeddingEvaluator.cosine_sim(
            embeddings[a], embeddings[b]) for a, b in positive_pairs]
        neg_scores = [EmbeddingEvaluator.cosine_sim(
            embeddings[a], embeddings[b]) for a, b in negative_pairs]

        pos_mean = sum(pos_scores) / len(pos_scores) if pos_scores else 0
        neg_mean = sum(neg_scores) / len(neg_scores) if neg_scores else 0

        return {
            "positive_mean": pos_mean,
            "negative_mean": neg_mean,
            "separation": pos_mean - neg_mean,
            "quality": "良好" if pos_mean - neg_mean > 0.3 else "待优化"
        }

# 模拟评估
sample_embeddings = {
    "投资": l2_normalize(mock_embedding("投资", 64)),
    "理财": l2_normalize(mock_embedding("理财", 64)),
    "烹饪": l2_normalize(mock_embedding("烹饪", 64)),
    "做菜": l2_normalize(mock_embedding("做菜", 64)),
}
result = EmbeddingEvaluator.evaluate_pairs(
    sample_embeddings,
    positive_pairs=[("投资", "理财"), ("烹饪", "做菜")],
    negative_pairs=[("投资", "烹饪"), ("理财", "做菜")]
)
print("Embedding 质量评估: {}".format(result))


# ============================================================
# 三、相似度度量
# ============================================================

print("\n" + "=" * 60)
print("三、相似度度量")
print("=" * 60)

class SimilarityMetrics:
    """相似度/距离度量集合"""

    @staticmethod
    def cosine_similarity(v1, v2):
        """余弦相似度 (Cosine Similarity)
值域: [-1, 1], 越大越相似
最常用，关注方向而非大小
"""
        dot = sum(a * b for a, b in zip(v1, v2))
        n1 = math.sqrt(sum(a * a for a in v1))
        n2 = math.sqrt(sum(b * b for b in v2))
        return dot / (n1 * n2) if n1 > 0 and n2 > 0 else 0

    @staticmethod
    def euclidean_distance(v1, v2):
        """欧氏距离 (L2 Distance)
值域: [0, +∞), 越小越相似
关注绝对距离
"""
        return math.sqrt(sum((a - b) ** 2 for a, b in zip(v1, v2)))

    @staticmethod
    def manhattan_distance(v1, v2):
        """曼哈顿距离 (L1 Distance)
值域: [0, +∞), 越小越相似
"""
        return sum(abs(a - b) for a, b in zip(v1, v2))

    @staticmethod
    def dot_product(v1, v2):
        """点积 (Inner Product)
值域: (-∞, +∞), 越大越相似
归一化后等价于余弦相似度
"""
        return sum(a * b for a, b in zip(v1, v2))

    @staticmethod
    def jaccard_similarity(v1, v2):
        """Jaccard 相似度（用于集合或二值向量）
值域: [0, 1], 越大越相似
"""
        s1 = set(v1)
        s2 = set(v2)
        intersection = len(s1 & s2)
        union = len(s1 | s2)
        return intersection / union if union > 0 else 0

    @staticmethod
    def hamming_distance(v1, v2):
        """汉明距离（用于二值向量）"""
        return sum(1 for a, b in zip(v1, v2) if a != b)

# 对比测试
v1 = [1.0, 2.0, 3.0, 4.0]
v2 = [1.1, 2.1, 2.9, 4.1] # 和 v1 很接近
v3 = [4.0, 3.0, 2.0, 1.0] # 和 v1 方向不同

print("v1 = {}".format(v1))
print("v2 = {} (接近v1)".format(v2))
print("v3 = {} (方向不同)".format(v3))
print("")
print(" v1 vs v2 v1 vs v3")
print("余弦相似度: {:.4f} {:.4f}".format(
    SimilarityMetrics.cosine_similarity(v1, v2),
    SimilarityMetrics.cosine_similarity(v1, v3)))
print("欧氏距离: {:.4f} {:.4f}".format(
    SimilarityMetrics.euclidean_distance(v1, v2),
    SimilarityMetrics.euclidean_distance(v1, v3)))
print("曼哈顿距离: {:.4f} {:.4f}".format(
    SimilarityMetrics.manhattan_distance(v1, v2),
    SimilarityMetrics.manhattan_distance(v1, v3)))
print("点积: {:.4f} {:.4f}".format(
    SimilarityMetrics.dot_product(v1, v2),
    SimilarityMetrics.dot_product(v1, v3)))

print("""
选择建议:
┌──────────────┬────────────────────────────────────┐
│ 度量方式 │ 适用场景 │
├──────────────┼────────────────────────────────────┤
│ 余弦相似度 │ 文本语义搜索（最常用） │
│ 欧氏距离 │ 图像/音频特征, 位置数据 │
│ 点积 │ 归一化向量 = 余弦，未归一化关注大小 │
│ 曼哈顿距离 │ 稀疏特征, 高维二值向量 │
│ 汉明距离 │ 二值向量, 哈希签名 │
│ Jaccard │ 集合相似度, 标签匹配 │
└──────────────┴────────────────────────────────────┘
""")


# ============================================================
# 四、精确检索（暴力搜索）
# ============================================================

print("=" * 60)
print("四、精确检索（暴力搜索）")
print("=" * 60)

print("""
暴力搜索 (Brute Force / Flat Search):
遍历所有向量，计算相似度，排序取 Top-K

优点: 100% 精确，无精度损失
缺点: O(N * D) 时间复杂度，数据量大时不可接受

适用场景: 小数据集 (<10万), 基准对比, 精确性要求高

FAISS 中的对应索引: IndexFlatL2, IndexFlatIP
""")

class BruteForceSearch:
    """精确暴力搜索"""

    def __init__(self, metric="cosine"):
        self.metric = metric
        self.vectors = []
        self.metadata = []

    def add(self, vector, meta=None):
        """添加向量"""
        idx = len(self.vectors)
        if self.metric == "cosine":
            vector = l2_normalize(vector) # 预归一化
        self.vectors.append(vector)
        self.metadata.append(meta or {})
        return idx

    def add_batch(self, vectors, metas=None):
        """批量添加"""
        metas = metas or [{} for _ in vectors]
        for v, m in zip(vectors, metas):
            self.add(v, m)

    def search(self, query_vector, top_k=5, filter_fn=None):
        """精确检索 Top-K"""
        if self.metric == "cosine":
            query_vector = l2_normalize(query_vector)

        scores = []
        for i, vec in enumerate(self.vectors):
            # 元数据过滤
            if filter_fn and not filter_fn(self.metadata[i]):
                continue
            if self.metric == "cosine":
                score = SimilarityMetrics.cosine_similarity(query_vector, vec)
            elif self.metric == "euclidean":
                score = -SimilarityMetrics.euclidean_distance(query_vector, vec)
            elif self.metric == "dot":
                score = SimilarityMetrics.dot_product(query_vector, vec)
            else:
                score = SimilarityMetrics.cosine_similarity(query_vector, vec)
            scores.append((i, score))

        scores.sort(key=lambda x: -x[1])
        results = []
        for idx, score in scores[:top_k]:
            results.append({
                "id": idx,
                "score": round(score, 6),
                "metadata": self.metadata[idx]
            })
        return results

# 构建测试数据
print("--- 暴力搜索测试 ---")
random.seed(42)
db = BruteForceSearch(metric="cosine")
for i in range(200):
    vec = [random.gauss(0, 1) for _ in range(64)]
    meta = {"category": random.choice(["科技", "金融", "医疗"]),
        "doc_id": i}
    db.add(vec, meta)

query = [random.gauss(0, 1) for _ in range(64)]
start = time.time()
results = db.search(query, top_k=5)
elapsed = time.time() - start

print("数据库大小: 200 条向量 (64维)")
print("检索耗时: {:.4f}ms".format(elapsed * 1000))
for r in results:
    print(" #{} 得分: {} 元数据: {}".format(r["id"], r["score"], r["metadata"]))

# 带过滤的检索
print("\n带过滤检索 (只搜金融类):")
start = time.time()
results = db.search(query, top_k=5,
    filter_fn=lambda m: m["category"] == "金融")
elapsed = time.time() - start
print("检索耗时: {:.4f}ms".format(elapsed * 1000))
for r in results:
    print(" #{} 得分: {} 类别: {}".format(r["id"], r["score"], r["metadata"]["category"]))

# 性能基准
print("\n--- 性能基准 ---")
for size in [100, 500, 1000]:
    db_bench = BruteForceSearch(metric="cosine")
    for _ in range(size):
        db_bench.add([random.gauss(0, 1) for _ in range(64)])
    q = [random.gauss(0, 1) for _ in range(64)]
    start = time.time()
    db_bench.search(q, top_k=10)
    elapsed = time.time() - start
    print(" N={:>5}, D=64, TopK=10: {:.2f}ms".format(size, elapsed * 1000))


# ============================================================
# 五、近似最近邻算法（ANN）
# ============================================================

print("\n" + "=" * 60)
print("五、近似最近邻算法（ANN）")
print("=" * 60)

print("""
ANN (Approximate Nearest Neighbor):
用少量精度损失换取巨大速度提升

权衡三角: 精度 ←→ 速度 ←→ 内存

┌─────────┬──────────┬──────────┬────────┬──────────┐
│ 算法 │ 查询速度 │ 召回率 │ 内存 │ 构建时间 │
├─────────┼──────────┼──────────┼────────┼──────────┤
│ 暴力搜索 │ 慢 O(N) │ 100% │ 低 │ 无 │
│ HNSW │ 极快 │ 95%+ │ 高 │ 中 │
│ IVF │ 快 │ 90%+ │ 低 │ 快 │
│ IVF+PQ │ 很快 │ 85%+ │ 很低 │ 中 │
│ LSH │ 快 │ 80%+ │ 中 │ 快 │
│ ANNOY │ 快 │ 90%+ │ 中 │ 中 │
└─────────┴──────────┴──────────┴────────┴──────────┘
""")

# --- 5.1 HNSW (Hierarchical Navigable Small World) ---
print("--- 5.1 HNSW 算法 ---")

print("""
HNSW (分层可导航小世界图):
构建多层图结构，上层稀疏快速定位，下层密集精确搜索

[x] Layer 2: ───────────── (稀疏, 大跨度)
/ \
[x] Layer 1: ──────────── (中等密度)
| | |
[x] Layer 0: ───────── (全部节点, 密集)

搜索流程:
1. 从顶层入口点开始
2. 在当前层做贪心搜索 (跳到更近的邻居)
3. 找到局部最近点后，下降到下一层
4. 在 Layer 0 做精细搜索，返回 Top-K

关键参数:
- M: 每个节点的邻居数 (通常 16~48)
- ef_construction: 构建时搜索宽度 (通常 200~500)
- ef_search: 查询时搜索宽度 (通常 50~200, 越大越精确越慢)

优点: 查询极快, 召回率高 (>95%)
缺点: 内存占用大 (存储图结构), 构建慢
适用: 中等规模 (百万级), 高精度要求

FAISS: IndexHNSWFlat
Milvus: HNSW 索引
Chroma: 默认使用 HNSW
""")

class SimpleHNSW:
    """简化版 HNSW 索引（教学示例）"""

    def __init__(self, dim, M=16, ef_construction=200, ef_search=50):
        self.dim = dim
        self.M = M
        self.ef_construction = ef_construction
        self.ef_search = ef_search
        self.vectors = []
        self.metadata = []
        self.graph = [] # 邻接表
        self.levels = [] # 每个节点的层级
        self.entry_point = None
        self.max_level = -1

    def _random_level(self):
        """随机分配层级（指数衰减）"""
        level = 0
        while random.random() < 0.5 and level < 10:
            level += 1
        return level

    def _distance(self, v1, v2):
        return -SimilarityMetrics.cosine_similarity(v1, v2)

    def add(self, vector, meta=None):
        """添加向量到图中"""
        idx = len(self.vectors)
        self.vectors.append(vector)
        self.metadata.append(meta or {})
        level = self._random_level()
        self.levels.append(level)
        self.graph.append(set())

        if self.entry_point is None:
            self.entry_point = idx
            self.max_level = level
            return idx

        # 在每一层搜索最近邻居并连接
        current = self.entry_point
        for l in range(self.max_level, -1, -1):
            # 贪心搜索找到当前层最近点
            current = self._search_layer(vector, current, 1, l)[0][0]

            # 如果新节点在这一层, 建立连接
            if l <= level:
                neighbors = self._search_layer(vector, current, self.M, l)
                for n_idx, _ in neighbors[:self.M]:
                    self.graph[idx].add(n_idx)
                    self.graph[n_idx].add(idx)

        if level > self.max_level:
            self.entry_point = idx
            self.max_level = level

        return idx

    def _search_layer(self, query, entry_point, ef, layer):
        """在某一层搜索"""
        visited = {entry_point}
        candidates = [(self._distance(query, self.vectors[entry_point]), entry_point)]
        heapq.heapify(candidates)
        results = []

        while candidates and len(results) < ef:
            dist, node = heapq.heappop(candidates)
            results.append((node, -dist))

            for neighbor in self.graph[node]:
                if self.levels[neighbor] >= layer and neighbor not in visited:
                    visited.add(neighbor)
                    d = self._distance(query, self.vectors[neighbor])
                    heapq.heappush(candidates, (d, neighbor))

            return sorted(results, key=lambda x: -x[1]) # 按相似度降序

    def search(self, query, top_k=5):
        """搜索"""
        if self.entry_point is None:
            return []

        current = self.entry_point
        # 从顶层向下搜索
        for l in range(self.max_level, 0, -1):
            current = self._search_layer(query, current, 1, l)[0][0]

        # 在 Layer 0 做精细搜索
        results = self._search_layer(query, current, max(self.ef_search, top_k), 0)

        return [{"id": idx, "score": round(score, 6),
            "metadata": self.metadata[idx]}
            for idx, score in results[:top_k]]

# 测试 HNSW
print("HNSW 索引测试:")
random.seed(42)
hnsw = SimpleHNSW(dim=64, M=8, ef_construction=100, ef_search=30)
for i in range(50):
    vec = [random.gauss(0, 1) for _ in range(64)]
    hnsw.add(vec, {"id": i})

q = [random.gauss(0, 1) for _ in range(64)]
start = time.time()
hnsw_results = hnsw.search(q, top_k=5)
elapsed = time.time() - start
print(" HNSW 检索耗时: {:.4f}ms".format(elapsed * 1000))
for r in hnsw_results:
    print(" #{} 得分: {}".format(r["id"], r["score"]))

# --- 5.2 IVF (Inverted File Index) ---
print("\n--- 5.2 IVF 算法 ---")

print("""
IVF (倒排文件索引):
先聚类分桶，查询时只搜索最近的几个桶

训练阶段:
1. K-Means 聚类: 将所有向量分为 nlist 个簇
2. 记录每个簇的中心点和成员列表

查询阶段:
1. 计算查询向量到所有簇中心的距离
2. 选取最近的 nprobe 个簇
3. 只在这些簇内做暴力搜索

┌──────────────────────────────────┐
[x] │ 簇1 () 簇2 () 簇3 ()│
│ ↑ ↑ │
│ 中心 中心 │
│ │
│ 查询 → 找最近 nprobe=2 个簇 │
│ → 只搜簇1和簇2, 跳过簇3 │
└──────────────────────────────────┘

关键参数:
- nlist: 簇的数量 (通常 sqrt(N) ~ N/1000)
- nprobe: 查询时搜索的簇数 (越大越精确越慢)

优点: 内存效率好, 构建快
缺点: 召回率依赖 nprobe, 聚类质量影响检索
适用: 大规模数据, 可接受一定精度损失

FAISS: IndexIVFFlat, IndexIVFPQ
""")

class SimpleIVF:
    """简化版 IVF 索引"""

    def __init__(self, dim, nlist=100, nprobe=10):
        self.dim = dim
        self.nlist = nlist
        self.nprobe = nprobe
        self.centroids = []
        self.inverted_lists = [] # 每个簇的向量列表
        self.all_vectors = []
        self.all_metadata = []

    def _kmeans(self, vectors, k, max_iter=20):
        """简化 K-Means"""
        if len(vectors) < k:
            k = len(vectors)

        # 随机选中心
        random.seed(42)
        indices = random.sample(range(len(vectors)), k)
        centroids = [list(vectors[i]) for i in indices]

        for _ in range(max_iter):
            # 分配到最近中心
            clusters = defaultdict(list)
            for i, v in enumerate(vectors):
                dists = [SimilarityMetrics.euclidean_distance(v, c) for c in centroids]
                closest = dists.index(min(dists))
                clusters[closest].append(i)

            # 更新中心
            changed = False
            for c_idx in range(k):
                if c_idx in clusters and clusters[c_idx]:
                    members = [vectors[i] for i in clusters[c_idx]]
                    new_centroid = [sum(col) / len(col) for col in zip(*members)]
                    if new_centroid != centroids[c_idx]:
                        changed = True
                        centroids[c_idx] = new_centroid

            if not changed:
                break

        return centroids

    def train(self, vectors):
        """训练索引（聚类）"""
        self.all_vectors = vectors
        self.centroids = self._kmeans(vectors, self.nlist)
        self.inverted_lists = [[] for _ in range(self.nlist)]

        for i, v in enumerate(vectors):
            dists = [SimilarityMetrics.euclidean_distance(v, c) for c in self.centroids]
            closest = dists.index(min(dists))
            self.inverted_lists[closest].append(i)

    def add(self, vector, meta=None):
        """添加单个向量"""
        idx = len(self.all_vectors)
        self.all_vectors.append(vector)
        self.all_metadata.append(meta or {})
        if self.centroids:
            dists = [SimilarityMetrics.euclidean_distance(vector, c) for c in self.centroids]
            closest = dists.index(min(dists))
            self.inverted_lists[closest].append(idx)

    def search(self, query, top_k=5):
        """搜索"""
        if not self.centroids:
            return []

        # 找最近的 nprobe 个簇
        centroid_dists = [SimilarityMetrics.euclidean_distance(query, c)
            for c in self.centroids]
        probe_clusters = sorted(range(len(self.centroids)),
            key=lambda i: centroid_dists[i])[:self.nprobe]

        # 在选定的簇内搜索
        candidates = []
        for cluster_idx in probe_clusters:
            for vec_idx in self.inverted_lists[cluster_idx]:
                if vec_idx < len(self.all_vectors):
                    score = SimilarityMetrics.cosine_similarity(
                        query, self.all_vectors[vec_idx])
                    candidates.append((vec_idx, score))

        candidates.sort(key=lambda x: -x[1])
        return [{"id": idx, "score": round(score, 6),
            "metadata": self.all_metadata[idx] if idx < len(self.all_metadata) else {}}
            for idx, score in candidates[:top_k]]

# 测试 IVF
print("IVF 索引测试:")
random.seed(42)
test_vectors = [[random.gauss(0, 1) for _ in range(64)] for _ in range(200)]
ivf = SimpleIVF(dim=64, nlist=20, nprobe=5)
ivf.train(test_vectors)
for i, v in enumerate(test_vectors):
    ivf.all_metadata.append({"id": i})

q = [random.gauss(0, 1) for _ in range(64)]
start = time.time()
ivf_results = ivf.search(q, top_k=5)
elapsed = time.time() - start
print(" IVF 检索耗时: {:.4f}ms".format(elapsed * 1000))
for r in ivf_results:
    print(" #{} 得分: {}".format(r["id"], r["score"]))

# --- 5.3 PQ (Product Quantization) ---
print("\n--- 5.3 PQ 乘积量化 ---")

print("""
PQ (Product Quantization):
将高维向量拆分为子向量，每个子向量独立量化压缩

原始向量 (128维):
[v1, v2, ..., v32 | v33, ..., v64 | v65, ..., v96 | v97, ..., v128]
子向量1 子向量2 子向量3 子向量4

每个子向量用 256 个码本量化:
子向量1 → 码本1 → 码字编号 (8 bit)
子向量2 → 码本2 → 码字编号 (8 bit)
...

压缩效果:
128维 float32 = 512 字节
PQ(m=8, k=256) = 8 字节 (压缩 64 倍!)

搜索时:
预计算查询向量到所有码字的距离表 (8 * 256 = 2048 次计算)
查表拼接得到近似距离 (8 次查表)

优点: 极低内存占用, 查询快
缺点: 精度损失较大 (通常配合 IVF 使用)
适用: 超大规模数据 (亿级), 内存受限场景

FAISS: IndexPQ, IndexIVFPQ
""")

class SimplePQ:
    """简化版乘积量化"""

    def __init__(self, dim, m=8, ksub=256):
        self.dim = dim
        self.m = m # 子量化器数量
        self.ksub = ksub # 每个子量化器的码本大小
        self.dsub = dim // m # 每个子向量维度
        self.codebooks = [] # m 个码本, 每个 ksub 个中心
        self.codes = [] # 每个向量的编码 (m 个码字编号)
        self.vectors = []
        self.metadata = []

    def train(self, vectors):
        """训练码本"""
        for sub_idx in range(self.m):
            start = sub_idx * self.dsub
            end = start + self.dsub
            sub_vectors = [v[start:end] for v in vectors]
            # K-Means 聚类生成码本
            k = min(self.ksub, len(sub_vectors))
            random.seed(42)
            indices = random.sample(range(len(sub_vectors)), k)
            centroids = [list(sub_vectors[i]) for i in indices]

            for _ in range(10):
                clusters = defaultdict(list)
                for i, sv in enumerate(sub_vectors):
                    dists = [SimilarityMetrics.euclidean_distance(sv, c) for c in centroids]
                    clusters[dists.index(min(dists))].append(i)
                for c_idx in range(k):
                    if c_idx in clusters and clusters[c_idx]:
                        members = [sub_vectors[i] for i in clusters[c_idx]]
                        centroids[c_idx] = [sum(col) / len(col) for col in zip(*members)]

            self.codebooks.append(centroids)

    def encode(self, vector):
        """编码向量: 每个子向量找最近的码字"""
        code = []
        for sub_idx in range(self.m):
            start = sub_idx * self.dsub
            end = start + self.dsub
            sub_vec = vector[start:end]
            dists = [SimilarityMetrics.euclidean_distance(sub_vec, c)
                for c in self.codebooks[sub_idx]]
            code.append(dists.index(min(dists)))
        return code

    def add(self, vector, meta=None):
        """添加向量（编码后存储）"""
        idx = len(self.vectors)
        self.vectors.append(vector)
        self.metadata.append(meta or {})
        self.codes.append(self.encode(vector))
        return idx

    def search(self, query, top_k=5):
        """搜索（使用 ADC - Asymmetric Distance Computation）"""
        # 预计算查询向量到所有码字的距离表
        dist_tables = []
        for sub_idx in range(self.m):
            start = sub_idx * self.dsub
            end = start + self.dsub
            sub_q = query[start:end]
            table = [SimilarityMetrics.euclidean_distance(sub_q, c)
                for c in self.codebooks[sub_idx]]
            dist_tables.append(table)

        # 计算近似距离
        candidates = []
        for i, code in enumerate(self.codes):
            approx_dist = sum(dist_tables[j][code[j]] for j in range(self.m))
            candidates.append((i, -approx_dist)) # 负距离作为分数

        candidates.sort(key=lambda x: -x[1])
        return [{"id": idx, "score": round(score, 6),
            "metadata": self.metadata[idx]}
            for idx, score in candidates[:top_k]]

# 测试 PQ
print("PQ 索引测试:")
random.seed(42)
pq = SimplePQ(dim=64, m=8, ksub=64) # 简化: ksub=64
train_vectors = [[random.gauss(0, 1) for _ in range(64)] for _ in range(200)]
pq.train(train_vectors)
for i, v in enumerate(train_vectors):
    pq.add(v, {"id": i})

q = [random.gauss(0, 1) for _ in range(64)]
start = time.time()
pq_results = pq.search(q, top_k=5)
elapsed = time.time() - start
print(" PQ 检索耗时: {:.4f}ms".format(elapsed * 1000))
print(" 原始向量大小: {} 字节".format(64 * 4))
print(" PQ编码大小: {} 字节 (压缩 {:.0f}倍)".format(
    8, (64 * 4) / 8))
for r in pq_results:
    print(" #{} 得分: {}".format(r["id"], r["score"]))

# --- 5.4 LSH (Locality-Sensitive Hashing) ---
print("\n--- 5.4 LSH 局部敏感哈希 ---")

print("""
LSH (局部敏感哈希):
相似的向量以高概率哈希到同一个桶

原理: 设计特殊的哈希函数，使得:
- 相似的向量 → 同一桶 (概率高)
- 不相似的向量 → 不同桶 (概率高)

随机投影法 (Random Projection):
1. 生成 D 个随机超平面
2. 向量在每个超平面的正/负侧 → 1/0
3. 拼接成哈希签名
4. 相似度高 → 签名相同位数多

优点: 构建简单, 可接受
缺点: 召回率较低, 调参困难
适用: 初筛, 去重场景

FAISS 不直接支持, 但有近似版本
Annoy (Spotify) 使用了类似思想
""")

class SimpleLSH:
    """简化版 LSH（随机投影）"""

    def __init__(self, dim, n_tables=5, n_bits=16):
        self.dim = dim
        self.n_tables = n_tables
        self.n_bits = n_bits
        self.hyperplanes = [] # 每个表的随机超平面
        self.hash_tables = [] # 每个表的桶
        self.vectors = []
        self.metadata = []

        random.seed(42)
        for _ in range(n_tables):
            planes = [[random.gauss(0, 1) for _ in range(dim)]
                for _ in range(n_bits)]
            self.hyperplanes.append(planes)
            self.hash_tables.append(defaultdict(list))

    def _hash(self, vector, table_idx):
        """计算哈希签名"""
        planes = self.hyperplanes[table_idx]
        bits = [1 if sum(v * p for v, p in zip(vector, plane)) > 0 else 0
            for plane in planes]
        # 转为整数
        hash_val = 0
        for b in bits:
            hash_val = (hash_val << 1) | b
        return hash_val

    def add(self, vector, meta=None):
        """添加向量"""
        idx = len(self.vectors)
        self.vectors.append(vector)
        self.metadata.append(meta or {})
        for t in range(self.n_tables):
            h = self._hash(vector, t)
            self.hash_tables[t][h].append(idx)
        return idx

    def search(self, query, top_k=5):
        """搜索"""
        # 收集所有表中相同桶的候选
        candidates = set()
        for t in range(self.n_tables):
            h = self._hash(query, t)
            candidates.update(self.hash_tables[t].get(h, []))

        # 在候选中做精确搜索
        scores = []
        for idx in candidates:
            score = SimilarityMetrics.cosine_similarity(
                query, self.vectors[idx])
            scores.append((idx, score))

        scores.sort(key=lambda x: -x[1])
        return [{"id": idx, "score": round(score, 6),
            "metadata": self.metadata[idx]}
            for idx, score in scores[:top_k]]

# 测试 LSH
print("LSH 索引测试:")
random.seed(42)
lsh = SimpleLSH(dim=64, n_tables=5, n_bits=16)
for i in range(200):
    vec = [random.gauss(0, 1) for _ in range(64)]
    lsh.add(vec, {"id": i})

q = [random.gauss(0, 1) for _ in range(64)]
start = time.time()
lsh_results = lsh.search(q, top_k=5)
elapsed = time.time() - start
print(" LSH 检索耗时: {:.4f}ms".format(elapsed * 1000))
print(" 候选数量: {}".format(
    len(set().union(*[set(lsh.hash_tables[t].get(lsh._hash(q, t), []))
        for t in range(lsh.n_tables)]))))
if lsh_results:
    for r in lsh_results:
        print(" #{} 得分: {}".format(r["id"], r["score"]))
else:
    print(" (无结果, 哈希桶为空)")

# --- 5.5 召回率对比 ---
print("\n--- 5.5 召回率对比 ---")

def compute_recall(approx_results, exact_results):
    """计算召回率"""
    approx_ids = set(r["id"] for r in approx_results)
    exact_ids = set(r["id"] for r in exact_results)
    if not exact_ids:
        return 1.0
    return len(approx_ids & exact_ids) / len(exact_ids)

# 生成测试数据
random.seed(42)
test_data = [[random.gauss(0, 1) for _ in range(64)] for _ in range(200)]
query_vec = [random.gauss(0, 1) for _ in range(64)]

# 精确搜索 (基准)
exact_db = BruteForceSearch(metric="cosine")
for i, v in enumerate(test_data):
    exact_db.add(v, {"id": i})
exact_results = exact_db.search(query_vec, top_k=10)

# IVF 搜索
ivf2 = SimpleIVF(dim=64, nlist=14, nprobe=5)
ivf2.train(test_data)
for i, v in enumerate(test_data):
    ivf2.all_metadata.append({"id": i})
ivf_results = ivf2.search(query_vec, top_k=10)

# 召回率
recall_ivf = compute_recall(ivf_results, exact_results)
print("IVF 召回率 (nlist=14, nprobe=5): {:.1f}%".format(recall_ivf * 100))

# 不同 nprobe 的召回率
print("\nnprobe 对 IVF 召回率的影响:")
for nprobe in [1, 3, 5, 10, 14]:
    ivf_test = SimpleIVF(dim=64, nlist=14, nprobe=nprobe)
    ivf_test.train(test_data)
    ivf_test.all_metadata = [{"id": i} for i in range(len(test_data))]
    results = ivf_test.search(query_vec, top_k=10)
    recall = compute_recall(results, exact_results)
    print(" nprobe={:>2}: 召回率 {:.1f}%".format(nprobe, recall * 100))


# ============================================================
# 六、向量索引实现
# ============================================================

print("\n" + "=" * 60)
print("六、向量索引实现")
print("=" * 60)

# --- 6.1 统一向量索引接口 ---
print("\n--- 6.1 统一向量索引接口 ---")

class VectorIndex:
    """统一向量索引接口（策略模式）"""

    def __init__(self, index_type="flat", dim=64, **kwargs):
        self.index_type = index_type
        self.dim = dim
        self.params = kwargs
        self._index = None
        self._init_index()

    def _init_index(self):
        if self.index_type == "flat":
            self._index = BruteForceSearch(metric=self.params.get("metric", "cosine"))
        elif self.index_type == "ivf":
            self._index = SimpleIVF(dim=self.dim,
                nlist=self.params.get("nlist", 100),
                nprobe=self.params.get("nprobe", 10))
        elif self.index_type == "hnsw":
            self._index = SimpleHNSW(dim=self.dim,
                M=self.params.get("M", 16),
                ef_construction=self.params.get("ef_construction", 200),
                ef_search=self.params.get("ef_search", 50))
        elif self.index_type == "lsh":
            self._index = SimpleLSH(dim=self.dim,
                n_tables=self.params.get("n_tables", 5),
                n_bits=self.params.get("n_bits", 16))
        else:
            raise ValueError("未知索引类型: {}".format(self.index_type))

    def add(self, vector, meta=None):
        if self.index_type == "ivf":
            self._index.all_metadata.append(meta or {})
            self._index.all_vectors.append(vector)
            if self._index.centroids:
                dists = [SimilarityMetrics.euclidean_distance(vector, c)
                    for c in self._index.centroids]
                closest = dists.index(min(dists))
                self._index.inverted_lists[closest].append(len(self._index.all_vectors) - 1)
        else:
            self._index.add(vector, meta)

    def search(self, query, top_k=5):
        return self._index.search(query, top_k)

    def info(self):
        return {
            "type": self.index_type,
            "dim": self.dim,
            "params": self.params,
        }

# 对比各索引
print("索引类型对比:")
random.seed(42)
data = [[random.gauss(0, 1) for _ in range(64)] for _ in range(50)]
query = [random.gauss(0, 1) for _ in range(64)]

configs = [
    ("flat", {"metric": "cosine"}),
    ("ivf", {"nlist": 10, "nprobe": 3}),
    ("hnsw", {"M": 8, "ef_construction": 100, "ef_search": 30}),
    ("lsh", {"n_tables": 5, "n_bits": 16}),
]

print(" {:<10} {:<10} {:<15} {:<10}".format("类型", "耗时(ms)", "结果数", "召回率"))
for itype, params in configs:
    idx = VectorIndex(index_type=itype, dim=64, **params)

    if itype == "ivf":
        idx._index.train(data)
        idx._index.all_metadata = [{"id": i} for i in range(len(data))]
    else:
        for i, v in enumerate(data):
            idx.add(v, {"id": i})

    start = time.time()
    results = idx.search(query, top_k=5)
    elapsed = time.time() - start
    recall = compute_recall(results, exact_results[:5]) if results else 0

    print(" {:<10} {:<10.2f} {:<15} {:<10.1f}%".format(
        itype, elapsed * 1000, len(results), recall * 100))


# ============================================================
# 七、混合检索（BM25 + Vector + Rerank）
# ============================================================

print("\n" + "=" * 60)
print("七、混合检索（BM25 + Vector + Rerank）")
print("=" * 60)

print("""
混合检索 (Hybrid Search):
纯向量检索的局限: 关键词匹配能力弱（专有名词、编号等）
纯关键词检索的局限: 语义理解能力弱

混合检索 = 关键词检索 (BM25) + 向量检索 + 重排序 (Rerank)

┌──────────────┐
│ 用户查询 │
└──────┬───────┘
│
┌────┴────┐
│ 查询处理 │
└────┬────┘
│
┌────┴────┬──────────┐
↓ ↓ │
┌─────┐ ┌──────┐ │
│BM25 │ │Vector│ │
│Top20│ │Top20 │ │
└──┬──┘ └──┬───┘ │
│ │ │
└───┬────┘ │
│ │
┌────┴────┐ │
│ 融合排序 │ ← RRF/加权│
└────┬────┘
│
┌────┴────┐
│ Rerank │ ← Cross-Encoder 精排
│ Top5 │
└────┬────┘
│
┌────┴────┐
│ 最终结果 │
└─────────┘
""")

# --- 7.1 BM25 关键词检索 ---
print("--- 7.1 BM25 关键词检索 ---")

class BM25Index:
    """BM25 关键词检索"""

    def __init__(self, k1=1.5, b=0.75):
        self.k1 = k1
        self.b = b
        self.docs = []
        self.doc_tokens = []
        self.inverted_index = defaultdict(list) # {term: [(doc_idx, tf)]}
        self.doc_len = []
        self.avg_doc_len = 0
        self.idf = {}

    def add(self, doc_text, meta=None):
        """添加文档"""
        tokens = doc_text.lower().split()
        idx = len(self.docs)
        self.docs.append(doc_text)
        self.doc_tokens.append(tokens)
        self.doc_len.append(len(tokens))

        tf = Counter(tokens)
        for term, freq in tf.items():
            self.inverted_index[term].append((idx, freq))

        return idx

    def build(self):
        """构建索引（计算 IDF）"""
        self.avg_doc_len = sum(self.doc_len) / len(self.doc_len) if self.doc_len else 0
        N = len(self.docs)
        for term, postings in self.inverted_index.items():
            df = len(postings)
            self.idf[term] = math.log((N - df + 0.5) / (df + 0.5) + 1)

    def search(self, query, top_k=5):
        """搜索"""
        query_terms = query.lower().split()
        scores = defaultdict(float)

        for term in query_terms:
            if term not in self.inverted_index:
                continue
            idf = self.idf.get(term, 0)
            for doc_idx, tf in self.inverted_index[term]:
                doc_len = self.doc_len[doc_idx]
                norm = 1 - self.b + self.b * (doc_len / self.avg_doc_len) if self.avg_doc_len > 0 else 1
                score = idf * (tf * (self.k1 + 1)) / (tf + self.k1 * norm)
                scores[doc_idx] += score

        results = sorted(scores.items(), key=lambda x: -x[1])[:top_k]
        return [{"id": idx, "score": round(score, 6),
            "text": self.docs[idx]}
            for idx, score in results]

# --- 7.2 向量检索（复用之前的实现）---
print("\n--- 7.2 向量检索 ---")

# --- 7.3 RRF 融合 ---
print("\n--- 7.3 RRF (Reciprocal Rank Fusion) ---")

def reciprocal_rank_fusion(result_lists, weights=None, k=60):
    """RRF 融合多个检索结果列表

RRF(d) = sum(1 / (k + rank_i(d)) for each result list)
"""
    if weights is None:
        weights = [1.0] * len(result_lists)

    rrf_scores = defaultdict(float)
    for result_list, weight in zip(result_lists, weights):
        for rank, result in enumerate(result_list):
            doc_id = result["id"]
            rrf_scores[doc_id] += weight / (k + rank + 1)

    sorted_results = sorted(rrf_scores.items(), key=lambda x: -x[1])
    return [{"id": doc_id, "score": round(score, 6)}
        for doc_id, score in sorted_results]

# --- 7.4 Rerank ---
print("\n--- 7.4 Rerank 重排序 ---")

class CrossEncoderReranker:
    """模拟 Cross-Encoder 重排序器

实际使用: from sentence_transformers import CrossEncoder
reranker = CrossEncoder('cross-encoder/ms-marco-MiniLM-L-6-v2')
scores = reranker.predict([(query, doc1), (query, doc2), ...])
"""

    @staticmethod
    def rerank(query, documents, top_k=5):
        """对候选文档重新排序"""
        query_tokens = set(query.lower().split())
        results = []
        for doc in documents:
            doc_tokens = set(doc.lower().split())
            # 模拟 Cross-Encoder 评分
            token_overlap = len(query_tokens & doc_tokens) / max(len(query_tokens), 1)
            length_penalty = 1.0 / (1 + abs(len(doc.split()) - len(query.split())) * 0.01)
            score = token_overlap * 0.7 + length_penalty * 0.3
            # 添加随机性模拟模型的不确定性
            score += random.gauss(0, 0.05)
            results.append({"text": doc, "rerank_score": max(0, score)})

        results.sort(key=lambda x: -x["rerank_score"])
        return results[:top_k]

# --- 7.5 完整混合检索 Pipeline ---
print("\n--- 7.5 完整混合检索 Pipeline ---")

class HybridSearchEngine:
    """混合检索引擎: BM25 + Vector + RRF + Rerank"""

    def __init__(self, dim=64):
        self.dim = dim
        self.bm25 = BM25Index(k1=1.5, b=0.75)
        self.vector_db = BruteForceSearch(metric="cosine")
        self.reranker = CrossEncoderReranker()
        self.documents = []

    def add_document(self, text, meta=None):
        """添加文档"""
        doc_id = len(self.documents)
        self.documents.append(text)
        self.bm25.add(text, meta)
        vec = l2_normalize(mock_embedding(text, self.dim))
        self.vector_db.add(vec, {"doc_id": doc_id, "text": text, **(meta or {})})

    def build(self):
        """构建索引"""
        self.bm25.build()

    def search(self, query, top_k=5, bm25_weight=1.0, vector_weight=1.0):
        """混合检索"""
        # 1. BM25 检索
        bm25_results = self.bm25.search(query, top_k=20)

        # 2. 向量检索
        query_vec = l2_normalize(mock_embedding(query, self.dim))
        vector_results = self.vector_db.search(query_vec, top_k=20)

        # 3. RRF 融合
        bm25_formatted = [{"id": r["id"], "score": r["score"]} for r in bm25_results]
        vector_formatted = [{"id": r["metadata"].get("doc_id", r["id"]),
            "score": r["score"]} for r in vector_results]

        fused = reciprocal_rank_fusion(
            [bm25_formatted, vector_formatted],
            weights=[bm25_weight, vector_weight]
        )

        # 4. Rerank
        candidate_docs = []
        for item in fused[:15]:
            doc_id = item["id"]
            if doc_id < len(self.documents):
                candidate_docs.append(self.documents[doc_id])

        reranked = self.reranker.rerank(query, candidate_docs, top_k=top_k)

        # 5. 整合结果
        final = []
        for r in reranked:
            final.append({
                "text": r["text"],
                "rerank_score": round(r["rerank_score"], 4),
                "bm25_score": next((item["score"] for item in bm25_formatted
                    if r["text"] == self.documents[item["id"]]), 0),
            })

        return final

# 测试混合检索
print("混合检索测试:")
engine = HybridSearchEngine(dim=64)

docs = [
    "Python 是一门优秀的编程语言 适合数据科学",
    "基金投资策略需要考虑风险和收益的平衡",
    "Python Web 开发使用 FastAPI 框架",
    "股票投资需要分析公司基本面",
    "向量数据库用于语义搜索和推荐系统",
    "RAG 检索增强生成结合了知识库和大模型",
    "Python 数据分析常用 pandas 和 numpy",
    "债券投资相对股票风险更低",
]

for doc in docs:
    engine.add_document(doc)
    engine.build()

query = "Python 投资"
print("查询: '{}'".format(query))
results = engine.search(query, top_k=3)
print("混合检索结果:")
for i, r in enumerate(results):
    print(" {}. [Rerank: {}] {}".format(i + 1, r["rerank_score"], r["text"]))


# ============================================================
# 八、主流向量数据库对比与选型
# ============================================================

print("\n" + "=" * 60)
print("八、主流向量数据库对比与选型")
print("=" * 60)

print("""
┌────────────┬──────────┬──────────┬──────────┬──────────┬──────────┐
│ 数据库 │ 类型 │ 索引算法 │ 最大规模 │ 语言/生态 │ 推荐场景 │
├────────────┼──────────┼──────────┼──────────┼──────────┼──────────┤
│ Chroma │ 嵌入式 │ HNSW │ 百万级 │ Python │ 原型开发 │
│ FAISS │ 库 │ 多种 │ 亿级 │ C++/Py │ 高性能 │
│ Milvus │ 分布式 │ 多种 │ 十亿级 │ Go/C++ │ 企业生产 │
│ Qdrant │ 服务 │ HNSW │ 亿级 │ Rust │ 高性能 │
│ Weaviate │ 服务 │ HNSW │ 亿级 │ Go │ 多模态 │
│ pgvector │ PG扩展 │ IVF/HNSW │ 千万级 │ SQL │ 已有PG │
│ Pinecone │ 云服务 │ 专有 │ 亿级 │ SaaS │ 免运维 │
│ Redis │ 扩展 │ FLAT/HNSW│ 百万级 │ 多语言 │ 缓存场景 │
└────────────┴──────────┴──────────┴──────────┴──────────┴──────────┘

详细对比:
""")

databases = [
    {
        "name": "Chroma",
        "type": "嵌入式 (Embedded)",
        "install": "pip install chromadb",
        "index": "HNSW (默认)",
        "dim_limit": "无限制",
        "scale": "百万级",
        "pros": ["开箱即用", "Python 原生", "无需独立服务", "开源免费"],
        "cons": ["不支持分布式", "性能有限", "不适合大规模"],
        "best_for": "原型开发, 个人项目, 小型应用",
    },
    {
        "name": "FAISS",
        "type": "库 (Library)",
        "install": "pip install faiss-cpu / faiss-gpu",
        "index": "Flat, IVF, HNSW, PQ 等全部支持",
        "dim_limit": "无限制",
        "scale": "亿级 (GPU 加速)",
        "pros": ["极致性能", "索引类型最全", "GPU 支持", "Meta 维护"],
        "cons": ["非数据库, 无 CRUD", "无分布式", "无元数据管理", "需自行封装"],
        "best_for": "高性能计算, 研究, 已有基础设施",
    },
    {
        "name": "Milvus",
        "type": "分布式数据库",
        "install": "Docker / K8s 部署",
        "index": "FLAT, IVF, HNSW, DiskANN, 多种 PQ",
        "dim_limit": "32768 维",
        "scale": "十亿级",
        "pros": ["分布式扩展", "云原生", "多种索引", "企业级稳定", "活跃社区"],
        "cons": ["部署复杂", "资源占用大", "学习成本高"],
        "best_for": "企业级生产, 大规模向量检索, 需要分布式",
    },
    {
        "name": "Qdrant",
        "type": "服务 (Rust)",
        "install": "Docker / pip install qdrant-client",
        "index": "HNSW",
        "dim_limit": "65536 维",
        "scale": "亿级",
        "pros": ["Rust 高性能", "API 友好", "过滤能力强", "支持多租户"],
        "cons": ["索引类型少", "社区相对小"],
        "best_for": "高性能需求, Rust 生态, 中大型项目",
    },
    {
        "name": "pgvector",
        "type": "PostgreSQL 扩展",
        "install": "PostgreSQL + pgvector 扩展",
        "index": "IVFFlat, HNSW",
        "dim_limit": "2000 维 (IVF) / 2000 维 (HNSW)",
        "scale": "千万级",
        "pros": ["SQL 生态", "事务支持", "已有 PG 零成本", "JOIN 查询"],
        "cons": ["性能不如专用", "维度限制", "大规模需调优"],
        "best_for": "已有 PostgreSQL, 混合查询 (SQL + 向量)",
    },
    {
        "name": "Pinecone",
        "type": "云服务 (SaaS)",
        "install": "pip install pinecone-client",
        "index": "专有",
        "dim_limit": "20000 维",
        "scale": "亿级",
        "pros": ["全托管", "零运维", "自动扩缩", "企业级 SLA"],
        "cons": ["付费", "数据在云端", "不可自部署", "成本高"],
        "best_for": "快速上线, 免运维, 预算充足",
    },
]

for db_info in databases:
    print("【{}】".format(db_info["name"]))
    print(" 类型: {}".format(db_info["type"]))
    print(" 安装: {}".format(db_info["install"]))
    print(" 索引: {}".format(db_info["index"]))
    print(" 规模: {}".format(db_info["scale"]))
    print(" 优点: {}".format(", ".join(db_info["pros"])))
    print(" 缺点: {}".format(", ".join(db_info["cons"])))
    print(" 最佳: {}".format(db_info["best_for"]))
    print("")

# 选型决策树
print("选型决策树:")
print("""
数据规模?
├── < 10万 → Chroma (最简单)
├── < 100万
│ ├── 已有 PostgreSQL? → pgvector
│ └── 需独立服务? → Qdrant / Chroma
├── < 1亿
│ ├── 需要极致性能? → FAISS (自行封装)
│ ├── 需要 SQL? → pgvector (调优)
│ └── 需要完整服务? → Qdrant / Milvus
└── > 1亿
├── 自建? → Milvus (分布式)
└── 免运维? → Pinecone (云)

其他考虑:
- 多模态? → Weaviate
- Rust 生态? → Qdrant
- 需要过滤? → Qdrant / Milvus (过滤能力强)
- 已有 Redis? → Redis Vector
""")


# ============================================================
# 九、生产级架构与实践
# ============================================================

print("=" * 60)
print("九、生产级架构与实践")
print("=" * 60)

# --- 9.1 分片与副本 ---
print("\n--- 9.1 分片与副本 ---")

print("""
分片 (Sharding):
将向量数据分散到多个节点, 每个节点存储一部分

策略:
- 随机分片: 均匀分布, 但查询需广播所有分片
- 聚类分片: 按向量聚类分片, 查询只搜相关分片
- 属性分片: 按 metadata 分片 (如按租户/时间)

┌─────────────────────────────────────────┐
│ Query Router │
│ (根据分片策略决定查询哪些节点) │
└─────────┬──────────┬──────────┬────────┘
│ │ │
┌──────┴──┐ ┌────┴────┐ ┌──┴──────┐
│ Shard 1 │ │ Shard 2 │ │ Shard 3 │
│ 30万向量 │ │ 30万向量│ │ 30万向量 │
└─────────┘ └─────────┘ └──────────┘
│ │ │
└──────────┴──────────┘
│
┌────────┴────────┐
│ Merge & Rerank │
└──────────────────┘

副本 (Replica):
同一数据存在多个副本, 提高可用性和吞吐

- 主从复制: 写入主节点, 同步到从节点
- 多主复制: 多个主节点都可写入 (Milvus)
- 读负载均衡: 查询分散到不同副本
""")

# --- 9.2 持久化 ---
print("\n--- 9.2 持久化 ---")

print("""
向量数据持久化:

1. 内存索引 + 磁盘持久化 (Chroma 默认):
- 运行时在内存
- 定期/关闭时写入磁盘 (SQLite + Parquet)

2. 内存映射文件 (FAISS):
- 使用 mmap 将磁盘文件映射到内存
- 操作系统管理缓存
- 适合大规模只读数据

3. 分布式存储 (Milvus):
- 向量存储: MinIO/S3 对象存储
- 索引存储: 本地 SSD (高性能)
- 元数据: etcd (一致性)

4. 数据库存储 (pgvector):
- 直接存储在 PostgreSQL 表中
- 享受 PostgreSQL 的 ACID 事务
""")

# --- 9.3 监控指标 ---
print("\n--- 9.3 监控指标 ---")

class VectorDBMetrics:
    """向量数据库监控指标"""

    def __init__(self):
        self.metrics = {
            "latency_p50": 0,
            "latency_p95": 0,
            "latency_p99": 0,
            "qps": 0,
            "recall_rate": 0,
            "index_size_mb": 0,
            "memory_usage_mb": 0,
            "total_vectors": 0,
            "avg_dim": 0,
        }

    def update(self, **kwargs):
        self.metrics.update(kwargs)

    def report(self):
        print("向量数据库监控报告:")
        print(" 查询延迟:")
        print(" P50: {:.2f}ms".format(self.metrics["latency_p50"]))
        print(" P95: {:.2f}ms".format(self.metrics["latency_p95"]))
        print(" P99: {:.2f}ms".format(self.metrics["latency_p99"]))
        print(" 吞吐量:")
        print(" QPS: {}".format(self.metrics["qps"]))
        print(" 质量:")
        print(" 召回率: {:.1f}%".format(self.metrics["recall_rate"] * 100))
        print(" 资源:")
        print(" 向量数: {}".format(self.metrics["total_vectors"]))
        print(" 索引大小: {:.1f}MB".format(self.metrics["index_size_mb"]))
        print(" 内存使用: {:.1f}MB".format(self.metrics["memory_usage_mb"]))

metrics_monitor = VectorDBMetrics()
metrics_monitor.update(
    latency_p50=2.5, latency_p95=8.3, latency_p99=15.7,
    qps=1200, recall_rate=0.96,
    index_size_mb=512, memory_usage_mb=2048,
    total_vectors=1000000, avg_dim=768
)
metrics_monitor.report()

# --- 9.4 索引调优 ---
print("\n--- 9.4 索引调优 ---")

print("""
HNSW 调优:
┌───────────────────┬──────────┬────────────────────────────┐
│ 参数 │ 常用值 │ 影响 │
├───────────────────┼──────────┼────────────────────────────┤
│ M │ 16~48 │ 越大→召回高→内存大→构建慢 │
│ ef_construction │ 200~500 │ 越大→索引质量高→构建慢 │
│ ef_search │ 50~200 │ 越大→召回高→查询慢 │
└───────────────────┴──────────┴────────────────────────────┘

调优策略:
1. 先用默认值建索引, 测量召回率和延迟
2. 召回不够 → 增大 ef_search (先调, 不用重建)
3. 仍不够 → 增大 M → 重建索引
4. 速度不够 → 减小 ef_search
5. 内存不够 → 减小 M 或换 IVF+PQ

IVF 调优:
┌───────────────────┬──────────────┬────────────────────────────┐
│ 参数 │ 常用值 │ 影响 │
├───────────────────┼──────────────┼────────────────────────────┤
│ nlist │ sqrt(N)~N/1k │ 越大→每簇少→需更多nprobe │
│ nprobe │ nlist/10 │ 越大→召回高→查询慢 │
└───────────────────┴──────────────┴────────────────────────────┘

调优策略:
1. nlist = sqrt(N) 作为起点
2. nprobe = nlist / 10 作为起点
3. 召回不够 → 增大 nprobe (不用重建)
4. 速度不够 → 减小 nprobe
5. 内存不够 → 配合 PQ 量化压缩

PQ 调优:
- m (子量化器数): 越大→精度高→压缩少
- ksub (码本大小): 通常 256 (8 bit)
- 常用组合: m=8/16/32, ksub=256
- 配合 IVF: IVF 先粗筛, PQ 在簇内精排

通用调优建议:
1. 先用 Flat 建立基准 (精确结果)
2. 逐步换索引: Flat → HNSW → IVF → IVF+PQ
3. 每次记录: 召回率、延迟、内存
4. 找到满足召回要求的最低延迟配置
5. 生产环境留 20% 性能余量
""")

# ============================================================
# 十、与 RAG 系统集成
# ============================================================

print("\n" + "=" * 60)
print("十、与 RAG 系统集成")
print("=" * 60)

print("""
向量数据库在 RAG 中的角色:

┌────────────────────────────────────────────────────────┐
│ RAG 完整 Pipeline │
│ │
│ 离线阶段 (写入): │
│ 文档 → 分块 → Embedding → 写入向量数据库 │
│ │
│ 在线阶段 (查询): │
│ 用户问题 → Embedding → 向量检索 → Top-K 文档片段 │
│ ↓ │
│ 拼装 Prompt │
│ ↓ │
│ LLM 生成回答 │
│ ↓ │
│ 带引用的回答 │
└────────────────────────────────────────────────────────┘

关键设计点:
1. 分块策略直接影响检索质量
2. Embedding 模型决定语义理解能力
3. 向量索引决定检索速度和召回率
4. Top-K 数量影响上下文质量和成本
5. Rerank 可显著提升最终质量
""")

# --- 10.1 文档入库 Pipeline ---
print("--- 10.1 文档入库 Pipeline ---")

class RAGIngestionPipeline:
    """RAG 文档入库管道"""

    def __init__(self, vector_store, chunk_size=200, overlap=50):
        self.vector_store = vector_store
        self.chunk_size = chunk_size
        self.overlap = overlap
        self.doc_count = 0
        self.chunk_count = 0

    def ingest(self, doc_text, source=""):
        """文档入库"""
        self.doc_count += 1
        # 1. 分块
        chunks = self._chunk(doc_text)
        # 2. 生成 Embedding
        for i, chunk in enumerate(chunks):
            vec = l2_normalize(mock_embedding(chunk, 128))
            meta = {
                "source": source,
                "doc_id": self.doc_count,
                "chunk_id": i,
                "text": chunk,
                "char_count": len(chunk),
            }
            self.vector_store.add(vec, meta)
            self.chunk_count += 1
        return len(chunks)

    def _chunk(self, text):
        """按固定大小分块"""
        if len(text) <= self.chunk_size:
            return [text]
        chunks = []
        start = 0
        while start < len(text):
            end = min(start + self.chunk_size, len(text))
            chunks.append(text[start:end])
            if end >= len(text):
                break
            start = end - self.overlap
        return chunks if chunks else [text]

    def stats(self):
        return {
            "documents": self.doc_count,
            "chunks": self.chunk_count,
            "avg_chunks_per_doc": self.chunk_count / max(self.doc_count, 1),
        }

# --- 10.2 检索 + 生成 Pipeline ---
print("\n--- 10.2 检索 + 生成 Pipeline ---")

class RAGRetrievalPipeline:
    """RAG 检索管道"""

    def __init__(self, vector_store, top_k=5):
        self.vector_store = vector_store
        self.top_k = top_k

    def retrieve(self, query):
        """检索相关文档"""
        # 1. 查询向量化
        query_vec = l2_normalize(mock_embedding(query, 128))
        # 2. 向量检索
        results = self.vector_store.search(query_vec, top_k=self.top_k)
        # 3. 整理返回
        context = []
        for r in results:
            meta = r.get("metadata", {})
            context.append({
                "text": meta.get("text", ""),
                "source": meta.get("source", ""),
                "score": r.get("score", 0),
            })
        return context

    def build_prompt(self, query, retrieved_docs):
        """构建 RAG Prompt"""
        context_text = "\n\n".join(
            "[{}] {}".format(i + 1, doc["text"][:100])
            for i, doc in enumerate(retrieved_docs)
        )
        prompt = """基于以下参考资料回答用户问题。

参考资料:
{context}

用户问题: {query}

请基于参考资料回答，如资料不足请说明。""".format(
        context=context_text, query=query)
        return prompt

# 测试 RAG Pipeline
print("RAG Pipeline 测试:")
vector_store = BruteForceSearch(metric="cosine")
ingest = RAGIngestionPipeline(vector_store, chunk_size=100, overlap=20)
retrieve = RAGRetrievalPipeline(vector_store, top_k=3)

# 入库文档
docs = [
    ("Python是面向对象的编程语言支持继承多态封装", "python基础.pdf"),
    ("FastAPI是现代Python Web框架支持异步和自动文档", "web开发.pdf"),
    ("向量数据库用于存储和检索高维向量数据", "向量库.pdf"),
    ("RAG结合检索增强生成提升回答准确性", "rag.pdf"),
]
for text, source in docs:
    n = ingest.ingest(text, source)
    print(" 入库: {} → {} 块".format(source, n))

print("\n入库统计: {}".format(ingest.stats()))

# 检索
query = "Python Web 开发框架"
results = retrieve.retrieve(query)
print("\n查询: '{}'".format(query))
print("检索结果:")
for i, r in enumerate(results):
    print(" {}. [得分:{}] {}".format(i + 1, r["score"], r["text"][:60]))

# 生成 Prompt
prompt = retrieve.build_prompt(query, results)
print("\nRAG Prompt (前200字符):")
print(prompt[:200] + "...")

# --- 10.3 增量更新 ---
print("\n--- 10.3 增量更新 ---")

print("""
向量库增量更新策略:

1. 新增文档:
- 生成 Embedding → 添加到索引
- HNSW: 可直接插入
- IVF: 分配到最近簇
- PQ: 编码后插入

2. 删除文档:
- 软删除: 标记 is_deleted, 检索时过滤
- 硬删除: 从索引移除 (HNSW 难以移除)
- 定期重建: 清理碎片

3. 更新文档:
- 删除旧向量 + 插入新向量
- 或标记旧向量无效

4. 批量重建:
- 数据量变化大时定期重建索引
- 无感切换: 新旧索引并行, 验证后切换
- Milvus 支持 Seamless 索引切换
""")


# ============================================================
# 十一、最佳实践总结
# ============================================================

print("\n" + "=" * 60)
print("十一、最佳实践总结")
print("=" * 60)

print("""
向量数据库技术栈全景:

┌────────────────────────────────────────────────────┐
│ 应用层 │
│ RAG问答 / 推荐系统 / 语义搜索 / 去重 / 相似匹配 │
└──────────────────────┬─────────────────────────────┘
│
┌──────────────────────┴─────────────────────────────┐
│ 检索层 │
│ 混合检索 (BM25 + Vector + Rerank) / 过滤 / 聚合 │
└──────────────────────┬─────────────────────────────┘
│
┌──────────────────────┴─────────────────────────────┐
│ 索引层 │
│ HNSW / IVF / PQ / LSH / DiskANN │
└──────────────────────┬─────────────────────────────┘
│
┌──────────────────────┴─────────────────────────────┐
│ 存储层 │
│ Chroma / Milvus / FAISS / Qdrant / pgvector │
└──────────────────────┬─────────────────────────────┘
│
┌──────────────────────┴─────────────────────────────┐
│ Embedding 层 │
│ BGE / m3e / OpenAI / Sentence-BERT │
└────────────────────────────────────────────────────┘

选型速查:
┌────────────────┬───────────────────────────────────┐
│ 场景 │ 推荐 │
├────────────────┼───────────────────────────────────┤
│ 原型/学习 │ Chroma (pip install, 3行代码) │
│ 小型应用 (<1M) │ Chroma / Qdrant (Docker) │
│ 中型应用 (1~10M)│ Qdrant / Milvus 单机 │
│ 大型应用 (>10M) │ Milvus 集群 / Pinecone │
│ 已有 PostgreSQL │ pgvector │
│ 极致性能 │ FAISS (自行封装服务) │
│ 免运维 │ Pinecone (云服务) │
│ 多模态 │ Weaviate │
└────────────────┴───────────────────────────────────┘

索引选择速查:
┌──────────────┬──────────────────────────────────────┐
│ 场景 │ 索引 │
├──────────────┼──────────────────────────────────────┤
│ 小数据精确 │ Flat (暴力搜索) │
│ 中数据高召回 │ HNSW (M=32, ef=200) │
│ 大数据平衡 │ IVF (nlist=sqrt(N), nprobe=10) │
│ 超大数据省内存│ IVF + PQ │
│ 快速原型 │ HNSW (默认参数) │
└──────────────┴──────────────────────────────────────┘

常见陷阱:
1. Embedding 模型与业务领域不匹配
→ 中文场景用中文优化模型 (BGE/m3e)
→ 可考虑微调 Embedding 模型

2. 分块策略不当
→ 太小: 语义不完整
→ 太大: 噪声多, 检索不精确
→ 建议实验不同大小 (128/256/512)

3. 忽略元数据过滤
→ 先过滤再检索, 大幅减少计算量
→ 如: 只搜某时间范围/某租户的文档

4. 不做 Rerank
→ 向量检索 Top-20 → Rerank → Top-5
→ Cross-Encoder 比双塔模型精度高

5. 索引不更新
→ 数据增量后索引退化
→ 定期重建或增量更新

6. 维度爆炸
→ 3072 维的向量存储和计算成本高
→ 可用降维 (PCA) 或选更小的模型

7. 不做召回率评估
→ 始终对比 Flat 暴力搜索的召回率
→ 召回率 < 90% 需要调参

性能优化清单:
[ ] 向量预归一化 (余弦相似度 = 点积)
[ ] 使用批量插入 (减少 I/O)
[ ] 设置合理的 top_k (通常 5~20)
[ ] 启用元数据预过滤
[ ] 定期重建索引
[ ] 监控 P99 延迟
[ ] 预留 20% 性能余量
[ ] 使用连接池
[ ] 热数据缓存
[ ] 考虑量化压缩 (PQ)

学习路线:
入门: 理解 Embedding + 余弦相似度 → Chroma 实操
进阶: 实现 HNSW/IVF/PQ → 对比 FAISS
应用: 构建混合检索 → 集成 RAG 系统
生产: 分布式部署 → 监控告警 → 增量更新
前沿: 多模态嵌入 → GraphRAG → 端到端优化

推荐资源:
FAISS Wiki: https://github.com/facebookresearch/faiss/wiki
Milvus 文档: https://milvus.io/docs
Chroma 文档: https://docs.trychroma.com/
Qdrant 文档: https://qdrant.tech/documentation/
pgvector: https://github.com/pgvector/pgvector
ANN Benchmarks: http://ann-benchmarks.com/
""")

print("=" * 60)
print("向量数据库专项完整学习指南 - 全部内容执行完毕！")
print("=" * 60)
