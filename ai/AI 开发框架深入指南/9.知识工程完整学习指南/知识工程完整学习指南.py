# -*- coding: utf-8 -*-
"""
知识工程完整学习指南
从文档处理到知识图谱的系统示例和详细说明

对应总纲(0.py) 二十(C5): 知识工程

目录:
  一、知识工程概述
  二、文档处理管道
  三、OCR 与文档智能
  四、信息抽取（NER/关系/事件）
  五、知识图谱构建
  六、图算法与推理
  七、实体链接与对齐
  八、LLM 增强知识工程
  九、知识库质量评估
  十、知识工程与 RAG 集成
  十一、最佳实践总结

兼容性说明:
  - 目标 Python 版本: 3.6.8
  - 使用纯 Python 实现核心算法（无第三方库依赖）
  - 实际使用: pip install PyMuPDF python-docx openpyxl paddleocr neo4j spacy
"""

import re
import math
import json
import hashlib
from collections import defaultdict, Counter

# ============================================================
# 一、知识工程概述
# ============================================================

print("=" * 60)
print("一、知识工程概述")
print("=" * 60)

print("""
知识工程 (Knowledge Engineering):
  将非结构化/半结构化数据转化为结构化知识的系统工程

数据层级:
  ┌──────────────────────────────┐
  │ 智慧 (Wisdom)  - 判断与决策   │  ← 人类/Agent 决策
  ├──────────────────────────────┤
  │ 知识 (Knowledge)- 关联与推理  │  ← 知识图谱、规则库
  ├──────────────────────────────┤
  │ 信息 (Information)- 加工后数据 │  ← 结构化数据、提取结果
  ├──────────────────────────────┤
  │ 数据 (Data)   - 原始记录      │  ← 文档、网页、数据库
  └──────────────────────────────┘

知识工程 vs 传统数据管理:
  传统: 存储数据 → 查询数据
  知识工程: 提取信息 → 构建知识 → 推理发现 → 辅助决策

核心环节:
  1. 文档处理: PDF/Word/HTML → 结构化文本
  2. 信息抽取: 从文本中提取实体、关系、事件
  3. 知识表示: 知识图谱（三元组）、本体（Schema）
  4. 知识存储: 图数据库 Neo4j / 三元组库
  5. 知识推理: 规则推理、路径搜索、关联发现
  6. 知识应用: 智能问答、辅助决策、推荐系统

与 AI 应用的关系:
  知识工程 → 为 RAG 提供结构化知识源
  知识工程 → 为 Agent 提供可推理的知识基础
  LLM → 增强知识抽取的自动化程度
""")

# ============================================================
# 二、文档处理管道
# ============================================================

print("=" * 60)
print("二、文档处理管道")
print("=" * 60)

# --- 2.1 文档类型与解析策略 ---
print("\n--- 2.1 文档类型与解析策略 ---")

print("""
文档类型与推荐解析库:

  ┌──────────┬──────────────────────┬──────────────────┐
  │ 格式     │ 推荐库                │ 特点              │
  ├──────────┼──────────────────────┼──────────────────┤
  │ PDF      │ PyMuPDF (fitz)        │ 文本+图片+布局    │
  │          │ pdfplumber            │ 擅长表格提取      │
  │          │ Unstructured           │ 统一管道          │
  ├──────────┼──────────────────────┼──────────────────┤
  │ Word     │ python-docx           │ 段落/表格/样式    │
  ├──────────┼──────────────────────┼──────────────────┤
  │ Excel    │ openpyxl / pandas     │ 表格数据          │
  ├──────────┼──────────────────────┼──────────────────┤
  │ PPT      │ python-pptx           │ 幻灯片内容        │
  ├──────────┼──────────────────────┼──────────────────┤
  │ HTML     │ BeautifulSoup / lxml  │ 网页结构化解析    │
  ├──────────┼──────────────────────┼──────────────────┤
  │ Markdown │ markdown / mistune    │ 轻量标记          │
  ├──────────┼──────────────────────┼──────────────────┤
  │ 图片     │ OCR (PaddleOCR)        │ 需要 OCR 识别    │
  └──────────┴──────────────────────┴──────────────────┘
""")

# --- 2.2 文档结构化解析 ---
print("\n--- 2.2 文档结构化解析 ---")

class DocumentSection:
    """文档章节"""
    def __init__(self, title, level=1):
        self.title = title
        self.level = level
        self.content = ""
        self.children = []
        self.tables = []
        self.metadata = {}

    def to_dict(self):
        return {
            "title": self.title,
            "level": self.level,
            "content": self.content[:100] + "..." if len(self.content) > 100 else self.content,
            "children_count": len(self.children),
            "tables_count": len(self.tables),
        }

class DocumentParser:
    """文档解析器（模拟）"""

    @staticmethod
    def parse_markdown(text):
        """解析 Markdown 文本，构建文档结构树"""
        lines = text.split("\n")
        root = DocumentSection("Document", level=0)
        stack = [root]  # 用栈维护当前层级

        for line in lines:
            # 检测标题
            match = re.match(r'^(#{1,6})\s+(.+)$', line)
            if match:
                level = len(match.group(1))
                title = match.group(2).strip()
                section = DocumentSection(title, level)

                # 弹出栈直到找到父级
                while len(stack) > 1 and stack[-1].level >= level:
                    stack.pop()

                stack[-1].children.append(section)
                stack.append(section)
            else:
                # 正文内容
                if stack:
                    stack[-1].content += line + "\n"

        return root

# 示例: 解析 Markdown 文档
sample_md = """# 基金研究报告

## 一、市场概况
2024年A股市场整体呈现震荡格局。

## 二、行业分析
### 2.1 新能源
新能源汽车销量持续增长。

### 2.2 半导体
芯片国产化进程加速。

## 三、投资建议
建议关注科技成长方向。
"""

doc = DocumentParser.parse_markdown(sample_md)

def print_doc_tree(section, indent=0):
    """打印文档树"""
    prefix = "  " * indent
    print("{}{} {}".format(prefix, "#" * section.level, section.title))
    if section.content.strip():
        content_preview = section.content.strip()[:50]
        print("{}  内容: {}".format(prefix, content_preview))
    for child in section.children:
        print_doc_tree(child, indent + 1)

print("解析结果:")
print_doc_tree(doc)

# --- 2.3 表格提取 ---
print("\n--- 2.3 表格提取 ---")

class TableExtractor:
    """表格提取器"""

    @staticmethod
    def parse_markdown_table(text):
        """解析 Markdown 表格"""
        lines = [l.strip() for l in text.strip().split("\n") if l.strip()]
        if len(lines) < 2:
            return []

        # 第一行是表头
        headers = [h.strip() for h in lines[0].split("|") if h.strip()]

        # 第二行是分隔符（跳过）
        data_lines = lines[2:] if len(lines) > 2 else []

        rows = []
        for line in data_lines:
            cells = [c.strip() for c in line.split("|") if c.strip()]
            if cells:
                row = dict(zip(headers, cells))
                rows.append(row)

        return {"headers": headers, "rows": rows}

table_text = """| 基金名称 | 类型   | 近一年收益 | 规模(亿) |
|---------|--------|-----------|---------|
| 成长A   | 股票型 | 25.3%     | 50.2    |
| 价值B   | 混合型 | 12.8%     | 30.5    |
| 债券C   | 债券型 | 5.2%      | 100.0   |"""

table = TableExtractor.parse_markdown_table(table_text)
print("表头: {}".format(table["headers"]))
for row in table["rows"]:
    print("  {}".format(row))

# --- 2.4 文档分块 ---
print("\n--- 2.4 文档分块 ---")

class TextChunker:
    """文本分块器"""

    @staticmethod
    def chunk_by_size(text, chunk_size=200, overlap=50):
        """按固定大小分块（带重叠）"""
        chunks = []
        start = 0
        while start < len(text):
            end = start + chunk_size
            chunk = text[start:end]
            chunks.append(chunk)
            start = end - overlap  # 重叠部分
        return chunks

    @staticmethod
    def chunk_by_paragraph(text, max_size=500):
        """按段落分块"""
        paragraphs = text.split("\n\n")
        chunks = []
        current = ""
        for para in paragraphs:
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
    def chunk_by_semantic(text):
        """语义分块（简化版：按标题分段）"""
        pattern = re.compile(r'(^#{1,3}\s.+)', re.MULTILINE)
        matches = list(pattern.finditer(text))
        if not matches:
            return [text.strip()] if text.strip() else []
        sections = []
        for i, m in enumerate(matches):
            start = m.start()
            end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
            sections.append(text[start:end].strip())
        return sections

long_text = """
# 概述
Python 是一门通用编程语言。

# 语法特点
Python 使用缩进来表示代码块，而非大括号。
这使得 Python 代码更加简洁易读。

# 应用领域
Python 广泛应用于 Web 开发、数据分析、人工智能等领域。
在金融行业，Python 常用于量化交易和风险建模。
"""

print("固定大小分块 (100字符, 重叠20):")
for i, chunk in enumerate(TextChunker.chunk_by_size(long_text, 100, 20)):
    print("  Chunk {}: {}...".format(i, chunk.strip()[:40]))

print("\n段落分块:")
for i, chunk in enumerate(TextChunker.chunk_by_paragraph(long_text)):
    print("  Chunk {}: {}...".format(i, chunk.strip()[:40]))

print("\n语义分块:")
for i, chunk in enumerate(TextChunker.chunk_by_semantic(long_text)):
    print("  Chunk {}: {}...".format(i, chunk.strip()[:40]))

# --- 2.5 文档去重与指纹 ---
print("\n--- 2.5 文档去重与指纹 ---")

class DocumentFingerprint:
    """文档指纹（SimHash 简化版）"""

    @staticmethod
    def shingle_hash(text, k=3):
        """k-shingle + 哈希"""
        text = re.sub(r'\s+', ' ', text.lower())
        shingles = [text[i:i+k] for i in range(len(text) - k + 1)]
        hashes = [int(hashlib.md5(s.encode()).hexdigest()[:8], 16) for s in shingles]
        return hashes

    @staticmethod
    def hamming_distance(h1, h2):
        """汉明距离"""
        x = h1 ^ h2
        dist = 0
        while x:
            dist += x & 1
            x >>= 1
        return dist

    @staticmethod
    def simhash(text, k=3, hash_bits=64):
        """SimHash 指纹"""
        shingles = DocumentFingerprint.shingle_hash(text, k)
        if not shingles:
            return 0
        # 简化: 取模到 hash_bits 位
        v = [0] * hash_bits
        for h in shingles:
            for i in range(hash_bits):
                bit = (h >> i) & 1
                v[i] += 1 if bit else -1
        # 生成指纹
        fingerprint = 0
        for i in range(hash_bits):
            if v[i] > 0:
                fingerprint |= (1 << i)
        return fingerprint

doc1 = "Python is a programming language for data science"
doc2 = "Python is a programming language for machine learning"
doc3 = "Java is a programming language for enterprise applications"

fp1 = DocumentFingerprint.simhash(doc1)
fp2 = DocumentFingerprint.simhash(doc2)
fp3 = DocumentFingerprint.simhash(doc3)

print("文档1 指纹: {:x}".format(fp1))
print("文档2 指纹: {:x}".format(fp2))
print("文档3 指纹: {:x}".format(fp3))
print("Doc1 vs Doc2 汉明距离: {}".format(
    DocumentFingerprint.hamming_distance(fp1, fp2)))
print("Doc1 vs Doc3 汉明距离: {}".format(
    DocumentFingerprint.hamming_distance(fp1, fp3)))


# ============================================================
# 三、OCR 与文档智能
# ============================================================

print("\n" + "=" * 60)
print("三、OCR 与文档智能")
print("=" * 60)

# --- 3.1 OCR 流程概述 ---
print("\n--- 3.1 OCR 流程概述 ---")

print("""
OCR (Optical Character Recognition) 光学字符识别

流程:
  图片输入 → 预处理 → 文本检测 → 文本识别 → 后处理 → 结构化输出

  预处理:     去噪、二值化、倾斜矫正、对比度增强
  文本检测:   找到图片中文字区域 (DB, PSENet, EAST)
  文本识别:   识别文字内容 (CRNN, SVTR, ABINet)
  后处理:     拼写纠正、格式还原

常用 OCR 引擎:
  PaddleOCR:   百度开源，中文识别最强
  Tesseract:   Google 开源，多语言支持
  云端 OCR:    阿里云/腾讯云/Azure OCR API
  商业 OCR:    ABBYY FineReader

文档智能:
  版面分析:   划分标题/正文/表格/图片/页眉页脚区域
  表格识别:   检测表格线 → 恢复表格结构 → 单元格内容提取
  公式识别:   数学公式 → LaTeX
  印章检测:   检测并移除印章干扰
  阅读顺序:   多栏文档的正确阅读顺序还原
""")

# --- 3.2 版面分析（模拟）---
print("\n--- 3.2 版面分析（模拟） ---")

class LayoutRegion:
    """版面区域"""
    def __init__(self, region_type, bbox, content=""):
        self.type = region_type  # title, text, table, image, header, footer
        self.bbox = bbox        # (x0, y0, x1, y1)
        self.content = content

    def __repr__(self):
        return "{} at {} : {}".format(
            self.type, self.bbox, self.content[:30] + "..." if len(self.content) > 30 else self.content)

class LayoutAnalyzer:
    """版面分析器（模拟）"""

    @staticmethod
    def analyze(regions):
        """分析版面区域，还原文档结构"""
        result = {"title": [], "body": [], "tables": [], "images": []}

        for region in regions:
            if region.type == "title":
                result["title"].append(region.content)
            elif region.type == "text":
                result["body"].append(region.content)
            elif region.type == "table":
                result["tables"].append(region.content)
            elif region.type == "image":
                result["images"].append("图片: {}".format(region.bbox))

        return result

# 模拟检测到的区域
regions = [
    LayoutRegion("title", (100, 50, 500, 80), "2024年基金市场分析报告"),
    LayoutRegion("text", (100, 100, 500, 200), "本报告分析了2024年基金市场的整体走势..."),
    LayoutRegion("table", (100, 220, 500, 350), "基金名称|类型|收益率\n成长A|股票型|25.3%"),
    LayoutRegion("image", (100, 370, 500, 500), ""),
    LayoutRegion("text", (100, 520, 500, 600), "从上图可以看出，市场整体呈现上涨趋势..."),
]

layout = LayoutAnalyzer.analyze(regions)
print("标题: {}".format(layout["title"]))
print("正文段落: {}个".format(len(layout["body"])))
print("表格: {}个".format(len(layout["tables"])))
print("图片: {}个".format(len(layout["images"])))


# ============================================================
# 四、信息抽取
# ============================================================

print("\n" + "=" * 60)
print("四、信息抽取（NER/关系/事件）")
print("=" * 60)

# --- 4.1 命名实体识别 (NER) ---
print("\n--- 4.1 命名实体识别 (NER) ---")

class NER:
    """命名实体识别（基于规则+词典匹配）"""

    def __init__(self):
        # 词典
        self.entity_dict = {
            "PERSON": ["张三", "李四", "王五", "张明"],
            "ORG": ["中国银行", "工商银行", "华夏基金", "南方基金", "中国证监会"],
            "LOCATION": ["北京", "上海", "深圳", "广州"],
            "FUND": ["成长A", "价值B", "债券C", "指数D"],
            "DATE": [],  # 用正则匹配
        }
        # 构建反向索引
        self.entity_index = {}
        for etype, entities in self.entity_dict.items():
            for e in entities:
                self.entity_index[e] = etype

    def extract(self, text):
        """抽取实体"""
        entities = []

        # 词典匹配
        for name, etype in sorted(self.entity_index.items(),
            key=lambda x: -len(x[0])):
            idx = 0
            while True:
                pos = text.find(name, idx)
                if pos == -1:
                    break
                entities.append({
                    "text": name,
                    "type": etype,
                    "start": pos,
                    "end": pos + len(name)
                })
                idx = pos + len(name)

        # 日期匹配（正则）
        date_pattern = r'\d{4}年\d{1,2}月\d{1,2}日|\d{4}-\d{1,2}-\d{1,2}|\d{4}年\d{1,2}月'
        for match in re.finditer(date_pattern, text):
            entities.append({
                "text": match.group(),
                "type": "DATE",
                "start": match.start(),
                "end": match.end()
            })

        # 数字百分比
        pct_pattern = r'\d+\.?\d*%'
        for match in re.finditer(pct_pattern, text):
            entities.append({
                "text": match.group(),
                "type": "PERCENT",
                "start": match.start(),
                "end": match.end()
            })

        # 金额
        amount_pattern = r'\d+\.?\d*[亿万]元'
        for match in re.finditer(amount_pattern, text):
            entities.append({
                "text": match.group(),
                "type": "MONEY",
                "start": match.start(),
                "end": match.end()
            })

        # 去重并排序
        seen = set()
        unique = []
        for e in sorted(entities, key=lambda x: x["start"]):
            key = (e["text"], e["type"], e["start"])
            if key not in seen:
                seen.add(key)
                unique.append(e)

        return unique

    def bio_tagging(self, text, entities):
        """BIO 序列标注"""
        tags = ["O"] * len(text)
        for e in entities:
            tags[e["start"]] = "B-" + e["type"]
            for i in range(e["start"] + 1, e["end"]):
                tags[i] = "I-" + e["type"]

        # 显示
        result = []
        for char, tag in zip(text, tags):
            if tag != "O":
                result.append("{}({})".format(char, tag))
            else:
                result.append(char)
        return "".join(result)

ner = NER()

text = "2024年3月15日，张三在中国银行购买了成长A基金，投资金额为50万元，近一年收益率为25.3%。"
entities = ner.extract(text)

print("文本: {}".format(text))
print("实体:")
for e in entities:
    print("  {} [{}]: {}-{}".format(e["text"], e["type"], e["start"], e["end"]))

print("\nBIO 标注:")
print(ner.bio_tagging(text, entities))

# --- 4.2 关系抽取 ---
print("\n--- 4.2 关系抽取 ---")

class RelationExtractor:
    """关系抽取（基于模板匹配）"""

    def __init__(self):
        # 关系模板
        self.templates = {
            "投资": [
                r'(?P<subject>.+?)投资了?(?P<object>.+?)基金',
                r'(?P<subject>.+?)购买.{0,2}(?P<object>.+?)基金',
            ],
            "任职": [
                r'(?P<subject>.+?)在(?P<object>.+?)工作',
                r'(?P<subject>.+?)是(?P<object>.+?)的',
            ],
            "管理": [
                r'(?P<subject>.+?)管理(?P<object>.+?)',
                r'(?P<subject>.+?)是(?P<object>.+?)的基金经理',
            ],
            "位于": [
                r'(?P<subject>.+?)位于(?P<object>.+?)',
            ],
        }

    def extract(self, text, entities):
        """抽取关系三元组"""
        # 构建实体查找索引
        entity_texts = {}
        for e in entities:
            entity_texts[e["text"]] = e["type"]

        triples = []
        for relation, patterns in self.templates.items():
            for pattern in patterns:
                for match in re.finditer(pattern, text):
                    subj = match.group("subject").strip()
                    obj = match.group("object").strip()

                    # 验证抽取的实体
                    if subj in entity_texts and obj in entity_texts:
                        triples.append({
                            "subject": subj,
                            "subject_type": entity_texts[subj],
                            "relation": relation,
                            "object": obj,
                            "object_type": entity_texts[obj],
                        })
                    elif subj and obj:
                        triples.append({
                            "subject": subj,
                            "subject_type": entity_texts.get(subj, "UNKNOWN"),
                            "relation": relation,
                            "object": obj,
                            "object_type": entity_texts.get(obj, "UNKNOWN"),
                        })

        return triples

    def co_occurrence_relations(self, text, entities, window=10):
        """基于共现的关系抽取"""
        triples = []
        # 同一句子中的实体可能有关系
        sentences = re.split(r'[。！？\n]', text)
        for sent in sentences:
            sent_entities = [e for e in entities if e["text"] in sent]
            for i in range(len(sent_entities)):
                for j in range(i + 1, len(sent_entities)):
                    e1, e2 = sent_entities[i], sent_entities[j]
                    if e1["type"] != e2["type"]:
                        triples.append({
                            "subject": e1["text"],
                            "subject_type": e1["type"],
                            "relation": "CO_OCCUR",
                            "object": e2["text"],
                            "object_type": e2["type"],
                        })
        return triples

re_ext = RelationExtractor()
relations = re_ext.extract(text, entities)
print("关系三元组:")
for t in relations:
    print("  ({}/{}) -[{}]-> ({}/{})".format(
        t["subject"], t["subject_type"],
        t["relation"],
        t["object"], t["object_type"]))

# --- 4.3 事件抽取 ---
print("\n--- 4.3 事件抽取 ---")

class EventExtractor:
    """事件抽取（基于触发词）"""

    def __init__(self):
        self.trigger_words = {
            "投资": {"type": "INVEST_EVENT", "args": ["投资人", "投资标的", "金额", "日期"]},
            "购买": {"type": "PURCHASE_EVENT", "args": ["购买人", "购买品", "金额"]},
            "成立": {"type": "ESTABLISH_EVENT", "args": ["主体", "日期"]},
            "发布": {"type": "RELEASE_EVENT", "args": ["发布者", "发布内容", "日期"]},
            "任命": {"type": "APPOINT_EVENT", "args": ["任命人", "被任命人", "职位"]},
        }

    def extract(self, text, entities):
        """提取事件"""
        events = []
        entity_by_pos = {e["start"]: e for e in entities}

        for trigger, info in self.trigger_words.items():
            idx = 0
            while True:
                pos = text.find(trigger, idx)
                if pos == -1:
                    break

                # 找到触发词附近的实体作为事件参数
                event = {
                    "trigger": trigger,
                    "trigger_pos": pos,
                    "type": info["type"],
                    "arguments": {}
                }

                # 在触发词前后查找实体
                for e in entities:
                    dist = abs(e["start"] - pos)
                    if dist < 20: # 距离阈值
                        # 按类型分配角色
                        if e["type"] == "PERSON":
                            if "投资人" not in event["arguments"]:
                                event["arguments"]["投资人"] = e["text"]
                        elif e["type"] == "FUND":
                            event["arguments"]["投资标的"] = e["text"]
                        elif e["type"] == "MONEY":
                            event["arguments"]["金额"] = e["text"]
                        elif e["type"] == "DATE":
                            event["arguments"]["日期"] = e["text"]
                        elif e["type"] == "ORG":
                            event["arguments"]["机构"] = e["text"]

                if event["arguments"]:
                    events.append(event)

                idx = pos + len(trigger)

        return events

evt_ext = EventExtractor()
events = evt_ext.extract(text, entities)
print("事件:")
for ev in events:
    print(" 类型: {} 触发词: {} 参数: {}".format(
        ev["type"], ev["trigger"], ev["arguments"]))


# ============================================================
# 五、知识图谱构建
# ============================================================

print("\n" + "=" * 60)
print("五、知识图谱构建")
print("=" * 60)

# --- 5.1 知识图谱数据结构 ---
print("\n--- 5.1 知识图谱数据结构 ---")

class KnowledgeGraph:
    """知识图谱（内存图数据库）"""

    def __init__(self):
        self.entities = {} # {id: {name, type, properties}}
        self.relations = [] # [{subject, predicate, object, properties}]
        self._entity_name_index = {} # {name: id}

    def add_entity(self, name, etype, properties=None):
        """添加实体"""
        if name in self._entity_name_index:
            eid = self._entity_name_index[name]
            if properties:
                self.entities[eid]["properties"].update(properties)
            return eid

        eid = len(self.entities)
        self.entities[eid] = {
            "id": eid,
            "name": name,
            "type": etype,
            "properties": properties or {}
        }
        self._entity_name_index[name] = eid
        return eid

    def add_relation(self, subject_name, predicate, object_name, properties=None):
        """添加关系（三元组）"""
        sid = self.add_entity(subject_name, "UNKNOWN")
        oid = self.add_entity(object_name, "UNKNOWN")
        self.relations.append({
            "subject": sid,
            "predicate": predicate,
            "object": oid,
            "properties": properties or {}
        })

    def add_triple(self, subj_name, subj_type, predicate, obj_name, obj_type):
        """添加带类型的完整三元组"""
        sid = self.add_entity(subj_name, subj_type)
        oid = self.add_entity(obj_name, obj_type)
        self.relations.append({
            "subject": sid,
            "predicate": predicate,
            "object": oid,
            "properties": {}
        })

    def query_by_entity(self, name):
        """查询实体关联的所有关系"""
        eid = self._entity_name_index.get(name)
        if eid is None:
            return []
        results = []
        for rel in self.relations:
            if rel["subject"] == eid or rel["object"] == eid:
                s = self.entities[rel["subject"]]["name"]
                o = self.entities[rel["object"]]["name"]
                results.append((s, rel["predicate"], o))
        return results

    def query_by_relation(self, predicate):
        """查询特定关系"""
        results = []
        for rel in self.relations:
            if rel["predicate"] == predicate:
                s = self.entities[rel["subject"]]["name"]
                o = self.entities[rel["object"]]["name"]
                results.append((s, o))
        return results

    def get_neighbors(self, name, depth=1):
        """获取邻居（BFS）"""
        eid = self._entity_name_index.get(name)
        if eid is None:
            return {}

        visited = set()
        result = {}
        queue = [(eid, 0)]

        while queue:
            node_id, level = queue.pop(0)
            if node_id in visited or level > depth:
                continue
            visited.add(node_id)

            node_name = self.entities[node_id]["name"]
            if level not in result:
                result[level] = []
                result[level].append(node_name)

            for rel in self.relations:
                if rel["subject"] == node_id and rel["object"] not in visited:
                    queue.append((rel["object"], level + 1))
                elif rel["object"] == node_id and rel["subject"] not in visited:
                    queue.append((rel["subject"], level + 1))

        return result

    def stats(self):
        """统计信息"""
        types = Counter(e["type"] for e in self.entities.values())
        rel_types = Counter(r["predicate"] for r in self.relations)
        return {
            "entities": len(self.entities),
            "relations": len(self.relations),
            "entity_types": dict(types),
            "relation_types": dict(rel_types)
        }

    def to_cypher_like(self):
        """生成 Cypher 风格的查询语句"""
        lines = []
        for rel in self.relations:
            s = self.entities[rel["subject"]]["name"]
            o = self.entities[rel["object"]]["name"]
            lines.append("({}) -[:{}]-> ({})".format(s, rel["predicate"], o))
        return lines

# 构建金融知识图谱
kg = KnowledgeGraph()

# 从之前抽取的信息添加到图谱
kg.add_triple("张三", "PERSON", "投资", "成长A", "FUND")
kg.add_triple("张三", "PERSON", "任职", "中国银行", "ORG")
kg.add_triple("成长A", "FUND", "管理人", "华夏基金", "ORG")
kg.add_triple("华夏基金", "ORG", "位于", "北京", "LOCATION")
kg.add_triple("李四", "PERSON", "投资", "价值B", "FUND")
kg.add_triple("价值B", "FUND", "管理人", "南方基金", "ORG")
kg.add_triple("南方基金", "ORG", "位于", "深圳", "LOCATION")
kg.add_triple("王五", "PERSON", "任职", "南方基金", "ORG")
kg.add_triple("张三", "PERSON", "居住", "上海", "LOCATION")

print("知识图谱统计: {}".format(kg.stats()))

print("\n张三的所有关系:")
for s, p, o in kg.query_by_entity("张三"):
    print(" {} -[{}]-> {}".format(s, p, o))

print("\n投资关系:")
for s, o in kg.query_by_relation("投资"):
    print(" {} 投资 {}".format(s, o))

print("\n张三的邻居 (2层):")
neighbors = kg.get_neighbors("张三", depth=2)
for level, names in sorted(neighbors.items()):
    print(" 层{}: {}".format(level, names))

# --- 5.2 本体设计 ---
print("\n--- 5.2 本体设计 ---")

class Ontology:
    """本体 Schema"""

    def __init__(self):
        self.classes = {}
        self.properties = {}
        self.hierarchy = {}

    def add_class(self, name, parent=None, properties=None):
        self.classes[name] = {
            "parent": parent,
            "properties": properties or []
        }
        if parent:
            if parent not in self.hierarchy:
                self.hierarchy[parent] = []
            self.hierarchy[parent].append(name)

    def add_property(self, name, domain, range_type, cardinality="1:1"):
        self.properties[name] = {
            "domain": domain,
            "range": range_type,
            "cardinality": cardinality
        }

    def get_ancestors(self, cls):
        """获取所有祖先类"""
        ancestors = []
        current = self.classes.get(cls, {}).get("parent")
        while current:
            ancestors.append(current)
            current = self.classes.get(current, {}).get("parent")
        return ancestors

    def is_subclass_of(self, child, parent):
        """判断是否是子类"""
        return parent in self.get_ancestors(child)

    def display(self):
        print("类层级:")
        def show_tree(cls, indent=0):
            print(" " * indent + "├── {}".format(cls))
            for child in self.hierarchy.get(cls, []):
                show_tree(child, indent + 1)
        for cls in self.classes:
            if self.classes[cls]["parent"] is None:
                show_tree(cls)
        print("\n属性:")
        for name, info in self.properties.items():
            print(" {} [{} -> {}] ({})".format(
                name, info["domain"], info["range"], info["cardinality"]))

onto = Ontology()

# 定义金融领域本体
onto.add_class("Entity") # 顶层
onto.add_class("Person", parent="Entity")
onto.add_class("Organization", parent="Entity")
onto.add_class("FinancialProduct", parent="Entity")
onto.add_class("Fund", parent="FinancialProduct")
onto.add_class("Bond", parent="FinancialProduct")
onto.add_class("Stock", parent="FinancialProduct")
onto.add_class("Location", parent="Entity")

onto.add_property("投资", "Person", "FinancialProduct", "1:N")
onto.add_property("管理", "Organization", "FinancialProduct", "1:N")
onto.add_property("位于", "Organization", "Location", "1:1")
onto.add_property("任职", "Person", "Organization", "N:1")

onto.display()
print("\nFund 是 FinancialProduct 的子类: {}".format(
    onto.is_subclass_of("Fund", "FinancialProduct")))
print("Fund 是 Entity 的子类: {}".format(
    onto.is_subclass_of("Fund", "Entity")))

# --- 5.3 Neo4j Cypher 查询 ---
print("\n--- 5.3 Neo4j Cypher 查询 ---")

print("""
Neo4j 图数据库 - Cypher 查询语言

常用 Cypher 查询:

// 创建节点
CREATE (p:Person {name: '张三'})
CREATE (f:Fund {name: '成长A', type: '股票型'})
CREATE (o:Organization {name: '华夏基金'})

// 创建关系
MATCH (p:Person {name: '张三'}), (f:Fund {name: '成长A'})
CREATE (p)-[:INVESTED_IN {amount: '50万'}]->(f)

// 查询
// 张三投资了什么基金?
MATCH (p:Person {name: '张三'})-[:INVESTED_IN]->(f:Fund)
RETURN f.name, f.type

// 基金管理人是谁?
MATCH (o:Organization)-[:MANAGES]->(f:Fund {name: '成长A'})
RETURN o.name

// 2跳查询: 张三投资的基金的管理人在哪里?
MATCH (p:Person {name: '张三'})-[:INVESTED_IN]->(f:Fund)<-[:MANAGES]-(o:Organization)-[:LOCATED_IN]->(l:Location)
RETURN p.name, f.name, o.name, l.name

// 最短路径
MATCH path = shortestPath(
(p1:Person {name: '张三'})-[*]-(p2:Person {name: '李四'})
)
RETURN path

// 统计每个机构管理的基金数量
MATCH (o:Organization)-[:MANAGES]->(f:Fund)
RETURN o.name, count(f) AS fund_count
ORDER BY fund_count DESC
""")

print("知识图谱中的 Cypher 风格表示:")
for line in kg.to_cypher_like():
    print(" {}".format(line))


# ============================================================
# 六、图算法与推理
# ============================================================

print("\n" + "=" * 60)
print("六、图算法与推理")
print("=" * 60)

# --- 6.1 图的表示与遍历 ---
print("\n--- 6.1 图的表示与遍历 ---")

class GraphAlgorithms:
    """图算法集合"""

    @staticmethod
    def build_adjacency_list(kg):
        """从知识图谱构建邻接表"""
        adj = defaultdict(list)
        for rel in kg.relations:
            s = rel["subject"]
            o = rel["object"]
            adj[s].append((o, rel["predicate"]))
            adj[o].append((s, rel["predicate"])) # 无向图
        return adj

    @staticmethod
    def bfs_shortest_path(adj, start, end):
        """BFS 最短路径"""
        if start == end:
            return [start]
        visited = {start}
        queue = [(start, [start])]
        while queue:
            node, path = queue.pop(0)
            for neighbor, _ in adj.get(node, []):
                if neighbor == end:
                    return path + [neighbor]
                if neighbor not in visited:
                    visited.add(neighbor)
                    queue.append((neighbor, path + [neighbor]))
        return []

    @staticmethod
    def dfs_all_paths(adj, start, end, max_depth=5):
        """DFS 所有路径"""
        paths = []
        def _dfs(node, path, visited):
            if node == end:
                paths.append(list(path))
                return
            if len(path) >= max_depth:
                return
            for neighbor, _ in adj.get(node, []):
                if neighbor not in visited:
                    visited.add(neighbor)
                    path.append(neighbor)
                    _dfs(neighbor, path, visited)
                    path.pop()
                    visited.remove(neighbor)
        _dfs(start, [start], {start})
        return paths

    @staticmethod
    def pagerank(adj, iterations=20, damping=0.85):
        """PageRank 算法"""
        nodes = set()
        for s, neighbors in adj.items():
            nodes.add(s)
            for n, _ in neighbors:
                nodes.add(n)

        n = len(nodes)
        if n == 0:
            return {}
        pr = {node: 1.0 / n for node in nodes}

        for _ in range(iterations):
            new_pr = {}
            for node in nodes:
                rank = (1 - damping) / n
                for other, neighbors in adj.items():
                    if other == node:
                        continue
                    out_degree = len(neighbors)
                    if out_degree > 0:
                        for neighbor, _ in neighbors:
                            if neighbor == node:
                                rank += damping * pr[other] / out_degree
                new_pr[node] = rank
            pr = new_pr

        return pr

    @staticmethod
    def community_detection(adj):
        """简单的社区检测（基于连通分量）"""
        visited = set()
        communities = []

        nodes = set()
        for s, neighbors in adj.items():
            nodes.add(s)
            for n, _ in neighbors:
                nodes.add(n)

        for node in nodes:
            if node not in visited:
                # BFS 找到连通分量
                component = []
                queue = [node]
                visited.add(node)
                while queue:
                    n = queue.pop(0)
                    component.append(n)
                    for neighbor, _ in adj.get(n, []):
                        if neighbor not in visited:
                            visited.add(neighbor)
                            queue.append(neighbor)
                communities.append(component)

        return communities

adj = GraphAlgorithms.build_adjacency_list(kg)

# 最短路径
zhangsan_id = kg._entity_name_index.get("张三")
lisi_id = kg._entity_name_index.get("李四")
path = GraphAlgorithms.bfs_shortest_path(adj, zhangsan_id, lisi_id)
if path:
    path_names = [kg.entities[nid]["name"] for nid in path]
    print("张三 → 李四 最短路径: {}".format(" -> ".join(path_names)))

# 所有路径
all_paths = GraphAlgorithms.dfs_all_paths(adj, zhangsan_id, lisi_id, max_depth=5)
print("张三 → 李四 所有路径 (最多5跳):")
for p in all_paths[:5]:
    path_names = [kg.entities[nid]["name"] for nid in p]
    print(" {}".format(" -> ".join(path_names)))

# PageRank
pr = GraphAlgorithms.pagerank(adj, iterations=10)
print("\nPageRank 排名:")
sorted_pr = sorted(pr.items(), key=lambda x: -x[1])
for nid, score in sorted_pr[:5]:
    print(" {}: {:.4f}".format(kg.entities[nid]["name"], score))

# 社区检测
communities = GraphAlgorithms.community_detection(adj)
print("\n社区检测 (连通分量):")
for i, comm in enumerate(communities):
    names = [kg.entities[nid]["name"] for nid in comm]
    print(" 社区{}: {}".format(i, names))

# --- 6.2 规则推理 ---
print("\n--- 6.2 规则推理 ---")

class RuleEngine:
    """规则推理引擎"""

    def __init__(self, kg):
        self.kg = kg
        self.rules = []

    def add_rule(self, name, condition, conclusion):
        """添加推理规则
condition: 函数(triples_set) -> bool
conclusion: 函数(kg) -> new_triples
"""
        self.rules.append({
            "name": name,
            "condition": condition,
            "conclusion": conclusion
        })

    def infer(self):
        """执行推理，添加新知识"""
        new_triples = []
        triples_set = set(
            (r["subject"], r["predicate"], r["object"])
            for r in self.kg.relations
        )

        for rule in self.rules:
            if rule["condition"](triples_set):
                added = rule["conclusion"](self.kg)
                if added:
                    new_triples.extend(added)

        return new_triples

# 定义推理规则
engine = RuleEngine(kg)

# 规则1: 传递性 - 如果 X 投资 基金Y, 基金Y 管理人 是 Z, 则 X 是 Z 的客户
def rule1_condition(triples_set):
    return any(s == "投资" for _, s, _ in triples_set)

def rule1_conclusion(kg):
    new = []
    invest_rels = [r for r in kg.relations if r["predicate"] == "投资"]
    manage_rels = [r for r in kg.relations if r["predicate"] == "管理"]

    for inv in invest_rels:
        for mgr in manage_rels:
            if inv["object"] == mgr["object"]:
                s_name = kg.entities[inv["subject"]]["name"]
                o_name = kg.entities[mgr["subject"]]["name"]
                new.append((s_name, "是客户", o_name))
                # 添加到图谱
                kg.add_triple(s_name, "PERSON", "是客户", o_name, "ORG")

    return new

engine.add_rule("客户推断", rule1_condition, rule1_conclusion)

print("推理前关系数: {}".format(len(kg.relations)))
new_triples = engine.infer()
print("推理后新增关系:")
for s, p, o in new_triples:
    print(" {} -[{}]-> {}".format(s, p, o))
print("推理后关系数: {}".format(len(kg.relations)))


# ============================================================
# 七、实体链接与对齐
# ============================================================

print("\n" + "=" * 60)
print("七、实体链接与对齐")
print("=" * 60)

print("\n--- 7.1 实体消歧 ---")

class EntityLinker:
    """实体链接器"""

    def __init__(self):
        # 知识库中的规范实体
        self.kb_entities = {
            "苹果": [
                {"id": "E001", "name": "苹果公司", "type": "ORG",
                    "aliases": ["Apple", "苹果公司", "Apple Inc"],
                    "description": "美国科技巨头，生产iPhone等产品"},
                {"id": "E002", "name": "苹果(水果)", "type": "CONCEPT",
                    "aliases": ["apple", "苹果", "水果苹果"],
                    "description": "一种常见水果"}
            ],
            "华夏基金": [
                {"id": "E003", "name": "华夏基金管理有限公司", "type": "ORG",
                    "aliases": ["华夏基金", "ChinaAMC", "华夏"],
                    "description": "中国知名基金管理公司"}
            ]
        }

    def link(self, mention, context=""):
        """实体链接"""
        candidates = []
        for key, entities in self.kb_entities.items():
            for e in entities:
                if mention in e["aliases"] or key in mention:
                    # 上下文匹配打分
                    score = self._context_score(e, context)
                    candidates.append({
                        "mention": mention,
                        "candidate": e,
                        "score": score
                    })

        candidates.sort(key=lambda x: -x["score"])
        return candidates

    def _context_score(self, entity, context):
        """上下文评分"""
        if not context:
            return 0.5
        score = 0
        desc_words = entity["description"].split()
        for word in desc_words:
            if word in context:
                score += 0.2
        # 别名匹配加分
        for alias in entity["aliases"]:
            if alias in context:
                score += 0.3
        return min(score, 1.0)

linker = EntityLinker()

# 测试实体消歧
test_cases = [
    ("苹果", "他买了苹果手机和Mac电脑"),
    ("苹果", "今天去超市买了苹果和香蕉"),
    ("华夏基金", "华夏基金的成长A表现不错"),
]

for mention, context in test_cases:
    results = linker.link(mention, context)
    print("提及: '{}' 上下文: '{}'".format(mention, context))
    for r in results[:2]:
        print(" -> {} ({}) 得分: {:.2f}".format(
            r["candidate"]["name"], r["candidate"]["id"], r["score"]))

# --- 7.2 实体对齐 ---
print("\n--- 7.2 实体对齐 ---")

print("""
实体对齐 (Entity Alignment):
不同数据源中的同一实体需要合并

数据源A: "华夏基金管理有限公司"
数据源B: "华夏基金"
数据源C: "ChinaAMC"
→ 都指向同一实体

方法:
1. 字符串相似度 (编辑距离, Jaccard, Jaro-Winkler)
2. 属性相似度 (同类型、同行业)
3. 关系相似度 (连接的实体相似)
4. 嵌入相似度 (实体向量表示)
""")

def edit_distance(s1, s2):
    """编辑距离（Levenshtein）"""
    m, n = len(s1), len(s2)
    dp = [[0] * (n + 1) for _ in range(m + 1)]
    for i in range(m + 1):
        dp[i][0] = i
    for j in range(n + 1):
        dp[0][j] = j
    for i in range(1, m + 1):
        for j in range(1, n + 1):
            if s1[i-1] == s2[j-1]:
                dp[i][j] = dp[i-1][j-1]
            else:
                dp[i][j] = 1 + min(dp[i-1][j], dp[i][j-1], dp[i-1][j-1])
    return dp[m][n]

def string_similarity(s1, s2):
    """字符串相似度 (0~1)"""
    max_len = max(len(s1), len(s2))
    if max_len == 0:
        return 1.0
    return 1 - edit_distance(s1, s2) / max_len

# 测试实体对齐
entity_pairs = [
    ("华夏基金管理有限公司", "华夏基金"),
    ("华夏基金", "ChinaAMC"),
    ("华夏基金", "南方基金"),
]
for s1, s2 in entity_pairs:
    sim = string_similarity(s1, s2)
    print(" '{}' vs '{}' 相似度: {:.2f}".format(s1, s2, sim))


# ============================================================
# 八、LLM 增强知识工程
# ============================================================

print("\n" + "=" * 60)
print("八、LLM 增强知识工程")
print("=" * 60)

# --- 8.1 LLM 信息抽取 ---
print("\n--- 8.1 LLM 信息抽取 ---")

class LLMInfoExtractor:
    """利用 LLM 进行信息抽取（模拟）"""

    @staticmethod
    def build_ner_prompt(text, entity_types):
        """构建 NER Prompt"""
        prompt = """
请从以下文本中提取命名实体。

文本: {text}

需要提取的实体类型: {types}

输出格式 (JSON):
[
{{"text": "实体文本", "type": "实体类型", "start": 起始位置, "end": 结束位置}}
]

只输出JSON，不要其他内容。
""".format(text=text, types=", ".join(entity_types))
        return prompt

    @staticmethod
    def build_relation_prompt(text, entities):
        """构建关系抽取 Prompt"""
        prompt = """
请从以下文本中提取实体间的关系。

文本: {text}

已知实体: {entities}

关系类型: 投资, 任职, 管理, 位于, 收购, 合作

输出格式 (JSON):
[
{{"subject": "主语", "relation": "关系", "object": "宾语"}}
]

只输出JSON，不要其他内容。
""".format(
            text=text,
            entities=json.dumps([e["text"] for e in entities], ensure_ascii=False)
            )
        return prompt

    @staticmethod
    def build_triple_prompt(text):
        """构建知识三元组抽取 Prompt"""
        prompt = """
请从以下文本中提取知识三元组。

文本: {text}

要求:
1. 提取所有可识别的实体和关系
2. 每个三元组格式: (主语, 关系, 宾语)
3. 关系要简洁明确（如: 投资、位于、成立于、属于）

输出格式 (JSON):
[
{{"subject": "", "relation": "", "object": ""}}
]
""".format(text=text)
        return prompt

    @staticmethod
    def build_event_prompt(text):
        """构建事件抽取 Prompt"""
        prompt = """
请从以下文本中提取事件信息。

文本: {text}

需要提取的事件类型:
- 投资事件: 谁投资了什么，金额多少
- 人事变动: 谁被任命/免职什么职位
- 产品发布: 谁发布了什么产品
- 财务报告: 营收、利润等关键数据

输出格式 (JSON):
[
{{"event_type": "", "trigger": "", "arguments": {{}}}}
]
""".format(text=text)
        return prompt

llm_extractor = LLMInfoExtractor()

sample_text = "2024年3月，张三在中国银行购买了成长A基金，投资金额50万元。"
entity_types = ["PERSON", "ORG", "FUND", "DATE", "MONEY"]

print("NER Prompt:")
print(llm_extractor.build_ner_prompt(sample_text, entity_types)[:200] + "...")

print("\n关系抽取 Prompt:")
print(llm_extractor.build_relation_prompt(sample_text,
    [{"text": "张三"}, {"text": "中国银行"}, {"text": "成长A"}])[:200] + "...")

print("\n三元组抽取 Prompt:")
print(llm_extractor.build_triple_prompt(sample_text)[:200] + "...")

# --- 8.2 LLM 辅助知识图谱构建 ---
print("\n--- 8.2 LLM 辅助知识图谱构建 ---")

print("""
LLM 增强知识图谱构建流程:

┌──────────┐ ┌──────────┐ ┌──────────┐
│ 原始文档 │ -> │ LLM 抽取 │ -> │ 三元组 │
└──────────┘ └──────────┘ └──────────┘
│
┌──────────┐ ┌──────────┐ │
│ 知识图谱 │ <- │ 实体对齐 │ <-──────┘
└──────────┘ └──────────┘
│
↓
┌──────────┐
│ 质量校验 │ ← LLM 验证三元组合理性
└──────────┘

优势:
- Zero-shot/Few-shot 抽取，无需标注数据
- 可处理复杂语义（隐含关系、长距离依赖）
- 统一处理多种抽取任务（NER + RE + Event）

挑战:
- 幻觉问题: LLM 可能生成不存在的信息
- 一致性: 多次抽取结果可能不一致
- 成本: 大量文档处理成本高
- 精度: 不如专门训练的模型

最佳实践:
1. LLM 抽取 + 规则后处理
2. 多次抽取取交集（提升一致性）
3. 分层抽取: 先 NER → 再 RE → 再 Event
4. 小模型抽取 + LLM 校验
5. 人工审核关键三元组
""")

# --- 8.3 LLM 知识问答 ---
print("\n--- 8.3 LLM + 知识图谱问答 ---")

print("""
知识图谱问答 (KBQA) 流程:

用户问题: "华夏基金管理的基金有哪些?"
│
↓
┌──────────────┐
│ 意图理解 │ ← LLM: 理解用户查询意图
└──────┬───────┘
│
┌──────┴───────┐
│ 实体/关系识别 │ ← LLM: 提取查询实体和关系
└──────┬───────┘
│ "华夏基金" + "管理" + "基金"
┌──────┴───────┐
│ 图谱查询 │ ← Cypher/SPARQL 查询知识图谱
└──────┬───────┘
│ ["成长A", "价值B", ...]
┌──────┴───────┐
│ 答案生成 │ ← LLM: 将结果组织为自然语言
└──────────────┘

输出: "华夏基金目前管理的基金包括成长A、价值B等"
""")


# ============================================================
# 九、知识库质量评估
# ============================================================

print("\n" + "=" * 60)
print("九、知识库质量评估")
print("=" * 60)

# --- 9.1 质量维度 ---
print("\n--- 9.1 知识库质量维度 ---")

print("""
知识库质量评估维度:

┌──────────┬──────────────────────────────────────┐
│ 维度 │ 说明 │
├──────────┼──────────────────────────────────────┤
│ 完整性 │ 覆盖了所有应包含的实体和关系 │
│ 准确性 │ 实体类型、关系类型是否正确 │
│ 一致性 │ 同一实体在不同来源中是否统一 │
│ 时效性 │ 知识是否是最新的 │
│ 稠密度 │ 图谱的连通性、平均度数 │
│ 歧义性 │ 实体是否有歧义 │
└──────────┴──────────────────────────────────────┘
""")

# --- 9.2 质量度量指标 ---
print("\n--- 9.2 质量度量指标 ---")

class KnowledgeQualityMetrics:
    """知识库质量度量"""

    @staticmethod
    def completeness(kg, expected_entities, expected_relations):
        """完整性"""
        actual_names = set(e["name"] for e in kg.entities.values())
        actual_rels = set((r["predicate"]) for r in kg.relations)

        entity_recall = len(actual_names & expected_entities) / max(len(expected_entities), 1)
        relation_recall = len(actual_rels & expected_relations) / max(len(expected_relations), 1)

        return {
            "entity_recall": entity_recall,
            "relation_recall": relation_recall,
            "overall": (entity_recall + relation_recall) / 2
        }

    @staticmethod
    def precision(kg, correct_triples, total_triples):
        """精确率"""
        return correct_triples / total_triples if total_triples > 0 else 0

    @staticmethod
    def density(kg):
        """稠密度"""
        n = len(kg.entities)
        m = len(kg.relations)
        # 完全图边数: n * (n-1) / 2
        max_edges = n * (n - 1) / 2
        return m / max_edges if max_edges > 0 else 0

    @staticmethod
    def connectivity(kg):
        """连通性分析"""
        adj = GraphAlgorithms.build_adjacency_list(kg)
        communities = GraphAlgorithms.community_detection(adj)
        return {
            "total_entities": len(kg.entities),
            "num_components": len(communities),
            "largest_component": max(len(c) for c in communities) if communities else 0,
            "isolated_entities": sum(1 for c in communities if len(c) == 1)
        }

    @staticmethod
    def coverage(kg, source_documents):
        """覆盖率: 图谱中实体占文档中实体的比例"""
        return {
            "entities_in_kg": len(kg.entities),
            "total_in_docs": source_documents,
            "coverage": len(kg.entities) / source_documents if source_documents > 0 else 0
        }

# 评估我们的知识图谱
print("知识图谱质量评估:")
metrics = KnowledgeQualityMetrics()
print(" 稠密度: {:.4f}".format(metrics.density(kg)))
conn = metrics.connectivity(kg)
print(" 连通性: {}".format(conn))
cov = metrics.coverage(kg, 20)
print(" 覆盖率: {:.2f} ({}/{})".format(cov["coverage"], cov["entities_in_kg"], cov["total_in_docs"]))

# --- 9.3 一致性检查 ---
print("\n--- 9.3 一致性检查 ---")

class ConsistencyChecker:
    """知识一致性检查器"""

    @staticmethod
    def check_duplicate_entities(kg):
        """检查重复实体"""
        names = [e["name"] for e in kg.entities.values()]
        duplicates = [name for name, count in Counter(names).items() if count > 1]
        return duplicates

    @staticmethod
    def check_conflicting_relations(kg):
        """检查冲突关系"""
        conflicts = []
        # 同一实体对有多个不同的同一关系
        pair_relations = defaultdict(list)
        for r in kg.relations:
            pair_relations[(r["subject"], r["object"])].append(r["predicate"])

        for pair, preds in pair_relations.items():
            if len(set(preds)) > 1:
                s = kg.entities[pair[0]]["name"]
                o = kg.entities[pair[1]]["name"]
                conflicts.append({
                    "entities": (s, o),
                    "relations": preds
                })
        return conflicts

    @staticmethod
    def check_type_constraints(kg, ontology):
        """检查类型约束"""
        violations = []
        for r in kg.relations:
            s_type = kg.entities[r["subject"]]["type"]
            o_type = kg.entities[r["object"]]["type"]
            predicate = r["predicate"]

            if predicate in ontology.properties:
                expected_domain = ontology.properties[predicate]["domain"]
                expected_range = ontology.properties[predicate]["range"]

                if s_type != expected_domain and not ontology.is_subclass_of(s_type, expected_domain):
                    violations.append({
                        "type": "domain_violation",
                        "entity": kg.entities[r["subject"]]["name"],
                        "entity_type": s_type,
                        "expected": expected_domain,
                        "relation": predicate
                    })
        return violations

checker = ConsistencyChecker()
dup = checker.check_duplicate_entities(kg)
print("重复实体: {}".format(dup if dup else "无"))
conf = checker.check_conflicting_relations(kg)
print("冲突关系: {}".format(conf if conf else "无"))
viol = checker.check_type_constraints(kg, onto)
print("类型约束违反: {}".format(
    viol if viol else "无"))


# ============================================================
# 十、知识工程与 RAG 集成
# ============================================================

print("\n" + "=" * 60)
print("十、知识工程与 RAG 集成")
print("=" * 60)

print("""
知识增强 RAG (Knowledge-Enhanced RAG):

传统 RAG:
文档 → 分块 → Embedding → 向量检索 → LLM 生成
缺点: 只能检索文本片段，无法回答跨文档推理问题

知识增强 RAG:
文档 → 信息抽取 → 知识图谱
↓
用户提问 → 意图理解 → 双路检索:
├── 向量检索: 找相关文本片段
└── 图谱查询: 找关联实体和关系
↓
合并上下文 → LLM 生成答案（带引用）

GraphRAG (微软 2024):
1. 文档分块 → 实体/关系抽取 → 构建图
2. 图聚类 → 生成社区摘要
3. 查询时: 全局搜索社区摘要 + 局部搜索图节点
4. 整合答案

优势:
- 回答多跳推理问题（"张三投资的基金的管理人在哪个城市?"）
- 提供可溯源的知识路径
- 结构化查询，精确度更高
- 支持聚合统计（"有多少基金由华夏基金管理?"）
""")

# --- 10.1 混合检索 ---
print("\n--- 10.1 混合检索示例 ---")

class HybridRetriever:
    """混合检索: 向量检索 + 图谱检索"""

    def __init__(self, kg, documents=None):
        self.kg = kg
        self.documents = documents or []
        self.doc_index = {} # 简化的文档索引

    def add_document(self, doc_id, content, entities):
        """添加文档"""
        self.doc_index[doc_id] = {
            "content": content,
            "entities": entities
        }

    def retrieve(self, query, query_entities=None):
        """混合检索"""
        results = {"vector": [], "graph": []}

        # 向量检索（模拟: 关键词匹配）
        for doc_id, doc in self.doc_index.items():
            score = sum(1 for w in query.split() if w in doc["content"])
            if score > 0:
                results["vector"].append({
                    "doc_id": doc_id,
                    "score": score,
                    "content": doc["content"][:80] + "..."
                })

        # 图谱检索
        if query_entities:
            for entity_name in query_entities:
                relations = self.kg.query_by_entity(entity_name)
                if relations:
                    results["graph"].append({
                        "entity": entity_name,
                        "relations": [(s, p, o) for s, p, o in relations]
                    })

        return results

retriever = HybridRetriever(kg)
retriever.add_document("D001", "张三在2024年投资了成长A基金，金额50万元", ["张三", "成长A"])
retriever.add_document("D002", "华夏基金位于北京，管理多只基金产品", ["华夏基金", "北京"])
retriever.add_document("D003", "李四购买了价值B基金，由南方基金管理", ["李四", "价值B"])

query = "张三 投资"
result = retriever.retrieve(query, query_entities=["张三"])
print("查询: '{}'".format(query))
print("向量检索结果:")
for r in result["vector"]:
    print(" [{}] 得分: {} {}".format(r["doc_id"], r["score"], r["content"]))
print("图谱检索结果:")
for r in result["graph"]:
    print(" 实体: {}".format(r["entity"]))
    for s, p, o in r["relations"][:3]:
        print(" {} -[{}]-> {}".format(s, p, o))

# --- 10.2 知识溯源 ---
print("\n--- 10.2 知识溯源 ---")

class KnowledgeProvenance:
    """知识溯源管理"""

    def __init__(self):
        self.provenance = {} # triple_key -> provenance_info

    def add_provenance(self, subject, predicate, object, source, confidence=1.0):
        """添加溯源信息"""
        key = (subject, predicate, object)
        if key not in self.provenance:
            self.provenance[key] = []
            self.provenance[key].append({
                "source": source,
                "confidence": confidence,
                "method": "LLM" # LLM抽取 or 规则抽取 or 人工标注
            })

    def get_provenance(self, subject, predicate, object):
        """获取溯源信息"""
        key = (subject, predicate, object)
        return self.provenance.get(key, [])

    def get_high_confidence_triples(self, threshold=0.8):
        """获取高置信度三元组"""
        result = []
        for key, provs in self.provenance.items():
            avg_conf = sum(p["confidence"] for p in provs) / len(provs)
            if avg_conf >= threshold:
                result.append({
                    "triple": key,
                    "confidence": avg_conf,
                    "sources": [p["source"] for p in provs]
                })
        return result

prov = KnowledgeProvenance()
prov.add_provenance("张三", "投资", "成长A", "基金报告2024.pdf", 0.95)
prov.add_provenance("张三", "投资", "成长A", "交易记录.xlsx", 0.99)
prov.add_provenance("华夏基金", "位于", "北京", "公司官网", 1.0)
prov.add_provenance("李四", "投资", "价值B", "自动抽取(低质量)", 0.6)

print("高置信度三元组 (≥0.8):")
for t in prov.get_high_confidence_triples(0.8):
    print(" {} 得分: {:.2f} 来源: {}".format(
        t["triple"], t["confidence"], t["sources"]))


# ============================================================
# 十一、最佳实践总结
# ============================================================

print("\n" + "=" * 60)
print("十一、最佳实践总结")
print("=" * 60)

print("""
知识工程项目实践流程:
1. 需求分析: 确定知识范围和目标应用
2. 数据采集: 收集文档、数据库、API 等多源数据
3. 文档处理: 解析 → 清洗 → 分块 → 结构化
4. 信息抽取: NER → 关系抽取 → 事件抽取
5. 知识构建: 实体对齐 → 本体映射 → 图谱构建
6. 质量控制: 一致性检查 → 冲突消解 → 人工审核
7. 知识应用: 图谱查询 → 推理发现 → RAG 增强 → 问答
8. 持续更新: 增量抽取 → 版本管理 → 漂移检测

技术选型建议:
┌────────────┬───────────────────────────────┐
│ 环节 │ 推荐方案 │
├────────────┼───────────────────────────────┤
│ 文档解析 │ PyMuPDF + Unstructured │
│ OCR │ PaddleOCR (中文) │
│ 表格提取 │ camelot / pdfplumber │
│ NER │ spaCy / HanLP / LLM │
│ 关系抽取 │ LLM Few-shot + 规则后处理 │
│ 图数据库 │ Neo4j (小型) / NebulaGraph │
│ 本体语言 │ OWL / RDFS / 自定义 Schema │
│ 查询语言 │ Cypher (Neo4j) / SPARQL │
│ 知识表示 │ RDF 三元组 / 属性图 │
│ LLM 框架 │ LangChain + LlamaIndex │
│ RAG 增强 │ GraphRAG / 自研混合检索 │
└────────────┴───────────────────────────────┘

LLM 时代知识工程的变化:
传统: 规则 + 机器学习 → 大量标注 → 训练模型
现在: LLM Zero-shot → 少量示例 → 批量抽取 → 人工校验

传统: 人工构建本体 → 严格类型约束
现在: LLM 辅助本体设计 → 自动发现实体类型

传统: 查询语言 (Cypher/SPARQL) → 需要专业知识
现在: 自然语言查询 → LLM 转换为图查询

常见陷阱:
1. 过度依赖 LLM: 幻觉导致错误知识入库
2. 忽视质量控制: 垃圾进垃圾出
3. 本体设计过度: 简单问题复杂化
4. 图谱不更新: 知识时效性丧失
5. 实体歧义未处理: 同名不同义
6. 关系抽取太粗: 缺少关系类型细分

学习路线:
入门: 文档解析 → 信息抽取基础 → 知识图谱概念
进阶: NER/RE 模型 → Neo4j → 图算法
应用: LLM 抽取 → 知识增强 RAG → KBQA
工程: 质量控制 → 增量更新 → LLMOps

推荐资源:
知识图谱: 《知识图谱: 方法、实践与应用》
信息抽取: 《自然语言处理: 基于 NLP 的信息抽取》
图数据库: Neo4j 官方文档 + Cypher 教程
LLM 应用: LangChain + LlamaIndex 文档
GraphRAG: 微软 GraphRAG 论文与实现
""")

print("=" * 60)
print("知识工程完整学习指南 - 全部内容执行完毕！")
print("=" * 60)
