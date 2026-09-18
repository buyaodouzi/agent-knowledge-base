# -*- coding: utf-8 -*-
"""
RAG 知识库系统完整学习指南
从文档处理到生成引用的端到端 RAG Pipeline

对应总纲(0.py) 二十(C1): RAG 知识库系统

目录:
一、RAG 概述与架构
二、文档处理管线
三、分块策略 (Chunking)
四、向量化与索引构建
五、检索策略 (稠密/稀疏/混合/重排)
六、生成与引用
七、高级 RAG 技术
八、RAG 评估与优化
九、生产化实践
十、最佳实践总结

兼容性说明:
- 目标 Python 版本: 3.6.8
- 使用纯 Python 实现核心算法，无第三方依赖
- 实际使用: pip install chromadb langchain llama-index pymupdf
"""

import re
import math
import json
import random
import hashlib
import time
from collections import defaultdict, Counter

# ============================================================
# 一、RAG 概述与架构
# ============================================================

print("=" * 60)
print("一、RAG 概述与架构")
print("=" * 60)

print("""
RAG (Retrieval-Augmented Generation) 检索增强生成:
在 LLM 生成回答前，先从知识库检索相关文档作为上下文

为什么需要 RAG?
纯 LLM 的问题:
1. 知识截止: 训练数据有截止日期，不知道最新信息
2. 幻觉: 会编造不存在的事实
3. 私有数据: 不了解企业内部文档
4. 不可溯源: 无法标注信息来源
5. 成本高: 微调需要大量标注数据和算力

RAG 的优势:
1. 实时性: 知识库可随时更新
2. 准确性: 基于检索到的事实回答
3. 私有化: 可接入企业内部文档
4. 可溯源: 标注引用来源
5. 低成本: 无需微调模型

RAG vs 微调:
┌──────────┬──────────────────────┬──────────────────────┐
│ 维度 │ RAG │ Fine-tuning │
├──────────┼──────────────────────┼──────────────────────┤
│ 知识更新 │ 即时更新知识库 │ 需重新训练 │
│ 成本 │ 低 (无需训练) │ 高 (数据+算力) │
│ 准确性 │ 依赖检索质量 │ 模型内化知识 │
│ 可溯源 │ 可以标注来源 │ 无法溯源 │
│ 私有数据 │ 适合 │ 适合 │
│ 延迟 │ 多一次检索 │ 直接推理更快 │
│ 适用场景 │ 事实问答, 文档问答 │ 风格学习, 领域适配 │
└──────────┴──────────────────────┴──────────────────────┘

完整 RAG 架构:
┌──────────────────────────────────────────────────────────┐
│ 离线阶段 (Ingestion) │
│ │
│ 文档 → 加载 → 解析 → 分块 → Embedding → 写入向量库 │
│ PDF/Word/HTML 结构化 Chunk 向量化 索引+元数据 │
└──────────────────────────────────────────────────────────┘
│
┌───────────────────────────┴───────────────────────────────┐
│ 在线阶段 (Query) │
│ │
│ 用户问题 │
│ │ │
│ ↓ │
│ Query 处理 (改写/扩展/分解) │
│ │ │
│ ↓ │
│ 检索引擎 │
│ ┌────────┬────────┬────────┐ │
│ │稠密检索│稀疏检索│ 重排序 │ │
│ │(向量) │(BM25) │(Rerank) │ │
│ └────────┴────────┴────────┘ │
│ │ │
│ ↓ │
│ 上下文组装 (Prompt 模板) │
│ │ │
│ ↓ │
│ LLM 生成 (带引用) │
│ │ │
│ ↓ │
│ 回答 + 来源引用 │
└──────────────────────────────────────────────────────────┘
""")

# ============================================================
# 二、文档处理管线
# ============================================================

print("=" * 60)
print("二、文档处理管线")
print("=" * 60)

# --- 2.1 文档加载器 ---
print("\n--- 2.1 文档加载器 ---")

class DocumentLoader:
    """统一文档加载接口"""

    @staticmethod
    def load_text(text, source="inline"):
        """从纯文本加载"""
        return [{"content": text, "source": source, "page": 1}]

    @staticmethod
    def load_markdown(text, source="markdown"):
        """从 Markdown 加载，按标题分段"""
        sections = []
        current_title = ""
        current_content = ""

        for line in text.split("\n"):
            if line.startswith("#"):
                if current_content.strip():
                    sections.append({
                        "content": current_content.strip(),
                        "source": source,
                        "title": current_title,
                        "page": len(sections) + 1
                    })
                    current_title = line.replace("#", "").strip()
                    current_content = ""
                else:
                    current_content += line + "\n"

        if current_content.strip():
            sections.append({
                "content": current_content.strip(),
                "source": source,
                "title": current_title,
                "page": len(sections) + 1
            })

        return sections

    @staticmethod
    def load_csv(csv_text, source="csv"):
        """从 CSV 加载（每行作为一个文档）"""
        lines = csv_text.strip().split("\n")
        if len(lines) < 2:
            return []
        headers = [h.strip() for h in lines[0].split(",")]
        docs = []
        for i, line in enumerate(lines[1:], 1):
            values = [v.strip() for v in line.split(",")]
            content = " ".join("{}: {}".format(h, v) for h, v in zip(headers, values))
            docs.append({
                "content": content,
                "source": source,
                "row": i,
                "page": 1
            })
        return docs

    @staticmethod
    def load_html(html_text, source="html"):
        """从 HTML 加载（简化版）"""
        # 去除标签
        text = re.sub(r'<[^>]+>', ' ', html_text)
        text = re.sub(r'\s+', ' ', text).strip()
        return [{"content": text, "source": source, "page": 1}]

# 测试各加载器
print("Markdown 加载测试:")
md_text = """# 基金投资策略

分散投资是降低风险的关键。

# 风险控制

设置止损线很重要。"""
md_docs = DocumentLoader.load_markdown(md_text, "基金指南.md")
for d in md_docs:
    print(" 标题: {} | 内容: {}...".format(d["title"], d["content"][:30]))

print("\nCSV 加载测试:")
csv_text = "基金名称,类型,收益率\n成长A,股票型,25.3%\n价值B,混合型,12.8%"
csv_docs = DocumentLoader.load_csv(csv_text, "基金列表.csv")
for d in csv_docs:
    print(" Row{}: {}".format(d["row"], d["content"]))

# --- 2.2 文档清洗 ---
print("\n--- 2.2 文档清洗 ---")

class DocumentCleaner:
    """文档清洗器"""

    @staticmethod
    def clean(text):
        """清洗文本"""
        # 去除多余空白
        text = re.sub(r'[ \t]+', ' ', text)
        # 去除多余换行
        text = re.sub(r'\n{3,}', '\n\n', text)
        # 去除首尾空白
        text = text.strip()
        # 去除不可见字符
        text = re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f]', '', text)
        return text

    @staticmethod
    def remove_boilerplate(text):
        """去除模板文本（页眉页脚等）"""
        boilerplate_patterns = [
            r'第\d+页.*?页',
            r'版权所有.*?保留',
            r'Copyright.*?All rights reserved',
        ]
        for pattern in boilerplate_patterns:
            text = re.sub(pattern, '', text, flags=re.IGNORECASE)
        return text.strip()

dirty_text = " 这是 一段\n\n\n\n有空白 的文本 第1页共10页 "
clean_text = DocumentCleaner.clean(dirty_text)
print("清洗前: '{}'".format(dirty_text[:50]))
print("清洗后: '{}'".format(clean_text[:50]))

# --- 2.3 元数据提取 ---
print("\n--- 2.3 元数据提取 ---")

class MetadataExtractor:
    """元数据提取器"""

    @staticmethod
    def extract(text, source=""):
        """从文本中提取元数据"""
        meta = {"source": source}

        # 提取日期
        date_patterns = [
            (r'(\d{4}年\d{1,2}月\d{1,2}日)', "date"),
            (r'(\d{4}-\d{1,2}-\d{1,2})', "date"),
            (r'(\d{4}/\d{1,2}/\d{1,2})', "date"),
        ]
        for pattern, key in date_patterns:
            match = re.search(pattern, text)
            if match:
                meta[key] = match.group(1)
                break

        # 提取标题（第一行或第一个#标题）
        lines = text.strip().split("\n")
        if lines:
            first = lines[0].strip()
            if first.startswith("#"):
                meta["title"] = first.replace("#", "").strip()
            elif len(first) < 100:
                meta["title"] = first

        # 提取作者
        author_match = re.search(r'作者[：:]\s*(\S+)', text)
        if author_match:
            meta["author"] = author_match.group(1)

        # 字数统计
        meta["char_count"] = len(text)
        meta["line_count"] = len(lines)

        # 语言检测（简化）
        chinese_chars = len(re.findall(r'[\u4e00-\u9fff]', text))
        total_chars = len(text)
        if total_chars > 0:
            ratio = chinese_chars / total_chars
            meta["language"] = "zh" if ratio > 0.3 else "en"

        return meta

sample_text = """# 2024年基金市场分析报告
作者：张三
2024年3月15日

本报告分析了2024年基金市场的整体走势。"""

meta = MetadataExtractor.extract(sample_text, "report.pdf")
print("提取的元数据: {}".format(json.dumps(meta, ensure_ascii=False)))


# ============================================================
# 三、分块策略 (Chunking)
# ============================================================

print("\n" + "=" * 60)
print("三、分块策略 (Chunking)")
print("=" * 60)

print("""
分块是 RAG 中最关键的步骤之一:
- 太小: 语义不完整, 丢失上下文
- 太大: 噪声多, 检索不精确, Token 浪费
- 合适: 语义完整, 覆盖准确, 大小适中

常用大小: 256~512 Token (约 500~1000 中文字符)
常用重叠: 50~100 Token (约 100~200 字符)
""")

class ChunkingStrategy:
    """分块策略集合"""

    @staticmethod
    def fixed_size(text, chunk_size=200, overlap=50):
        """固定大小分块"""
        if len(text) <= chunk_size:
            return [text]
        chunks = []
        start = 0
        while start < len(text):
            end = min(start + chunk_size, len(text))
            chunks.append(text[start:end])
            if end >= len(text):
                break
            start = end - overlap
        return chunks

    @staticmethod
    def by_sentence(text, max_size=300):
        """按句子分块"""
        # 中文用。！？分句，英文用 . ! ?
        sentences = re.split(r'(?<=[。！？.!?])\s*', text)
        chunks = []
        current = ""
        for sent in sentences:
            if not sent.strip():
                continue
            if len(current) + len(sent) <= max_size:
                current += sent
            else:
                if current:
                    chunks.append(current)
                current = sent
            if current:
                chunks.append(current)
        return chunks

    @staticmethod
    def by_paragraph(text, max_size=500):
        """按段落分块"""
        paragraphs = text.split("\n\n")
        chunks = []
        current = ""
        for para in paragraphs:
            para = para.strip()
            if not para:
                continue
            if len(current) + len(para) <= max_size:
                current += para + "\n\n"
            else:
                if current:
                    chunks.append(current.strip())
                current = para + "\n\n"
            if current:
                chunks.append(current.strip())
        return chunks

    @staticmethod
    def by_heading(text, max_size=500):
        """按标题分块（语义分块）"""
        pattern = re.compile(r'(^#{1,3}\s.+)', re.MULTILINE)
        matches = list(pattern.finditer(text))
        if not matches:
            return [text.strip()] if text.strip() else []

        sections = []
        for i, m in enumerate(matches):
            start = m.start()
            end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
            section = text[start:end].strip()
            if len(section) > max_size:
                # 超长段落再按句子分
                sections.extend(ChunkingStrategy.by_sentence(section, max_size))
            else:
                sections.append(section)
        return sections

    @staticmethod
    def recursive(text, max_size=300, min_size=50):
        """递归分块（层次化分割）"""
        if len(text) <= max_size:
            return [text] if text.strip() else []

        # 尝试按段落分割
        paragraphs = text.split("\n\n")
        if len(paragraphs) > 1:
            chunks = []
            current = ""
            for para in paragraphs:
                if len(current) + len(para) <= max_size:
                    current += para + "\n\n"
                else:
                    if current and len(current) >= min_size:
                        chunks.append(current.strip())
                    elif current:
                        # 太短，按句子再分
                        chunks.extend(ChunkingStrategy.by_sentence(current, max_size))
                    current = para + "\n\n"
                if current:
                    chunks.append(current.strip())
                return chunks

        # 段落不够，按句子分割
        return ChunkingStrategy.by_sentence(text, max_size)

    @staticmethod
    def sliding_window(text, window_size=200, step_size=150):
        """滑动窗口分块"""
        if len(text) <= window_size:
            return [text]
        chunks = []
        start = 0
        while start < len(text):
            end = min(start + window_size, len(text))
            chunks.append(text[start:end])
            start += step_size
            if start >= len(text):
                break
        return chunks

# 测试各分块策略
sample = """# 投资策略
分散投资是降低风险的关键。不要把所有鸡蛋放在一个篮子里。

# 风险控制
设置止损线很重要。当亏损达到5%时应考虑减仓。

# 资产配置
建议股票占比60%，债券占比30%，现金占比10%。"""

print("固定大小分块 (size=50, overlap=10):")
for i, c in enumerate(ChunkingStrategy.fixed_size(sample, 50, 10)):
    print(" Chunk {}: {}...".format(i, c.strip()[:40]))

print("\n按句子分块 (max=80):")
for i, c in enumerate(ChunkingStrategy.by_sentence(sample, 80)):
    print(" Chunk {}: {}...".format(i, c.strip()[:40]))

print("\n按标题分块:")
for i, c in enumerate(ChunkingStrategy.by_heading(sample, 200)):
    print(" Chunk {}: {}...".format(i, c.strip()[:50]))

print("\n递归分块 (max=80):")
for i, c in enumerate(ChunkingStrategy.recursive(sample, 80)):
    print(" Chunk {}: {}...".format(i, c.strip()[:40]))

# 分块质量评估
print("\n--- 分块质量评估 ---")

class ChunkQualityMetrics:
    """分块质量度量"""

    @staticmethod
    def evaluate(chunks):
        """评估分块质量"""
        if not chunks:
            return {}
        sizes = [len(c) for c in chunks]
        return {
            "count": len(chunks),
            "avg_size": sum(sizes) / len(chunks),
            "min_size": min(sizes),
            "max_size": max(sizes),
            "size_std": math.sqrt(sum((s - sum(sizes) / len(sizes)) ** 2 for s in sizes) / len(sizes)),
            "empty_count": sum(1 for c in chunks if not c.strip()),
        }

for name, chunks in [
    ("固定大小", ChunkingStrategy.fixed_size(sample, 50, 10)),
    ("按句子", ChunkingStrategy.by_sentence(sample, 80)),
    ("按标题", ChunkingStrategy.by_heading(sample, 200)),
]:
    metrics = ChunkQualityMetrics.evaluate(chunks)
    print(" {}: {}".format(name, json.dumps(metrics, ensure_ascii=False)))


# ============================================================
# 四、向量化与索引构建
# ============================================================

print("\n" + "=" * 60)
print("四、向量化与索引构建")
print("=" * 60)

# --- 4.1 模拟 Embedding ---
print("\n--- 4.1 模拟 Embedding ---")

def mock_embedding(text, dim=64):
    """模拟 Embedding 生成（基于文本特征）"""
    random.seed(hash(text) & 0xFFFFFFFF)
    return [random.gauss(0, 1) for _ in range(dim)]

def l2_normalize(vec):
    """L2 归一化"""
    norm = math.sqrt(sum(x * x for x in vec))
    if norm == 0:
        return [0.0] * len(vec)
    return [x / norm for x in vec]

def cosine_sim(v1, v2):
    """余弦相似度"""
    dot = sum(a * b for a, b in zip(v1, v2))
    n1 = math.sqrt(sum(a * a for a in v1))
    n2 = math.sqrt(sum(b * b for b in v2))
    return dot / (n1 * n2) if n1 > 0 and n2 > 0 else 0

# --- 4.2 向量索引 ---
print("\n--- 4.2 向量索引 ---")

class VectorIndex:
    """简易向量索引（内存版）"""

    def __init__(self, dim=64):
        self.dim = dim
        self.vectors = []
        self.documents = []
        self.metadata = []

    def add(self, text, vector, meta=None):
        """添加文档"""
        idx = len(self.documents)
        self.vectors.append(vector)
        self.documents.append(text)
        self.metadata.append(meta or {})
        return idx

    def search(self, query_vector, top_k=5, filter_fn=None):
        """检索 Top-K"""
        scores = []
        for i, vec in enumerate(self.vectors):
            if filter_fn and not filter_fn(self.metadata[i]):
                continue
            score = cosine_sim(query_vector, vec)
            scores.append((i, score))
        scores.sort(key=lambda x: -x[1])
        results = []
        for idx, score in scores[:top_k]:
            results.append({
                "id": idx,
                "score": round(score, 6),
                "text": self.documents[idx],
                "metadata": self.metadata[idx]
            })
        return results

    def size(self):
        return len(self.documents)

# --- 4.3 批量入库 ---
print("\n--- 4.3 批量入库 Pipeline ---")

class IngestionPipeline:
    """文档入库管道"""

    def __init__(self, index, dim=64, chunk_size=200, overlap=50):
        self.index = index
        self.dim = dim
        self.chunk_size = chunk_size
        self.overlap = overlap
        self.stats = {
            "documents": 0,
            "chunks": 0,
            "errors": 0,
        }

    def ingest(self, text, source="", chunking="fixed"):
        """入库单个文档"""
        self.stats["documents"] += 1
        # 分块
        if chunking == "fixed":
            chunks = ChunkingStrategy.fixed_size(text, self.chunk_size, self.overlap)
        elif chunking == "sentence":
            chunks = ChunkingStrategy.by_sentence(text, self.chunk_size)
        elif chunking == "paragraph":
            chunks = ChunkingStrategy.by_paragraph(text, self.chunk_size)
        else:
            chunks = [text]

        for i, chunk in enumerate(chunks):
            if not chunk.strip():
                continue
            # 生成 Embedding
            vec = l2_normalize(mock_embedding(chunk, self.dim))
            # 提取元数据
            meta = {
                "source": source,
                "doc_id": self.stats["documents"],
                "chunk_id": i,
                "chunk_total": len(chunks),
                "char_count": len(chunk),
            }
            self.index.add(chunk, vec, meta)
            self.stats["chunks"] += 1

        return len(chunks)

    def batch_ingest(self, documents):
        """批量入库"""
        for doc in documents:
            try:
                self.ingest(doc["content"], doc.get("source", ""))
            except Exception as e:
                self.stats["errors"] += 1
                print(" 入库失败: {} - {}".format(doc.get("source", "?"), str(e)[:50]))

        return self.stats

# 测试入库
index = VectorIndex(dim=64)
pipeline = IngestionPipeline(index, dim=64, chunk_size=100, overlap=20)

docs = [
    {"content": "Python是一种面向对象的编程语言，支持继承多态封装。Python的语法简洁易读。", "source": "python_intro.txt"},
    {"content": "FastAPI是现代Python Web框架，支持异步编程和自动API文档生成。", "source": "fastapi.txt"},
    {"content": "向量数据库用于存储和检索高维向量数据，常用于语义搜索和推荐系统。", "source": "vector_db.txt"},
    {"content": "RAG检索增强生成结合了知识库检索和大语言模型，提升回答准确性。", "source": "rag_intro.txt"},
    {"content": "Python的pandas库用于数据分析，numpy用于科学计算。", "source": "data_science.txt"},
]

stats = pipeline.batch_ingest(docs)
print("入库统计: {}".format(json.dumps(stats, ensure_ascii=False)))
print("向量库大小: {} 条".format(index.size()))

# ============================================================
# 五、检索策略
# ============================================================

print("\n" + "=" * 60)
print("五、检索策略")
print("=" * 60)

# --- 5.1 稠密检索 (Dense Retrieval) ---
print("\n--- 5.1 稠密检索 (Dense Retrieval) ---")

class DenseRetriever:
    """稠密检索: 基于向量相似度"""

    def __init__(self, vector_index):
        self.index = vector_index

    def retrieve(self, query, top_k=5, filter_fn=None):
        """检索"""
        query_vec = l2_normalize(mock_embedding(query, self.index.dim))
        results = self.index.search(query_vec, top_k=top_k, filter_fn=filter_fn)
        return results

dense = DenseRetriever(index)
query = "Python 编程语言"
results = dense.retrieve(query, top_k=3)
print("查询: '{}'".format(query))
print("稠密检索结果:")
for i, r in enumerate(results):
    print(" {}. [得分:{:.4f}] {} ({})".format(
        i + 1, r["score"], r["text"][:50], r["metadata"]["source"]))

# --- 5.2 稀疏检索 (Sparse Retrieval / BM25) ---
print("\n--- 5.2 稀疏检索 (BM25) ---")

class BM25Retriever:
    """BM25 关键词检索"""

    def __init__(self, k1=1.5, b=0.75):
        self.k1 = k1
        self.b = b
        self.docs = []
        self.doc_tokens = []
        self.inverted_index = defaultdict(list)
        self.doc_len = []
        self.avg_doc_len = 0
        self.idf = {}
        self.N = 0

    def add(self, text, meta=None):
        """添加文档"""
        idx = len(self.docs)
        tokens = self._tokenize(text)
        self.docs.append(text)
        self.doc_tokens.append(tokens)
        self.doc_len.append(len(tokens))
        tf = Counter(tokens)
        for term, freq in tf.items():
            self.inverted_index[term].append((idx, freq))
        return idx

    def build(self):
        """构建索引"""
        self.N = len(self.docs)
        self.avg_doc_len = sum(self.doc_len) / max(self.N, 1)
        for term, postings in self.inverted_index.items():
            df = len(postings)
            self.idf[term] = math.log((self.N - df + 0.5) / (df + 0.5) + 1)

    def _tokenize(self, text):
        """分词（简化: 按字符+词组）"""
        text = text.lower()
        # 英文单词
        words = re.findall(r'[a-z]+', text)
        # 中文按2-gram
        chinese = re.findall(r'[\u4e00-\u9fff]+', text)
        for seg in chinese:
            for i in range(len(seg) - 1):
                words.append(seg[i:i+2])
            if len(seg) == 1:
                words.append(seg)
        return words

    def retrieve(self, query, top_k=5):
        """检索"""
        query_tokens = self._tokenize(query)
        scores = defaultdict(float)

        for term in query_tokens:
            if term not in self.inverted_index:
                continue
            idf = self.idf.get(term, 0)
            for doc_idx, tf in self.inverted_index[term]:
                dl = self.doc_len[doc_idx]
                norm = 1 - self.b + self.b * (dl / self.avg_doc_len) if self.avg_doc_len > 0 else 1
                score = idf * (tf * (self.k1 + 1)) / (tf + self.k1 * norm)
                scores[doc_idx] += score

        results = sorted(scores.items(), key=lambda x: -x[1])[:top_k]
        return [{"id": idx, "score": round(score, 6), "text": self.docs[idx]}
            for idx, score in results]

# 构建 BM25 索引
bm25 = BM25Retriever(k1=1.5, b=0.75)
for doc in docs:
    bm25.add(doc["content"])
    bm25.build()

bm25_results = bm25.retrieve("Python 编程", top_k=3)
print("查询: 'Python 编程'")
print("BM25 检索结果:")
for i, r in enumerate(bm25_results):
    print(" {}. [得分:{}] {}...".format(i + 1, r["score"], r["text"][:50]))

# --- 5.3 混合检索 (Hybrid) ---
print("\n--- 5.3 混合检索 (Hybrid + RRF) ---")

def reciprocal_rank_fusion(result_lists, weights=None, k=60):
    """RRF 融合"""
    if weights is None:
        weights = [1.0] * len(result_lists)
    rrf_scores = defaultdict(float)
    for result_list, weight in zip(result_lists, weights):
        for rank, result in enumerate(result_list):
            doc_id = result.get("id", result.get("text", ""))
            rrf_scores[doc_id] += weight / (k + rank + 1)
    return sorted(rrf_scores.items(), key=lambda x: -x[1])

class HybridRetriever:
    """混合检索: 稠密 + 稀疏 + RRF 融合"""

    def __init__(self, dense_retriever, sparse_retriever):
        self.dense = dense_retriever
        self.sparse = sparse_retriever

    def retrieve(self, query, top_k=5, dense_weight=0.7, sparse_weight=0.3):
        """混合检索"""
        # 稠密检索
        dense_results = self.dense.retrieve(query, top_k=top_k * 2)
        # 稀疏检索
        sparse_results = self.sparse.retrieve(query, top_k=top_k * 2)

        # 统一 ID (用文本作为ID)
        dense_formatted = [{"id": r["text"][:20], "score": r["score"], "text": r["text"]}
            for r in dense_results]
        sparse_formatted = [{"id": r["text"][:20], "score": r["score"], "text": r["text"]}
            for r in sparse_results]

        # RRF 融合
        fused = reciprocal_rank_fusion(
        [dense_formatted, sparse_formatted],
            weights=[dense_weight, sparse_weight]
        )

        # 整理结果
        text_map = {}
        for r in dense_results + sparse_results:
            text_map[r["text"][:20]] = r["text"]

        results = []
        for doc_id, score in fused[:top_k]:
            results.append({
                "text": text_map.get(doc_id, ""),
                "rrf_score": round(score, 6),
            })
        return results

hybrid = HybridRetriever(dense, bm25)
hybrid_results = hybrid.retrieve("Python 编程", top_k=3)
print("查询: 'Python 编程'")
print("混合检索结果 (RRF):")
for i, r in enumerate(hybrid_results):
    print(" {}. [RRF:{}] {}...".format(i + 1, r["rrf_score"], r["text"][:50]))

# --- 5.4 重排序 (Rerank) ---
print("\n--- 5.4 重排序 (Rerank) ---")

class CrossEncoderReranker:
    """模拟 Cross-Encoder 重排序

实际使用: from sentence_transformers import CrossEncoder
model = CrossEncoder('cross-encoder/ms-marco-MiniLM-L-6-v2')
scores = model.predict([(query, doc) for doc in docs])
"""

    @staticmethod
    def rerank(query, documents, top_k=5):
        """重排序"""
        query_terms = set(re.findall(r'[\u4e00-\u9fff]+|[a-z]+', query.lower()))
        results = []
        for doc in documents:
            text = doc.get("text", doc.get("content", ""))
            doc_terms = set(re.findall(r'[\u4e00-\u9fff]+|[a-z]+', text.lower()))
            # 模拟 Cross-Encoder: 词汇重叠 + 位置加权
            overlap = len(query_terms & doc_terms)
            precision = overlap / max(len(query_terms), 1)
            recall = overlap / max(len(doc_terms), 1)
            f1 = 2 * precision * recall / (precision + recall) if (precision + recall) > 0 else 0
            # 添加微扰模拟模型评分
            score = f1 + random.gauss(0, 0.02)
            results.append({
                "text": text,
                "rerank_score": max(0, round(score, 4)),
                "source": doc.get("metadata", {}).get("source", doc.get("source", ""))
            })
        results.sort(key=lambda x: -x["rerank_score"])
        return results[:top_k]

# 先用稠密检索获取候选，再重排序
candidates = dense.retrieve("Python 编程", top_k=5)
reranked = CrossEncoderReranker.rerank("Python 编程", candidates, top_k=3)
print("查询: 'Python 编程'")
print("重排序结果:")
for i, r in enumerate(reranked):
    print(" {}. [Rerank:{}] {}...".format(i + 1, r["rerank_score"], r["text"][:50]))

print("""
检索策略对比:
┌──────────┬──────────────────────┬──────────────────────┐
│ 策略 │ 优点 │ 缺点 │
├──────────┼──────────────────────┼──────────────────────┤
│ 稠密检索 │ 语义理解强 │ 关键词匹配弱 │
│ (向量) │ 可跨语言 │ 专有名词可能不准 │
├──────────┼──────────────────────┼──────────────────────┤
│ 稀疏检索 │ 关键词精确 │ 无法理解语义 │
│ (BM25) │ 专有名词好 │ 词形变化不匹配 │
├──────────┼──────────────────────┼──────────────────────┤
│ 混合检索 │ 语义+关键词兼顾 │ 需维护两套索引 │
│ (Hybrid) │ 效果最好 │ 权重需要调优 │
├──────────┼──────────────────────┼──────────────────────┤
│ 重排序 │ 精度最高 │ 计算成本高 │
│ (Rerank) │ Cross-Encoder 交互 │ 需要额外模型 │
└──────────┴──────────────────────┴──────────────────────┘
""")


# ============================================================
# 六、生成与引用
# ============================================================

print("=" * 60)
print("六、生成与引用")
print("=" * 60)

# --- 6.1 Prompt 模板 ---
print("\n--- 6.1 Prompt 模板 ---")

class PromptTemplates:
    """RAG Prompt 模板"""

    @staticmethod
    def basic(context_docs, query):
        """基础模板"""
        context = "\n\n".join(
            "[{}] {}".format(i + 1, doc["text"])
            for i, doc in enumerate(context_docs)
        )
        return """请根据以下参考资料回答问题。

参考资料:
{context}

问题: {query}

回答:""".format(context=context, query=query)

    @staticmethod
    def with_citation(context_docs, query):
        """带引用模板"""
        context = "\n\n".join(
            "[{idx}] 来源: {source}\n内容: {text}".format(
                idx=i + 1,
                source=doc.get("source", doc.get("metadata", {}).get("source", "未知")),
                text=doc["text"]
            )
            for i, doc in enumerate(context_docs)
        )
        return """你是一个知识库问答助手。请严格基于以下参考资料回答问题。

要求:
1. 只使用参考资料中的信息回答
2. 在回答中标注信息来源，如 [1] [2]
3. 如果资料不足以回答，请说"根据现有资料，我无法回答这个问题"
4. 不要编造任何信息

参考资料:
{context}

问题: {query}

请回答:""".format(context=context, query=query)

    @staticmethod
    def structured(context_docs, query):
        """结构化输出模板"""
        context = "\n\n".join(
            "[{}] {}".format(i + 1, doc["text"][:100])
            for i, doc in enumerate(context_docs)
        )
        return """基于参考资料回答问题，以JSON格式输出。

参考资料:
{context}

问题: {query}

输出JSON格式:
{{
"answer": "回答内容",
"confidence": 0.0~1.0,
"sources": [1, 2],
"has_enough_info": true/false
}}

只输出JSON:""".format(context=context, query=query)

    @staticmethod
    def multi_hop(context_docs, query):
        """多跳推理模板"""
        context = "\n\n".join(
            "[{}] {}".format(i + 1, doc["text"])
            for i, doc in enumerate(context_docs)
        )
        return """请基于以下参考资料进行多步推理后回答问题。

推理步骤:
1. 先分析问题需要哪些信息
2. 从资料中找到相关信息
3. 进行推理连接不同信息
4. 给出最终答案

参考资料:
{context}

问题: {query}

请按步骤推理后回答:""".format(context=context, query=query)

# 测试 Prompt 生成
test_docs = [
    {"text": "Python是面向对象编程语言", "source": "python.txt"},
    {"text": "FastAPI是Web框架", "source": "fastapi.txt"},
]

print("基础模板:")
print(PromptTemplates.basic(test_docs, "Python是什么")[:200] + "...")

print("\n带引用模板:")
print(PromptTemplates.with_citation(test_docs, "Python是什么")[:200] + "...")

print("\n结构化模板:")
print(PromptTemplates.structured(test_docs, "Python是什么")[:200] + "...")

# --- 6.2 引用标注 ---
print("\n--- 6.2 引用标注 ---")

class CitationManager:
    """引用管理器"""

    @staticmethod
    def add_citations(answer, retrieved_docs):
        """为回答添加引用标注"""
        citations = []
        for i, doc in enumerate(retrieved_docs):
            source = doc.get("metadata", {}).get("source", doc.get("source", "未知"))
            chunk_id = doc.get("metadata", {}).get("chunk_id", "")
            score = doc.get("score", doc.get("rerank_score", 0))
            citations.append({
                "id": i + 1,
                "source": source,
                "chunk_id": chunk_id,
                "relevance_score": score,
                "text_preview": doc.get("text", "")[:100] + "..."
            })

        return {
            "answer": answer,
            "citations": citations,
            "citation_count": len(citations)
        }

    @staticmethod
    def format_response(answer, retrieved_docs):
        """格式化最终响应"""
        result = CitationManager.add_citations(answer, retrieved_docs)
        formatted = result["answer"] + "\n\n"
        formatted += "--- 参考来源 ---\n"
        for c in result["citations"]:
            formatted += "[{}] {} (相关度: {:.2f})\n".format(
                c["id"], c["source"], c["relevance_score"])
        return formatted

# 模拟回答
mock_answer = "Python是一种面向对象的编程语言，支持继承、多态和封装[1]。FastAPI是基于Python的Web框架[2]。"
formatted = CitationManager.format_response(mock_answer, test_docs)
print("格式化响应:")
print(formatted)

# --- 6.3 幻觉控制 ---
print("\n--- 6.3 幻觉控制 ---")

print("""
幻觉控制策略:
1. 限制回答范围: Prompt 中要求"只基于参考资料回答"
2. 兜底机制: 资料不足时回答"我不知道"
3. 置信度阈值: 检索分数过低时拒绝回答
4. 引用强制: 要求每句话标注来源
5. 事实校验: 对生成内容进行事实验证
6. 温度控制: LLM temperature 设为 0 (确定性输出)
""")


# ============================================================
# 七、高级 RAG 技术
# ============================================================

print("=" * 60)
print("七、高级 RAG 技术")
print("=" * 60)

# --- 7.1 查询改写 ---
print("\n--- 7.1 查询改写 (Query Rewrite) ---")

class QueryRewriter:
    """查询改写器"""

    @staticmethod
    def expand(query, synonyms=None):
        """查询扩展（同义词）"""
        default_synonyms = {
            "投资": ["理财", "配置", "资管"],
            "基金": ["公募", "私募", "产品"],
            "Python": ["Python语言", "派森"],
            "数据库": ["DB", "存储"],
            }
        synonyms = synonyms or default_synonyms
        expanded = [query]
        for key, syns in synonyms.items():
            if key in query:
                for syn in syns:
                    expanded.append(query.replace(key, syn))
        return list(set(expanded))

    @staticmethod
    def decompose(query):
        """查询分解（多子查询）"""
        # 简化: 按问号/逗号分解
        parts = re.split(r'[？?，,]', query)
        sub_queries = [p.strip() + "？" for p in parts if p.strip()]
        return sub_queries if len(sub_queries) > 1 else [query]

    @staticmethod
    def hyde(query):
        """HyDE: 假设性文档生成

原理: 让 LLM 先生成一个假设性答案，
用答案的向量去检索（比问题向量更接近答案文档）
"""
        # 模拟 LLM 生成的假设答案
        mock_answer = "关于{}的答案应该是包含相关概念和定义的文档段落。".format(query)
        return mock_answer

    @staticmethod
    def step_back(query):
        """Step-Back: 抽象到更广泛的问题"""
        # 简化: 去掉具体细节
        abstract = re.sub(r'\d+', '', query) # 去数字
        abstract = re.sub(r'[具体特定]', '', abstract)
        return abstract.strip()

query = "如何投资Python相关的基金"
print("原始查询: '{}'".format(query))
print("扩展: {}".format(QueryRewriter.expand(query)))
print("分解: {}".format(QueryRewriter.decompose("什么是Python？如何安装？")))
print("HyDE: '{}'".format(QueryRewriter.hyde(query)))
print("Step-Back: '{}'".format(QueryRewriter.step_back("2024年3月的Python投资策略")))

# --- 7.2 Self-RAG ---
print("\n--- 7.2 Self-RAG (自适应检索) ---")

print("""
Self-RAG: 模型自主决定是否需要检索

用户问题 → LLM 判断:
├── 简单问题 (如"1+1=?") → 直接回答，不检索
└── 复杂问题 (如"2024年基金表现") → 检索后回答

检索后再判断:
├── 检索结果相关 → 生成回答
└── 检索结果不相关 → 改写查询重新检索 或 回答"不知道"

关键: LLM 输出特殊 token 控制流程
[Retrieve] → 检索
[NoRetrieve] → 不检索
[Relevant] → 相关
[Irrelevant] → 不相关
[FullySupported] → 充分支持
[PartiallySupported] → 部分支持
""")

# --- 7.3 GraphRAG ---
print("\n--- 7.3 GraphRAG (知识图谱增强) ---")

print("""
GraphRAG (微软 2024):
结合知识图谱 + 向量检索

流程:
1. 文档分块 → 实体/关系抽取 → 构建知识图
2. 图聚类 → 生成社区摘要
3. 查询时:
├── 全局查询: 搜索社区摘要 (宏观问题)
└── 局部查询: 从实体出发搜索关联节点 (具体问题)

优势:
- 多跳推理能力强
- 全局视角理解文档
- 结构化知识路径可溯源

适用: 大规模文档集, 需要跨文档推理

vs 传统 RAG:
传统 RAG: 只检索文本片段, 无法跨文档
GraphRAG: 知识图谱连接不同文档, 可多跳推理
""")

# --- 7.4 多模态 RAG ---
print("\n--- 7.4 多模态 RAG ---")

print("""
多模态 RAG:
不仅检索文本，还检索图片、表格、音频

┌─────────────┐ ┌──────────────┐
│ 文本文档 │→ Embed │ 文本向量 │
│ 图片+描述 │→ CLIP │ 图文向量 │
│ 表格数据 │→ 编码 │ 表格向量 │
│ 音频转文字 │→ Embed │ 音频向量 │
└─────────────┘ └──────────────┘
│ │
↓ ↓
┌─────────────────────────────────────┐
│ 统一向量空间检索 │
└─────────────────────────────────────┘

CLIP 模型: 将图片和文本映射到同一向量空间
应用: 图文混合文档问答, 表格理解, 图表分析
""")

# --- 7.5 自适应分块路由 ---
print("\n--- 7.5 自适应检索路由 ---")

class AdaptiveRouter:
    """自适应检索路由"""

    @staticmethod
    def route(query, retrievers):
        """根据查询特征选择最佳检索器"""
        # 简化: 根据查询特征路由
        has_keywords = bool(re.search(r'[A-Za-z]+', query))
        has_chinese = bool(re.search(r'[\u4e00-\u9fff]', query))
        is_short = len(query) < 10

        if is_short and has_keywords:
            # 短查询+有英文: BM25 更精确
            return "sparse"
        elif has_chinese and len(query) > 15:
            # 长中文查询: 向量检索语义理解
            return "dense"
        else:
            # 默认: 混合检索
            return "hybrid"

router = AdaptiveRouter()
queries = [
    ("Python", "短英文关键词"),
    ("如何学习Python编程语言的基础知识", "长中文语义"),
    ("FastAPI vs Flask", "短英文对比"),
]
for q, desc in queries:
    route = router.route(q, {})
    print(" '{}': {} → {}".format(q, desc, route))

# ============================================================
# 八、RAG 评估与优化
# ============================================================

print("\n" + "=" * 60)
print("八、RAG 评估与优化")
print("=" * 60)

# --- 8.1 检索评估 ---
print("\n--- 8.1 检索评估 ---")

class RetrievalEvaluator:
    """检索质量评估"""

    @staticmethod
    def recall_at_k(retrieved_ids, relevant_ids, k=5):
        """Recall@K: 前K个结果中包含多少相关文档"""
        retrieved_top_k = retrieved_ids[:k]
        relevant_set = set(relevant_ids)
        if not relevant_set:
            return 0
        return len(set(retrieved_top_k) & relevant_set) / len(relevant_set)

    @staticmethod
    def mrr(retrieved_ids, relevant_ids):
        """MRR: 第一个相关结果的排名倒数"""
        relevant_set = set(relevant_ids)
        for i, rid in enumerate(retrieved_ids):
            if rid in relevant_set:
                return 1.0 / (i + 1)
        return 0

    @staticmethod
    def ndcg(retrieved_ids, relevant_ids, k=5):
        """NDCG@K"""
        dcg = 0
        for i, rid in enumerate(retrieved_ids[:k]):
            if rid in relevant_ids:
                dcg += 1 / math.log2(i + 2)
        # 理想 DCG
        ideal_hits = min(len(relevant_ids), k)
        idcg = sum(1 / math.log2(i + 2) for i in range(ideal_hits))
        return dcg / idcg if idcg > 0 else 0

    @staticmethod
    def precision_at_k(retrieved_ids, relevant_ids, k=5):
        """Precision@K"""
        retrieved_top_k = retrieved_ids[:k]
        relevant_set = set(relevant_ids)
        if not retrieved_top_k:
            return 0
        return len(set(retrieved_top_k) & relevant_set) / len(retrieved_top_k)

# 模拟评估
retrieved = [1, 3, 5, 7, 2, 8, 4]
relevant = [1, 2, 5, 9]
print("检索结果 ID: {}".format(retrieved))
print("相关文档 ID: {}".format(relevant))
print("Recall@5: {:.2f}".format(RetrievalEvaluator.recall_at_k(retrieved, relevant, 5)))
print("Precision@5: {:.2f}".format(RetrievalEvaluator.precision_at_k(retrieved, relevant, 5)))
print("MRR: {:.4f}".format(RetrievalEvaluator.mrr(retrieved, relevant)))
print("NDCG@5: {:.4f}".format(RetrievalEvaluator.ndcg(retrieved, relevant, 5)))

# --- 8.2 生成评估 ---
print("\n--- 8.2 生成评估 ---")

class GenerationEvaluator:
    """生成质量评估"""

    @staticmethod
    def faithfulness(answer, context_docs):
        """忠实度: 回答是否基于检索到的上下文"""
        # 简化: 检查回答中的关键信息是否出现在上下文中
        context_text = " ".join(d.get("text", "") for d in context_docs)
        answer_terms = set(re.findall(r'[\u4e00-\u9fff]+', answer))
        context_terms = set(re.findall(r'[\u4e00-\u9fff]+', context_text))
        if not answer_terms:
            return 1.0
        return len(answer_terms & context_terms) / len(answer_terms)

    @staticmethod
    def answer_relevance(answer, query):
        """答案相关性: 回答是否与问题相关"""
        answer_terms = set(re.findall(r'[\u4e00-\u9fff]+|[a-z]+', answer.lower()))
        query_terms = set(re.findall(r'[\u4e00-\u9fff]+|[a-z]+', query.lower()))
        if not query_terms:
            return 0
        return len(answer_terms & query_terms) / len(query_terms)

    @staticmethod
    def context_relevance(context_docs, query):
        """上下文相关性: 检索到的文档是否与问题相关"""
        query_terms = set(re.findall(r'[\u4e00-\u9fff]+|[a-z]+', query.lower()))
        if not query_terms:
            return 0
        scores = []
        for doc in context_docs:
            doc_terms = set(re.findall(r'[\u4e00-\u9fff]+|[a-z]+', doc.get("text", "").lower()))
            overlap = len(query_terms & doc_terms) / len(query_terms)
            scores.append(overlap)
        return sum(scores) / len(scores) if scores else 0

# RAGAS 风格评估
print("RAGAS 评估框架:")
print("""
┌──────────────────┬──────────────────────────────────────┐
│ 指标 │ 含义 │
├──────────────────┼──────────────────────────────────────┤
│ 忠实度 │ 回答是否忠实于检索上下文(不幻觉) │
│ (Faithfulness) │ │
├──────────────────┼──────────────────────────────────────┤
│ 答案相关性 │ 回答是否直接回答了用户问题 │
│ (Answer Relev) │ │
├──────────────────┼──────────────────────────────────────┤
│ 上下文精确率 │ 检索的上下文中有多少是相关的 │
│ (Context Prec) │ │
├──────────────────┼──────────────────────────────────────┤
│ 上下文召回率 │ 相关信息是否都被检索到了 │
│ (Context Recall)│ │
└──────────────────┴──────────────────────────────────────┘
""")

# 评估示例
test_answer = "Python是面向对象编程语言，支持继承"
test_context = [{"text": "Python是面向对象的编程语言，支持继承多态封装"}]
test_query = "Python是什么"

print("评估示例:")
print(" 忠实度: {:.2f}".format(
    GenerationEvaluator.faithfulness(test_answer, test_context)))
print(" 答案相关性: {:.2f}".format(
    GenerationEvaluator.answer_relevance(test_answer, test_query)))
print(" 上下文相关性: {:.2f}".format(
    GenerationEvaluator.context_relevance(test_context, test_query)))

# --- 8.3 端到端评估 ---
print("\n--- 8.3 端到端评估 ---")

class RAGEvaluator:
    """RAG 端到端评估器"""

    @staticmethod
    def evaluate(query, retrieved_docs, answer, ground_truth=None):
        """端到端评估"""
        result = {
            "query": query,
            "retrieval_count": len(retrieved_docs),
            "avg_retrieval_score": 0,
            "faithfulness": GenerationEvaluator.faithfulness(answer, retrieved_docs),
            "answer_relevance": GenerationEvaluator.answer_relevance(answer, query),
            "context_relevance": GenerationEvaluator.context_relevance(retrieved_docs, query),
            }
        if retrieved_docs:
            scores = [d.get("score", d.get("rerank_score", 0)) for d in retrieved_docs]
            result["avg_retrieval_score"] = sum(scores) / len(scores)

        if ground_truth:
            # 与标准答案对比
            answer_terms = set(re.findall(r'[\u4e00-\u9fff]+', answer))
            truth_terms = set(re.findall(r'[\u4e00-\u9fff]+', ground_truth))
            if truth_terms:
                result["ground_truth_overlap"] = len(answer_terms & truth_terms) / len(truth_terms)

        return result

# 端到端评估示例
e2e_result = RAGEvaluator.evaluate(
    query="Python是什么",
    retrieved_docs=results,
    answer=mock_answer,
    ground_truth="Python是一种面向对象的编程语言"
)
print("端到端评估结果:")
print(json.dumps(e2e_result, ensure_ascii=False, indent=2))


# ============================================================
# 九、生产化实践
# ============================================================

print("\n" + "=" * 60)
print("九、生产化实践")
print("=" * 60)

# --- 9.1 缓存策略 ---
print("\n--- 9.1 缓存策略 ---")

class RAGCache:
    """RAG 缓存管理"""

    def __init__(self, max_size=100):
        self.cache = {}
        self.max_size = max_size
        self.hits = 0
        self.misses = 0

    def _hash_query(self, query):
        """查询哈希"""
        return hashlib.md5(query.encode()).hexdigest()

    def get(self, query):
        """获取缓存"""
        key = self._hash_query(query)
        if key in self.cache:
            self.hits += 1
            return self.cache[key]
        self.misses += 1
        return None

    def set(self, query, result):
        """设置缓存"""
        key = self._hash_query(query)
        if len(self.cache) >= self.max_size:
            # LRU: 移除最早的
            oldest = next(iter(self.cache))
            del self.cache[oldest]
        self.cache[key] = result

    def hit_rate(self):
        total = self.hits + self.misses
        return self.hits / total if total > 0 else 0

    def stats(self):
        return {
            "size": len(self.cache),
            "hits": self.hits,
            "misses": self.misses,
            "hit_rate": round(self.hit_rate(), 4)
        }

# 测试缓存
cache = RAGCache(max_size=5)
for q in ["Python", "FastAPI", "Python", "RAG", "Python", "数据库"]:
    cached = cache.get(q)
    if cached is None:
        cache.set(q, "answer_{}".format(q))
    print("缓存统计: {}".format(json.dumps(cache.stats(), ensure_ascii=False)))

# --- 9.2 增量更新 ---
print("\n--- 9.2 增量更新 ---")

class IncrementalUpdater:
    """增量更新管理"""

    def __init__(self):
        self.doc_hashes = {} # {source: content_hash}
        self.changes = {"added": 0, "updated": 0, "deleted": 0, "unchanged": 0}

    def check_and_update(self, source, content):
        """检查文档变更并更新"""
        content_hash = hashlib.md5(content.encode()).hexdigest()

        if source not in self.doc_hashes:
            self.changes["added"] += 1
            self.doc_hashes[source] = content_hash
            return "added"
        elif self.doc_hashes[source] != content_hash:
            self.changes["updated"] += 1
            self.doc_hashes[source] = content_hash
            return "updated"
        else:
            self.changes["unchanged"] += 1
            return "unchanged"

    def check_deletions(self, current_sources):
        """检查被删除的文档"""
        deleted = set(self.doc_hashes.keys()) - set(current_sources)
        for source in deleted:
            del self.doc_hashes[source]
            self.changes["deleted"] += 1
        return deleted

    def stats(self):
        return dict(self.changes)

# 测试增量更新
updater = IncrementalUpdater()
updater.check_and_update("doc1.txt", "内容1")
updater.check_and_update("doc2.txt", "内容2")
updater.check_and_update("doc1.txt", "内容1") # 未变
updater.check_and_update("doc2.txt", "内容2修改") # 更新
updater.check_and_update("doc3.txt", "内容3") # 新增
updater.check_deletions(["doc1.txt", "doc2.txt", "doc3.txt"])
print("增量更新统计: {}".format(json.dumps(updater.stats(), ensure_ascii=False)))

# --- 9.3 生产架构 ---
print("\n--- 9.3 生产架构 ---")

print("""
RAG 生产系统架构:

┌──────────────────────────────────────────────────────┐
│ API 层 │
│ FastAPI + SSE 流式 + WebSocket + 鉴权 │
└──────────────────────┬───────────────────────────────┘
│
┌──────────────────────┴───────────────────────────────┐
│ RAG 服务层 │
│ ┌──────────┐ ┌──────────┐ ┌──────────┐ │
│ │查询处理 │→│检索引擎 │→│生成服务 │ │
│ │(改写/扩展)│ │(混合检索) │ │(LLM调用) │ │
│ └──────────┘ └──────────┘ └──────────┘ │
│ │ │
│ ┌────────┴────────┐ │
│ │ 缓存层 │ │
│ │ (语义缓存+精确) │ │
│ └─────────────────┘ │
└──────────────────────┬───────────────────────────────┘
│
┌──────────────────────┴───────────────────────────────┐
│ 数据层 │
│ ┌────────┐ ┌────────┐ ┌────────┐ ┌────────┐ │
│ │向量库 │ │BM25索引│ │关系库 │ │对象存储│ │
│ │Milvus │ │ES │ │MySQL │ │MinIO │ │
│ └────────┘ └────────┘ └────────┘ └────────┘ │
└──────────────────────────────────────────────────────┘

┌──────────────────────────────────────────────────────┐
│ 运维层 │
│ 监控(Prometheus) | 日志(ELK) | 追踪(LangSmith) │
└──────────────────────────────────────────────────────┘

关键指标:
- 检索延迟 P95 < 50ms
- 生成延迟 P95 < 2s
- 检索召回率 > 90%
- 生成忠实度 > 85%
- 缓存命中率 > 30%
""")


# ============================================================
# 十、最佳实践总结
# ============================================================

print("\n" + "=" * 60)
print("十、最佳实践总结")
print("=" * 60)

print("""
RAG 项目落地清单:

数据准备:
[ ] 收集领域文档 (PDF/Word/HTML/数据库)
[ ] 清洗去重 (SimHash 指纹去重)
[ ] 元数据标注 (来源/时间/分类)

分块优化:
[ ] 实验不同分块大小 (128/256/512)
[ ] 实验不同重叠比例 (10%/20%/30%)
[ ] 尝试语义分块 vs 固定分块
[ ] 评估分块质量 (完整性/精确性)

检索优化:
[ ] 对比稠密 vs 稀疏 vs 混合
[ ] 调优 Top-K (5/10/20)
[ ] 加入 Rerank (Cross-Encoder)
[ ] 启用元数据过滤
[ ] 评估 Recall@K / NDCG

生成优化:
[ ] 设计 Prompt 模板 (带引用/兜底)
[ ] 调整 temperature (0~0.3)
[ ] 控制上下文长度 (Token 预算)
[ ] 实现流式输出

评估:
[ ] 建立评估集 (50~100 个 QA 对)
[ ] 评估检索 (Recall/NDCG)
[ ] 评估生成 (忠实度/相关性)
[ ] A/B 测试不同配置

生产化:
[ ] 实现缓存 (语义缓存)
[ ] 增量更新管道
[ ] 监控告警
[ ] 回归测试

常见问题与解决方案:
┌────────────────┬──────────────────────────────────┐
│ 问题 │ 解决方案 │
├────────────────┼──────────────────────────────────┤
│ 检索不到 │ 检查 Embedding 质量, 调整分块 │
│ 检索不准 │ 加 Rerank, 混合检索 │
│ 回答有幻觉 │ 加引用约束, 降温度, 兜底机制 │
│ 回答太简短 │ 调整 Prompt, 增加上下文 │
│ 延迟太高 │ 缓存, 预计算, 异步流式 │
│ 成本太高 │ 小模型初筛, 缓存, Token 预算 │
│ 多轮对话 │ 查询改写, 对话记忆管理 │
│ 跨文档推理 │ GraphRAG, 多跳检索 │
└────────────────┴──────────────────────────────────┘

学习路线:
入门: 理解 RAG 原理 → Chroma + LangChain 搭建简单 RAG
进阶: 实现分块策略 → 混合检索 → Rerank → 评估
应用: 高级 RAG (HyDE/Self-RAG/GraphRAG) → 生产化
生产: 缓存/增量更新/监控/多租户/安全

推荐资源:
LangChain RAG: https://python.langchain.com/docs/use_cases/question_answering/
LlamaIndex: https://docs.llamaindex.ai/
RAGAS: https://github.com/explodinggradients/ragas
GraphRAG: https://github.com/microsoft/graphrag
Chroma: https://docs.trychroma.com/
""")

print("=" * 60)
print("RAG 知识库系统完整学习指南 - 全部内容执行完毕！")
print("=" * 60)
