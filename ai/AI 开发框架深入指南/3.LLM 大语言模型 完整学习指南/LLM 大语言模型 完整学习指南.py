# -*- coding: utf-8 -*-
"""
LLM 大语言模型 完整学习指南
从基础概念到应用开发的系统性示例和详细说明

对应总纲(0.py) 十八~十九章: AI/机器学习方向 + AI应用层开发

目录:
  一、LLM 基础概念
  二、Token 与 Tokenizer
  三、Prompt Engineering（提示词工程）
  四、调用 LLM API
  五、Function Calling（函数调用）
  六、Embedding 与向量数据库
  七、RAG 检索增强生成
  八、流式响应（Streaming）
  九、LangChain 框架基础
  十、AI Agent 开发
  十一、模型微调概念
  十二、LLM 应用架构与实践

注意:
  - 兼容 Python 3.6.8（不使用 match-case, walrus operator 等高版本语法）
  - 涉及第三方库（openai, langchain, faiss 等）的代码以模拟/教学示例为主
  - 实际 API 调用使用 requests 库（项目已有依赖）
  - 安装依赖: pip install requests
"""

# ============================================================
# 一、LLM 基础概念
# ============================================================

# --- 1.1 什么是 LLM ---
"""
LLM (Large Language Model) 大语言模型

核心思想:
  - 基于海量文本数据训练的神经网络模型
  - 通过 "预测下一个词" 的方式学习语言规律
  - 规模越大（参数量、训练数据），涌现出的能力越强

关键指标:
  - 参数量 (Parameters): 模型的权重数量，如 7B = 70亿参数
  - 上下文窗口 (Context Window): 模型一次能处理的 Token 数量
  - 训练数据量: 预训练使用的文本总量

常见模型:
  - 闭源: GPT-4 (OpenAI), Claude (Anthropic), Gemini (Google)
  - 开源: LLaMA (Meta), Qwen (阿里), DeepSeek, Mistral

模型规模分类:
  - 小模型: 1B~7B 参数    -> 本地部署、轻量任务
  - 中模型: 7B~70B 参数   -> 企业应用、复杂任务
  - 大模型: 100B+ 参数    -> 顶级能力、云端API调用
"""

# --- 1.2 Transformer 架构 ---
"""
Transformer 是 LLM 的基础架构 (2017年 Google: "Attention is All You Need")

核心组件:
  1. Token Embedding:    将文本转为向量表示
  2. Positional Encoding: 为向量添加位置信息
  3. Multi-Head Attention: 多头注意力机制（核心）
  4. Feed-Forward Network: 前馈神经网络
  5. Layer Normalization:  层归一化
  6. Residual Connection:  残差连接

Self-Attention 自注意力机制:
  - 让每个词 "看到" 句子中所有其他词
  - 计算词与词之间的关联权重
  - 公式: Attention(Q, K, V) = softmax(QK^T / sqrt(d_k)) * V
    - Q (Query): 查询矩阵 - "我要找什么"
    - K (Key):   键矩阵   - "我有什么特征"
    - V (Value): 值矩阵   - "我的实际内容"
    - d_k: 键的维度，用于缩放防止梯度消失

架构类型:
  - Encoder-Only (BERT):  理解文本，适合分类、NER
  - Decoder-Only (GPT):   生成文本，适合对话、续写（当前主流）
  - Encoder-Decoder (T5): 翻译、摘要

Decoder-Only 生成过程（GPT 系列）:
  输入: "今天天气"
  Step 1: 预测下一个 Token -> "真"
  Step 2: 输入变为 "今天天气真" -> 预测 "好"
  Step 3: 输入变为 "今天天气真好" -> 预测 "。" 或 "<EOS>"
  循环直到遇到结束符或达到 max_tokens
"""

# --- 1.3 训练流程 ---
"""
LLM 训练的三个阶段:

1. 预训练 (Pre-training)
   - 目标: 预测下一个 Token（自回归）
   - 数据: 海量互联网文本（网页、书籍、代码）
   - 规模: 万亿级 Token
   - 结果: 获得语言理解能力，但不擅长对话
   - 类比: 读了大量书，但不擅长回答问题

2. 指令微调 (SFT - Supervised Fine-Tuning)
   - 目标: 学习遵循指令进行对话
   - 数据: 高质量问答对 (instruction-response pairs)
   - 规模: 数万~数十万条
   - 结果: 模型能按指令回答问题
   - 类比: 做了大量练习题，学会了答题格式

3. 人类反馈强化学习 (RLHF - Reinforcement Learning from Human Feedback)
   - 目标: 对齐人类偏好（有用、无害、诚实）
   - 方法:
     a. 训练奖励模型 - 学习人类对回答的偏好排序
     b. 用 PPO 算法优化 - 最大化奖励分数
   - 结果: 输出更符合人类期望
   - 类比: 老师反馈后调整答题风格

简化版训练流程示意:
  原始文本 -> [预训练] -> 基础模型 -> [SFT] -> 指令模型 -> [RLHF] -> 对齐模型

DPO (Direct Preference Optimization):
  - RLHF 的简化版本，无需训练奖励模型
  - 直接用偏好数据优化模型
  - 训练更简单、更稳定
  - 当前主流开源模型常用（如 LLaMA-3, Qwen-2）
"""

# --- 1.4 关键概念汇总 ---
"""
Token:          文本的最小单元，模型处理的基本单位
Embedding:      Token 的向量表示（高维空间中的点）
Context:        对话的上下文历史
Temperature:    控制输出随机性（0=确定，1=随机，>1=更随机）
Top-P:          核采样，限制候选词的累积概率（如 0.9 = 候选词累积概率达90%即停止）
Top-K:          限制候选词数量（如 40 = 只从概率最高的40个词中选）
Max Tokens:     限制生成的最大长度
Stop:           停止词，遇到则停止生成
System Prompt:  系统提示词，设定模型角色和行为约束
Few-shot:       在 Prompt 中给出几个示例引导模型
Context Window: 模型一次能处理的最大 Token 数
                - GPT-3.5: 4K/16K
                - GPT-4:  8K/32K/128K
                - Claude-3: 200K
                - 开源模型: 4K~32K (可通过 RoPE 扩展)
"""


# ============================================================
# 二、Token 与 Tokenizer
# ============================================================

# --- 2.1 Token 是什么 ---
"""
Token 是 LLM 处理文本的最小单元，不等于"词"或"字"

英文 Tokenization 示例:
  "Hello world"     -> ["Hello", " world"]           (2 tokens)
  "unbelievable"    -> ["un", "believ", "able"]      (3 tokens)
  "I love coding"   -> ["I", " love", " coding"]     (3 tokens)

中文 Tokenization 示例:
  "我喜欢编程"       -> ["我", "喜欢", "编程"]          (3 tokens)
  "大语言模型很强大"  -> ["大", "语言", "模型", "很", "强大"] (5 tokens)
  或者按字切分:       -> ["大","语","言","模","型","很","强","大"] (8 tokens)

Token 数量影响:
  - API 计费: 按 Token 数收费（输入+输出都计费）
  - 上下文窗口: 模型能处理的最大 Token 数
  - 速度: Token 越多，生成越慢
  - 不同模型的 Tokenizer 不同: 同样文本 Token 数不同

常见 Tokenizer:
  - BPE (Byte Pair Encoding):   GPT 系列使用
  - WordPiece:                  BERT 使用
  - SentencePiece:              LLaMA 使用
  - tiktoken:                   OpenAI 的快速分词库
"""

# --- 2.2 Token 计算示例 ---
# 简单模拟 Token 计数（实际使用 tiktoken 库: pip install tiktoken）

def estimate_tokens_simple(text):
    """粗略估算 Token 数量（近似值）"""
    # 英文: 约 1 token ~= 4 个字符
    # 中文: 约 1 个汉字 ~= 1~2 tokens
    # 空格和标点也算 token
    char_count = len(text)
    chinese_count = sum(1 for c in text if '\u4e00' <= c <= '\u9fff')
    english_chars = char_count - chinese_count

    # 粗略估算
    estimated_tokens = int(chinese_count * 2 + english_chars / 4)
    return max(estimated_tokens, 1)

text1 = "Hello world!"
text2 = "我喜欢学习大语言模型"
text3 = "The quick brown fox jumps over the lazy dog. 敏捷的棕色狐狸跳过了懒狗。"

print("--- Token 估算 ---")
print(f"'{text1}' -> 约 {estimate_tokens_simple(text1)} tokens")
print(f"'{text2}' -> 约 {estimate_tokens_simple(text2)} tokens")
print(f"'{text3}' -> 约 {estimate_tokens_simple(text3)} tokens")

# 实际使用 tiktoken 的方式（需要安装）:
# import tiktoken
# enc = tiktoken.encoding_for_model("gpt-3.5-turbo")
# tokens = enc.encode("Hello world")
# print(tokens)       # [15496, 995]
# print(len(tokens))  # 2
# decoded = enc.decode(tokens)
# print(decoded)      # "Hello world"

# --- 2.3 上下文窗口管理 ---
"""
上下文窗口 (Context Window) 是模型一次能处理的最大 Token 数

对话时的 Token 构成:
  System Prompt + 历史对话 + 当前问题 + 模型回答

Token 消耗计算:
  总 Tokens = 输入 Tokens (prompt) + 输出 Tokens (completion)
  费用 = 输入 Tokens * 输入单价 + 输出 Tokens * 输出单价

超出上下文窗口的处理策略:
  1. 截断: 丢弃最早的消息（最简单）
  2. 摘要: 用 LLM 总结旧对话，替换原始消息
  3. 检索: 将旧对话存入向量库，需要时检索
  4. 滑动窗口: 只保留最近 N 轮对话
"""

def truncate_messages(messages, max_tokens, reserved_for_reply=1000):
    """截断对话历史，确保不超过上下文窗口"""
    # 从后往前保留（保留最近的对话）
    result = []
    token_count = reserved_for_reply  # 预留给回复的空间

    for msg in reversed(messages):
        msg_tokens = estimate_tokens_simple(msg.get("content", ""))
        if token_count + msg_tokens > max_tokens:
            break
        result.insert(0, msg)
        token_count += msg_tokens

    return result

# 模拟对话历史
conversation = [
{"role": "system", "content": "你是一个有用的助手。"},
{"role": "user", "content": "你好，请介绍一下Python。"},
{"role": "assistant", "content": "Python是一种编程语言..."},
{"role": "user", "content": "Python有哪些优点？"},
{"role": "assistant", "content": "Python简单易学、生态丰富..."},
{"role": "user", "content": "推荐几个学习资源。"},
]

truncated = truncate_messages(conversation, max_tokens=4096)
print(f"\n--- 上下文截断 ---")
print(f"原始消息数: {len(conversation)}, 截断后: {len(truncated)}")


# ============================================================
# 三、Prompt Engineering（提示词工程）
# ============================================================

# --- 3.1 Prompt 基本结构 ---
"""
Prompt（提示词）是与 LLM 交互的输入文本

标准消息格式 (OpenAI / 通用格式):
  [
    {"role": "system",    "content": "系统提示，设定角色和行为"},
    {"role": "user",      "content": "用户消息"},
    {"role": "assistant", "content": "助手回复"},
    {"role": "user",      "content": "后续用户消息"},
  ]

角色说明:
  - system:    设定模型的角色、行为约束、输出格式
  - user:      用户的输入/问题
  - assistant: 模型之前的回复（多轮对话历史）
  - tool:      工具返回的结果（Function Calling 场景）

好的 Prompt 原则:
  1. 明确具体: 清楚描述任务和要求
  2. 提供上下文: 给出必要的背景信息
  3. 指定格式: 明确期望的输出格式
  4. 分步引导: 复杂任务拆解为步骤
  5. 给出示例: Few-shot 示例引导
"""

# --- 3.2 Zero-shot / Few-shot ---
"""
Zero-shot（零样本）: 不给示例，直接提问
  优点: 省 Token，简单直接
  缺点: 复杂任务效果不稳定

Few-shot（少样本）: 给出几个示例，让模型学习模式
  优点: 效果更稳定，输出格式更可控
  缺点: 消耗更多 Token

选择建议:
  - 简单任务(翻译、摘要): Zero-shot 足够
  - 格式化输出、分类任务: Few-shot 更好
  - 复杂推理: 结合 Chain-of-Thought
"""

# Zero-shot 示例
zero_shot_prompt = [
{"role": "user", "content": "请将以下英文翻译成中文: The future belongs to those who believe in the beauty of their dreams."}
]

# Few-shot 示例 - 情感分类
few_shot_prompt = [
{"role": "system", "content": "你是一个情感分析助手。请对用户输入的文本进行情感分类，只输出: 正面/负面/中性"},
{"role": "user", "content": "这个产品太好用了，强烈推荐！"},
{"role": "assistant", "content": "正面"},
{"role": "user", "content": "质量很差，用了一周就坏了。"},
{"role": "assistant", "content": "负面"},
{"role": "user", "content": "包裹今天已经送达，请查收。"},
{"role": "assistant", "content": "中性"},
{"role": "user", "content": "这部电影虽然节奏慢了点，但演员演技在线，值得一看。"}
# 模型会输出: "正面"（学习到了分类模式）
]

print("\n--- Few-shot 示例 ---")
print("Few-shot prompt 消息数:", len(few_shot_prompt))
print("示例数:", len([m for m in few_shot_prompt if m["role"] == "assistant"]))

# --- 3.3 Chain-of-Thought (CoT) ---
"""
Chain-of-Thought 思维链: 引导模型 "逐步思考"

原始提问:
  "小明有15个苹果，给了小红7个，又买了3个，现在有多少个？"
  -> 模型可能直接输出答案，容易出错

CoT 提问:
  "小明有15个苹果，给了小红7个，又买了3个，现在有多少个？
   请一步一步思考。"
  -> 模型会展示推理过程:
     "1. 小明原有15个苹果
      2. 给了小红7个: 15 - 7 = 8个
      3. 又买了3个: 8 + 3 = 11个
      4. 答案: 11个"

CoT 变体:
  - Zero-shot CoT: 在 Prompt 末尾加 "让我们一步一步思考"
  - Few-shot CoT: 给出带推理过程的示例
  - Self-Consistency: 多次生成取多数投票
  - Tree-of-Thoughts (ToT): 树状探索多条推理路径
"""

cot_prompt = [
{"role": "user", "content": (
"一个商店有3种商品: A(10元), B(25元), C(3元)。"
"顾客买了2个A、1个B、5个C，给了一张200元的钞票。"
"请一步一步思考，计算找零金额。"
)}
]

# 模拟 CoT 推理过程
def simulate_cot_reasoning():
    """模拟 Chain-of-Thought 推理过程"""
    prices = {"A": 10, "B": 25, "C": 3}
    quantities = {"A": 2, "B": 1, "C": 5}
    payment = 200

    steps = []
    total = 0
    for item, qty in quantities.items():
        cost = prices[item] * qty
        total += cost
        steps.append("  {} x {} = {}元".format(item, qty, cost))

    steps.append("  小计: {}元".format(total))
    change = payment - total
    steps.append("  找零: {} - {} = {}元".format(payment, total, change))

    return "\n".join(["推理过程:"] + steps + ["答案: 找零{}元".format(change)])

print("\n--- Chain-of-Thought 模拟 ---")
print(simulate_cot_reasoning())

# --- 3.4 角色扮演 ---
"""
通过 System Prompt 设定模型角色，影响输出风格和专业性

常用角色设定:
  - 专业顾问: 律师、医生、财务顾问
  - 老师:    耐心解释，由浅入深
  - 翻译官:  专业翻译，保持原文风格
  - 代码助手: 专注技术，给出可运行代码
  - 创意写手: 发挥想象力，文风灵活
"""

role_prompts = {
"teacher": "你是一位经验丰富的Python老师。请用通俗易懂的方式解释概念，"
"给出代码示例，并在关键处添加注释。适合初学者理解。",
"code_reviewer": "你是一位严格的代码审查员。请检查代码的质量、安全性、"
"性能问题，并给出具体的改进建议。",
"translator": "你是一位专业翻译。请将输入文本翻译为目标语言，"
"保持原文的语气和风格，专业术语使用标准译法。",
}

print("\n--- 角色设定示例 ---")
for role, prompt in role_prompts.items():
    print("角色: {} -> {}".format(role, prompt[:30] + "..."))

# --- 3.5 结构化输出 ---
"""
让 LLM 输出结构化数据（JSON、表格等）

技巧:
  1. 明确指定输出格式: "请以JSON格式输出"
  2. 给出 JSON Schema 或示例
  3. 使用 "只输出JSON，不要其他内容" 约束
  4. Function Calling 天然支持结构化输出
"""

structured_prompt = [
{"role": "system", "content": (
"你是一个信息提取助手。请从用户输入中提取关键信息，"
"严格按照以下JSON格式输出，不要输出其他内容:\n"
'{\n'
'  "name": "姓名",\n'
'  "age": 年龄整数,\n'
'  "skills": ["技能1", "技能2"],\n'
'  "experience_years": 工作年限整数\n'
'}'
)},
{"role": "user", "content": "我叫张三，今年28岁，会Python、Java和SQL，工作了5年。"}
]

# 模拟模型输出的 JSON
import json

mock_response = '{"name": "张三", "age": 28, "skills": ["Python", "Java", "SQL"], "experience_years": 5}'
parsed = json.loads(mock_response)
print("\n--- 结构化输出 ---")
print("原始回复:", mock_response)
print("解析后:", parsed)
print("姓名:", parsed["name"], "技能:", parsed["skills"])

# --- 3.6 Prompt 模板设计 ---
"""
Prompt 模板: 可复用的 Prompt 结构，通过变量注入动态内容

设计原则:
  1. 分离静态指令和动态内容
  2. 使用明确的占位符标记
  3. 支持多语言/多场景切换
  4. 版本管理便于迭代
"""

class PromptTemplate(object):
    """Prompt 模板类"""

    def __init__(self, template, input_variables):
        self.template = template
        self.input_variables = input_variables

    def format(self, **kwargs):
        """填充模板变量"""
        result = self.template
        for var in self.input_variables:
            if var in kwargs:
                result = result.replace("{" + var + "}", str(kwargs[var]))
        return result

    def to_messages(self, **kwargs):
        """格式化为消息列表"""
        content = self.format(**kwargs)
        return [{"role": "user", "content": content}]

# 示例: 代码解释模板
code_explainer_template = PromptTemplate(
template=(
"请解释以下{language}代码的功能和逻辑:\n\n"
"```{language}\n{code}\n```\n\n"
"请按以下结构回答:\n"
"1. 功能概述\n"
"2. 逐行解释\n"
"3. 可能的改进建议"
),
input_variables=["language", "code"]
)

sample_code = "def fibonacci(n):\n    if n <= 1:\n        return n\n    return fibonacci(n-1) + fibonacci(n-2)"
formatted = code_explainer_template.format(language="Python", code=sample_code)
print("\n--- Prompt 模板 ---")
print(formatted)

# 示例: 文档摘要模板
summary_template = PromptTemplate(
template=(
"请将以下文档总结为不超过{max_words}字的摘要。\n"
"重点突出: {focus_points}\n\n"
"文档内容:\n{document}\n\n"
"摘要:"
),
input_variables=["max_words", "focus_points", "document"]
)

print("\n--- 摘要模板 ---")
print(summary_template.format(
max_words="200",
focus_points="核心技术、应用场景、局限性",
document="（文档内容省略）"
)[:80] + "...")


# ============================================================
# 四、调用 LLM API
# ============================================================

# --- 4.1 OpenAI API 调用 ---
"""
调用 LLM API 的标准方式: HTTP POST 请求

OpenAI API 端点:
  - Chat Completions: https://api.openai.com/v1/chat/completions
  - Completions (旧): https://api.openai.com/v1/completions
  - Embeddings:       https://api.openai.com/v1/embeddings

请求格式 (Chat Completions):
  POST /v1/chat/completions
  Headers:
    Authorization: Bearer sk-xxxx
    Content-Type: application/json
  Body:
  {
    "model": "gpt-3.5-turbo",
    "messages": [
      {"role": "system", "content": "..."},
      {"role": "user", "content": "..."}
    ],
    "temperature": 0.7,
    "max_tokens": 1000
  }

兼容 API:
  - Azure OpenAI
  - 通义千问 (Qwen)
  - 智谱 GLM
  - DeepSeek
  - 本地部署: vLLM, Ollama, LM Studio
  大部分都兼容 OpenAI API 格式，只需改 base_url 和 api_key
"""

import requests

# --- 4.2 LLM API 客户端封装 ---
class LLMClient(object):
    """LLM API 客户端封装（兼容 OpenAI API 格式）"""

    def __init__(self, base_url, api_key, default_model="gpt-3.5-turbo"):
        """
        初始化客户端

        Args:
            base_url: API 基础地址
            api_key:  API 密钥
            default_model: 默认模型名
        """
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.default_model = default_model
        self.session = requests.Session()
        self.session.headers.update({
        "Authorization": "Bearer {}".format(api_key),
        "Content-Type": "application/json"
        })

    def chat(self, messages, model=None, temperature=0.7, max_tokens=1000,
    top_p=1.0, stop=None):
        """
        发送对话请求

        Args:
            messages:     消息列表 [{"role": "...", "content": "..."}]
            model:        模型名（默认使用 self.default_model）
            temperature:  随机性 0~2
            max_tokens:   最大生成长度
            top_p:        核采样
            stop:         停止词列表

        Returns:
            模型回复文本
        """
        url = "{}/v1/chat/completions".format(self.base_url)
        payload = {
        "model": model or self.default_model,
        "messages": messages,
        "temperature": temperature,
        "max_tokens": max_tokens,
        "top_p": top_p
        }
        if stop:
            payload["stop"] = stop

        try:
            response = self.session.post(url, json=payload, timeout=60)
            response.raise_for_status()
            data = response.json()
            return data["choices"][0]["message"]["content"]
        except requests.exceptions.Timeout:
            print("[ERROR] API 请求超时")
            return None
        except requests.exceptions.ConnectionError:
            print("[ERROR] 无法连接到 API 服务器")
            return None
        except requests.exceptions.HTTPError as e:
            print("[ERROR] HTTP 错误: {}".format(e))
            return None
        except (KeyError, ValueError) as e:
            print("[ERROR] 解析响应失败: {}".format(e))
            return None

    def chat_with_usage(self, messages, **kwargs):
        """发送请求并返回内容和 Token 使用量"""
        url = "{}/v1/chat/completions".format(self.base_url)
        payload = {
        "model": kwargs.get("model", self.default_model),
        "messages": messages,
        "temperature": kwargs.get("temperature", 0.7),
        "max_tokens": kwargs.get("max_tokens", 1000)
        }

        response = self.session.post(url, json=payload, timeout=60)
        response.raise_for_status()
        data = response.json()

        return {
        "content": data["choices"][0]["message"]["content"],
        "prompt_tokens": data["usage"]["prompt_tokens"],
        "completion_tokens": data["usage"]["completion_tokens"],
        "total_tokens": data["usage"]["total_tokens"]
        }

# 使用示例（需要真实 API Key）:
# client = LLMClient(
#     base_url="https://api.openai.com",
#     api_key="sk-your-api-key",
#     default_model="gpt-3.5-turbo"
# )
# response = client.chat([
#     {"role": "system", "content": "你是一个Python老师"},
#     {"role": "user", "content": "什么是装饰器？"}
# ])
# print(response)

# 本地模型调用示例 (Ollama):
# client = LLMClient(
#     base_url="http://localhost:11434",  # Ollama 默认端口
#     api_key="ollama",                   # Ollama 不需要真实 key
#     default_model="llama3"
# )

print("\n--- LLM 客户端 ---")
print("LLMClient 类已定义，包含 chat() 和 chat_with_usage() 方法")
print("实际使用时需要提供真实的 base_url 和 api_key")

# --- 4.3 对话管理 ---
"""
多轮对话需要维护消息历史

对话管理器职责:
  1. 存储对话历史
  2. 控制上下文长度（截断/摘要）
  3. 管理会话 ID
  4. 持久化存储（数据库/文件）
"""

class ConversationManager(object):
    """多轮对话管理器"""

    def __init__(self, system_prompt=None, max_history=20):
        """
        Args:
            system_prompt: 系统提示词
            max_history:   保留的最大历史消息数
        """
        self.system_prompt = system_prompt or "你是一个有用的助手。"
        self.max_history = max_history
        self.messages = [{"role": "system", "content": self.system_prompt}]

    def add_user_message(self, content):
        """添加用户消息"""
        self.messages.append({"role": "user", "content": content})
        self._truncate()

    def add_assistant_message(self, content):
        """添加助手回复"""
        self.messages.append({"role": "assistant", "content": content})
        self._truncate()

    def get_messages(self):
        """获取当前消息列表（用于 API 调用）"""
        return list(self.messages)

    def _truncate(self):
        """截断历史消息（保留 system prompt + 最近 N 条）"""
        system = self.messages[0] if self.messages[0]["role"] == "system" else None
        rest = [m for m in self.messages if m["role"] != "system"]

        if len(rest) > self.max_history:
            rest = rest[-self.max_history:]

        if system:
            self.messages = [system] + rest
        else:
            self.messages = rest

    def clear(self):
        """清空对话历史（保留 system prompt）"""
        self.messages = [{"role": "system", "content": self.system_prompt}]

# 模拟多轮对话
print("\n--- 对话管理器 ---")
conv = ConversationManager(
system_prompt="你是一个Python编程助手，请用中文回答。",
max_history=10
)
conv.add_user_message("Python中的列表和元组有什么区别？")
conv.add_assistant_message("列表是可变的，元组是不可变的。列表用[]，元组用()。")
conv.add_user_message("什么时候应该用元组？")

msgs = conv.get_messages()
print("当前消息数:", len(msgs))
for m in msgs:
    print("  [{}] {}".format(m["role"], m["content"][:30]))

# --- 4.4 参数调优 ---
"""
LLM API 关键参数及调优建议:

temperature (0~2):
  - 0:   完全确定性，适合代码生成、数据提取、分类
  - 0.3: 低随机性，适合翻译、摘要
  - 0.7: 平衡（默认），适合通用对话
  - 1.0: 较高随机性，适合创意写作
  - >1:  不推荐，输出可能不连贯

top_p (0~1):
  - 核采样: 只从累积概率达 top_p 的候选词中选
  - 0.1:   非常保守
  - 0.9:   常用值
  - 1.0:   不限制（默认）
  - 注意: 通常只调 temperature 或 top_p 之一，不同时调

max_tokens:
  - 控制回复最大长度
  - 太短: 回复被截断
  - 太长: 浪费 Token，可能超出上下文窗口
  - 建议: 根据任务设置合理值

presence_penalty (-2~2):
  - 正值鼓励引入新话题
  - 适合需要多样性的场景

frequency_penalty (-2~2):
  - 正值减少重复
  - 适合减少"车轱辘话"

参数选择速查表:
  任务类型          temperature  max_tokens
  分类/提取         0            根据输出定
  翻译              0.3          2000
  代码生成          0            4000
  对话              0.7          1000
  创意写作          0.9          2000
  问答系统          0            500
  摘要              0.3          500
"""

# --- 4.5 错误处理与重试 ---
"""
常见 API 错误及处理:
  - 401 Unauthorized:     API Key 无效
  - 429 Rate Limit:       请求频率超限 -> 指数退避重试
  - 500 Server Error:     服务端错误 -> 重试
  - 503 Service Unavailable: 模型过载 -> 稍后重试
  - Timeout:               超时 -> 重试或降级
"""

import time
import random

def call_with_retry(client, messages, max_retries=3, **kwargs):
    """带指数退避重试的 API 调用"""
    for attempt in range(max_retries):
        try:
            result = client.chat(messages, **kwargs)
            if result is not None:
                return result
        except Exception as e:
            print("[RETRY] 第{}次尝试失败: {}".format(attempt + 1, e))

        if attempt < max_retries - 1:
            # 指数退避 + 随机抖动
            wait = (2 ** attempt) + random.uniform(0, 1)
            print("[RETRY] 等待{:.1f}秒后重试...".format(wait))
            time.sleep(min(wait, 10))  # 最多等10秒

    print("[ERROR] 重试{}次后仍失败".format(max_retries))
    return None

print("\n--- 重试机制 ---")
print("call_with_retry() 函数已定义，支持指数退避重试")


# ============================================================
# 五、Function Calling（函数调用）
# ============================================================

# --- 5.1 Function Calling 概念 ---
"""
Function Calling 让 LLM 能调用外部工具/函数

工作流程:
  1. 开发者定义可用函数（名称、描述、参数 schema）
  2. 用户提问 -> LLM 判断是否需要调用函数
  3. LLM 返回函数名和参数（结构化 JSON）
  4. 开发者执行函数，将结果返回给 LLM
  5. LLM 基于函数结果生成最终回答

应用场景:
  - 查询数据库: "查一下北京明天的天气"
  - 调用 API: "帮我搜索Python教程"
  - 执行代码: "计算 123 * 456"
  - 操作系统: "创建一个名为test的文件夹"
  - 知识检索: "RAG 中的检索步骤"

优势:
  - 获取实时信息（超出训练数据截止时间）
  - 执行精确计算（LLM 算术能力有限）
  - 与外部系统集成
  - 结构化输出（天然返回 JSON）
"""

# --- 5.2 工具定义 ---
"""
工具定义格式 (OpenAI Function Calling):
{
  "type": "function",
  "function": {
    "name": "get_weather",
    "description": "获取指定城市的天气信息",
    "parameters": {
      "type": "object",
      "properties": {
        "city": {
          "type": "string",
          "description": "城市名，如'北京'"
        },
        "unit": {
          "type": "string",
          "enum": ["celsius", "fahrenheit"],
          "description": "温度单位"
        }
      },
      "required": ["city"]
    }
  }
}
"""

# 工具函数定义
def get_weather(city, unit="celsius"):
    """模拟天气查询函数"""
    # 实际场景中这里会调用天气 API
    mock_weather = {
    "北京": {"temp": 25, "condition": "晴", "humidity": 40},
    "上海": {"temp": 28, "condition": "多云", "humidity": 65},
    "广州": {"temp": 32, "condition": "雷阵雨", "humidity": 80},
    }
    weather = mock_weather.get(city, {"temp": 20, "condition": "未知", "humidity": 50})

    if unit == "fahrenheit":
        weather["temp"] = weather["temp"] * 9 / 5 + 32

    return {
    "city": city,
    "temperature": weather["temp"],
    "unit": unit,
    "condition": weather["condition"],
    "humidity": weather["humidity"]
    }

def calculate(expression):
    """安全计算数学表达式"""
    # 实际场景中需要做安全校验
    allowed_chars = "0123456789+-*/()., "
    if not all(c in allowed_chars for c in expression):
        return {"error": "表达式包含非法字符"}
    try:
        result = eval(expression)  # 教学示例，生产环境不推荐用 eval
        return {"expression": expression, "result": result}
    except Exception as e:
        return {"error": str(e)}

def search_database(query, limit=5):
    """模拟数据库搜索"""
    mock_data = [
    {"id": 1, "title": "Python基础教程", "author": "张三"},
    {"id": 2, "title": "LLM应用开发", "author": "李四"},
    {"id": 3, "title": "RAG系统构建", "author": "王五"},
    {"id": 4, "title": "Agent开发指南", "author": "赵六"},
    {"id": 5, "title": "向量数据库实战", "author": "钱七"},
    ]
    results = [item for item in mock_data if query.lower() in item["title"].lower()]
    return {"query": query, "results": results[:limit], "count": len(results[:limit])}

# 工具注册表
TOOL_REGISTRY = {
"get_weather": {
"function": get_weather,
"description": "获取指定城市的天气信息",
"parameters": {
"type": "object",
"properties": {
"city": {"type": "string", "description": "城市名"},
"unit": {"type": "string", "enum": ["celsius", "fahrenheit"], "description": "温度单位"}
},
"required": ["city"]
}
},
"calculate": {
"function": calculate,
"description": "计算数学表达式的值",
"parameters": {
"type": "object",
"properties": {
"expression": {"type": "string", "description": "数学表达式，如 2+3*4"}
},
"required": ["expression"]
}
},
"search_database": {
"function": search_database,
"description": "搜索知识库中的文档",
"parameters": {
"type": "object",
"properties": {
"query": {"type": "string", "description": "搜索关键词"},
"limit": {"type": "integer", "description": "返回结果数量上限"}
},
"required": ["query"]
}
}
}

def get_tool_definitions():
    """获取工具定义列表（用于 API 调用）"""
    tools = []
    for name, tool in TOOL_REGISTRY.items():
        tools.append({
        "type": "function",
        "function": {
        "name": name,
        "description": tool["description"],
        "parameters": tool["parameters"]
        }
        })
    return tools

# --- 5.3 完整 Function Calling 流程 ---
def execute_tool_call(tool_call):
    """执行工具调用"""
    func_name = tool_call["name"]
    arguments = tool_call["arguments"]

    if func_name not in TOOL_REGISTRY:
        return {"error": "未知的工具: {}".format(func_name)}

    func = TOOL_REGISTRY[func_name]["function"]
    try:
        result = func(**arguments)
        return result
    except TypeError as e:
        return {"error": "参数错误: {}".format(e)}
    except Exception as e:
        return {"error": "执行错误: {}".format(e)}

# 模拟 Function Calling 完整流程
print("\n--- Function Calling 完整流程 ---")

# Step 1: 用户提问
user_question = "北京今天的天气怎么样？顺便算一下 15 * 23 等于多少"

# Step 2: 模拟 LLM 返回的工具调用
# (实际由 LLM API 返回，这里模拟)
mock_tool_calls = [
{"id": "call_1", "name": "get_weather", "arguments": {"city": "北京", "unit": "celsius"}},
{"id": "call_2", "name": "calculate", "arguments": {"expression": "15 * 23"}},
]

print("用户: {}".format(user_question))
print("\nLLM 决定调用以下工具:")

# Step 3: 执行工具调用
for call in mock_tool_calls:
    print("  -> {}({})".format(call["name"], call["arguments"]))
    result = execute_tool_call(call)
    print("     结果: {}".format(result))

# Step 4: LLM 基于工具结果生成最终回答
# (实际会将工具结果发回 LLM，这里模拟)
print("\nLLM 最终回答:")
print("  北京当前天气: 晴，气温25°C，湿度40%。")
print("  15 * 23 = 345。")

# --- 5.4 工具定义输出 ---
print("\n--- 工具定义 ---")
import json
tools = get_tool_definitions()
print("已注册工具数:", len(tools))
for t in tools:
    print("  - {}: {}".format(t["function"]["name"], t["function"]["description"]))

# ============================================================
# 六、Embedding 与向量数据库
# ============================================================

# --- 6.1 Embedding 概念 ---
"""
Embedding（嵌入）: 将文本转换为高维向量，使语义相近的文本在向量空间中距离相近

文本 -> [Embedding 模型] -> 向量 (如 1536维浮点数)

关键特性:
  - 语义相似性: 意思相近的文本，向量距离小
  - 向量运算:  支持 cos 相似度、欧氏距离等计算
  - 固定维度:  同一模型输出的向量维度固定

常见 Embedding 模型:
  - OpenAI: text-embedding-3-small (1536维), text-embedding-3-large (3072维)
  - 开源: BGE (中文优秀), m3e-base, sentence-transformers/all-MiniLM-L6-v2
  - 多语言: multilingual-e5-large

API 调用方式:
  POST /v1/embeddings
  Body: {"model": "text-embedding-3-small", "input": ["你好", "世界"]}
  Response: {"data": [{"embedding": [0.1, 0.2, ...]}]}
"""

# --- 6.2 余弦相似度 ---
import math

def cosine_similarity(vec1, vec2):
    """计算两个向量的余弦相似度

    返回值: -1~1
      1  = 完全相同方向
      0  = 正交（不相关）
     -1  = 完全相反方向
    """
    if len(vec1) != len(vec2):
        raise ValueError("向量维度不匹配: {} vs {}".format(len(vec1), len(vec2)))

    dot_product = sum(a * b for a, b in zip(vec1, vec2))
    norm1 = math.sqrt(sum(a * a for a in vec1))
    norm2 = math.sqrt(sum(b * b for b in vec2))

    if norm1 == 0 or norm2 == 0:
        return 0.0

    return dot_product / (norm1 * norm2)

def euclidean_distance(vec1, vec2):
    """计算欧氏距离（距离越小越相似）"""
    return math.sqrt(sum((a - b) ** 2 for a, b in zip(vec1, vec2)))

# 模拟 Embedding 向量（实际为上千维，这里用低维演示）
print("\n--- 余弦相似度 ---")
vec_hello = [0.8, 0.2, 0.1, 0.0, 0.0]
vec_hi    = [0.7, 0.3, 0.1, 0.0, 0.0]     # 和 hello 语义相近
vec_dog   = [0.0, 0.0, 0.9, 0.1, 0.0]     # 和 hello 语义不同

sim_hello_hi  = cosine_similarity(vec_hello, vec_hi)
sim_hello_dog = cosine_similarity(vec_hello, vec_dog)

print("similarity(hello, hi)  = {:.4f}".format(sim_hello_hi))    # 高
print("similarity(hello, dog) = {:.4f}".format(sim_hello_dog))   # 低

# --- 6.3 向量数据库 ---
"""
向量数据库: 专门存储和检索向量的数据库

核心功能:
  1. 向量存储: 将文本+向量一起存储
  2. 相似度检索: 给定查询向量，返回最相似的 Top-K 结果
  3. 元数据过滤: 按标签/属性过滤后再检索
  4. 增删改查: 向量的 CRUD 操作

常见向量数据库:
  - Chroma:    轻量级，本地开发首选，pip install chromadb
  - FAISS:     Facebook 开源，高性能，纯内存
  - Milvus:    企业级，分布式，支持大规模
  - pgvector:  PostgreSQL 扩展，SQL 生态
  - Qdrant:    Rust 编写，高性能
  - Weaviate:  内置多模态

检索类型:
  - 纯向量检索:    只用相似度
  - 混合检索:      向量 + 关键词(BM25)
  - 过滤检索:      metadata 过滤 + 向量检索
  - 重排序(Rerank): 初筛后用 cross-encoder 精排
"""

# --- 6.4 简单向量库实现 ---
class SimpleVectorStore(object):
    """简易内存向量库（教学示例）

    实际项目使用 Chroma / FAISS / Milvus
    """

    def __init__(self):
        self.documents = []    # 存储文档文本
        self.vectors = []      # 存储向量
        self.metadata = []     # 存储元数据

    def add(self, text, vector, meta=None):
        """添加文档"""
        idx = len(self.documents)
        self.documents.append(text)
        self.vectors.append(vector)
        self.metadata.append(meta or {})
        return idx

    def search(self, query_vector, top_k=3):
        """检索最相似的文档

        Args:
            query_vector: 查询向量
            top_k:        返回结果数量

        Returns:
            [{"text": ..., "score": ..., "metadata": ...}, ...]
        """
        if not self.vectors:
            return []

        # 计算相似度
        scores = []
        for i, vec in enumerate(self.vectors):
            score = cosine_similarity(query_vector, vec)
            scores.append((i, score))

        # 按相似度降序排序
        scores.sort(key=lambda x: x[1], reverse=True)

        # 返回 Top-K
        results = []
        for idx, score in scores[:top_k]:
            results.append({
            "text": self.documents[idx],
            "score": round(score, 4),
            "metadata": self.metadata[idx]
            })
        return results

    def search_with_filter(self, query_vector, filter_dict, top_k=3):
        """带元数据过滤的检索"""
        if not self.vectors:
            return []

        scores = []
        for i, vec in enumerate(self.vectors):
            # 先检查元数据过滤条件
            meta = self.metadata[i]
            if not all(meta.get(k) == v for k, v in filter_dict.items()):
                continue
            score = cosine_similarity(query_vector, vec)
            scores.append((i, score))

        scores.sort(key=lambda x: x[1], reverse=True)

        results = []
        for idx, score in scores[:top_k]:
            results.append({
            "text": self.documents[idx],
            "score": round(score, 4),
            "metadata": self.metadata[idx]
            })
        return results

# 模拟使用
print("\n--- 向量库 ---")
store = SimpleVectorStore()

# 添加文档（模拟 embedding）
store.add("Python是一种高级编程语言", [0.9, 0.1, 0.0, 0.0], {"category": "language"})
store.add("Java也是一种高级编程语言", [0.8, 0.2, 0.0, 0.0], {"category": "language"})
store.add("数据库用于存储和管理数据", [0.0, 0.0, 0.9, 0.1], {"category": "database"})
store.add("SQL是数据库查询语言",     [0.1, 0.1, 0.8, 0.0], {"category": "database"})

# 查询: 编程语言
query_vec = [0.85, 0.15, 0.0, 0.0]
results = store.search(query_vec, top_k=2)
print("查询: 编程语言相关")
for r in results:
    print("  score={} text={}".format(r["score"], r["text"]))

# 带过滤的查询
filtered = store.search_with_filter(query_vec, {"category": "database"}, top_k=2)
print("\n过滤查询: category=database")
for r in filtered:
    print("  score={} text={}".format(r["score"], r["text"]))


# ============================================================
# 七、RAG 检索增强生成
# ============================================================

# --- 7.1 RAG 架构 ---
"""
RAG (Retrieval-Augmented Generation) 检索增强生成

核心思想: 先检索相关知识，再让 LLM 基于检索结果生成回答

RAG vs 微调:
  RAG:
    + 知识可实时更新（改向量库即可）
    + 可溯源（引用来源文档）
    + 无需训练模型
    - 受上下文窗口限制
    - 检索质量影响最终效果

  微调:
    + 知识内化到模型权重
    + 推理时无需检索
    - 知识更新需要重新训练
    - 训练成本高

完整 RAG 流程:
  1. 文档加载 (Document Loading)
     PDF/Word/HTML/Markdown -> 纯文本

  2. 文档分块 (Chunking)
     按字数/段落/语义切分为小段

  3. 向量化 (Embedding)
     每个文本块 -> 向量

  4. 存入向量库
     文本 + 向量 + 元数据

  5. 检索 (Retrieval)
     用户问题 -> 向量 -> 相似度检索 -> Top-K

  6. [可选] 重排序 (Rerank)
     用 cross-encoder 精排，提升相关性

  7. 生成 (Generation)
     检索结果 + 用户问题 -> LLM -> 回答
"""

# --- 7.2 文档分块 ---
class TextChunker(object):
    """文本分块器"""

    @staticmethod
    def split_by_length(text, chunk_size=500, overlap=50):
        """按固定长度分块（带重叠）

        Args:
            text:       原始文本
            chunk_size: 每块最大字符数
            overlap:    相邻块的重叠字符数（保持上下文连续性）
        """
        chunks = []
        start = 0
        while start < len(text):
            end = start + chunk_size
            chunk = text[start:end]
            chunks.append(chunk)
            start = end - overlap
        return chunks

    @staticmethod
    def split_by_paragraph(text, min_chunk_size=100):
        """按段落分块"""
        paragraphs = text.split("\n\n")
        chunks = []
        current = ""

        for para in paragraphs:
            para = para.strip()
            if not para:
                continue
            if len(current) + len(para) > 500 and current:
                chunks.append(current.strip())
                current = para
            else:
                current = current + "\n\n" + para if current else para

        if current:
            chunks.append(current.strip())
        return chunks

    @staticmethod
    def split_by_sentence(text, max_length=300):
        """按句子分块"""
        # 简单的中文+英文句子分割
        import re
        sentences = re.split(r'[。！？.!?]+\s*', text)
        sentences = [s.strip() for s in sentences if s.strip()]

        chunks = []
        current = ""
        for sent in sentences:
            if len(current) + len(sent) > max_length and current:
                chunks.append(current.strip())
                current = sent
            else:
                current = current + sent if current else sent

        if current:
            chunks.append(current.strip())
        return chunks

# 分块示例
print("\n--- 文档分块 ---")
sample_doc = (
"Python是一种高级编程语言。它由Guido van Rossum于1989年创建。\n\n"
"Python强调代码可读性和简洁性。它使用缩进而非大括号来定义代码块。\n\n"
"Python拥有丰富的标准库和第三方包。它被广泛用于Web开发、数据科学、人工智能等领域。"
)

chunks_length = TextChunker.split_by_length(sample_doc, chunk_size=80, overlap=20)
chunks_para = TextChunker.split_by_paragraph(sample_doc)
chunks_sent = TextChunker.split_by_sentence(sample_doc)

print("按长度分块: {} 块".format(len(chunks_length)))
for i, c in enumerate(chunks_length):
    print("  chunk[{}]: {}...".format(i, c[:30]))

print("按段落分块: {} 块".format(len(chunks_para)))
for i, c in enumerate(chunks_para):
    print("  chunk[{}]: {}...".format(i, c[:30]))

print("按句子分块: {} 块".format(len(chunks_sent)))
for i, c in enumerate(chunks_sent):
    print("  chunk[{}]: {}...".format(i, c[:30]))

# --- 7.3 完整 RAG 流程 ---
class SimpleRAG(object):
    """简易 RAG 系统（教学示例）

    实际项目使用 LangChain / LlamaIndex 框架
    """

    def __init__(self, chunk_size=300, overlap=50, top_k=3):
        self.chunk_size = chunk_size
        self.overlap = overlap
        self.top_k = top_k
        self.vector_store = SimpleVectorStore()
        self.chunker = TextChunker()

    def add_document(self, text, source="unknown"):
        """添加文档到知识库"""
        # Step 1: 分块
        chunks = self.chunker.split_by_length(
        text, self.chunk_size, self.overlap
        )

        # Step 2: 模拟 Embedding + 存储
        for i, chunk in enumerate(chunks):
            # 实际使用 Embedding API: embedding = client.embed(chunk)
            mock_vec = self._mock_embed(chunk)
            self.vector_store.add(
            text=chunk,
            vector=mock_vec,
            meta={"source": source, "chunk_index": i}
            )

        return len(chunks)

    def retrieve(self, query):
        """检索相关文档块"""
        query_vec = self._mock_embed(query)
        results = self.vector_store.search(query_vec, top_k=self.top_k)
        return results

    def generate_prompt(self, query, retrieved_docs):
        """构建 RAG Prompt"""
        context_parts = []
        for i, doc in enumerate(retrieved_docs):
            context_parts.append(
            "[文档{}] (来源: {}, 相似度: {}):\n{}".format(
            i + 1,
            doc["metadata"].get("source", "unknown"),
            doc["score"],
            doc["text"]
            )
            )

        context = "\n\n".join(context_parts)

        prompt = (
        "请基于以下参考资料回答用户问题。\n"
        "如果参考资料中没有相关信息，请说明无法回答。\n"
        "请在回答末尾标注引用的文档编号。\n\n"
        "参考资料:\n{}\n\n"
        "用户问题: {}\n\n"
        "回答:"
        ).format(context, query)

        return prompt

    def query(self, question):
        """完整 RAG 查询: 检索 + 生成"""
        # Step 1: 检索
        retrieved = self.retrieve(question)

        # Step 2: 构建 Prompt
        prompt = self.generate_prompt(question, retrieved)

        # Step 3: 调用 LLM（模拟）
        # actual: response = llm_client.chat([{"role": "user", "content": prompt}])

        return {
        "question": question,
        "retrieved_docs": retrieved,
        "prompt": prompt
        }

    @staticmethod
    def _mock_embed(text):
        """模拟 Embedding（实际使用 Embedding API）"""
        # 基于文本特征生成伪向量（仅用于教学）
        features = [0.0] * 10
        for c in text:
            idx = ord(c) % 10
            features[idx] += 1.0

        # 归一化
        norm = math.sqrt(sum(f * f for f in features)) or 1.0
        return [f / norm for f in features]

# 运行 RAG 示例
print("\n--- RAG 系统 ---")
rag = SimpleRAG(chunk_size=200, overlap=30, top_k=3)

rag.add_document(
"Python是一种高级编程语言，由Guido van Rossum创建。Python以代码简洁著称。",
source="python_intro.md"
)
rag.add_document(
"RAG是检索增强生成技术，通过检索知识库中的相关文档来增强LLM的回答质量。",
source="rag_doc.md"
)
rag.add_document(
"向量数据库用于存储文本的向量表示，支持相似度检索。常见的有Chroma和Milvus。",
source="vector_db.md"
)

result = rag.query("什么是RAG技术？")
print("问题:", result["question"])
print("检索到文档数:", len(result["retrieved_docs"]))
for doc in result["retrieved_docs"]:
    print("  score={} source={}".format(doc["score"], doc["metadata"]["source"]))
print("Prompt 前80字:", result["prompt"][:80] + "...")

# --- 7.4 检索策略 ---
"""
RAG 检索策略进阶:

1. 纯向量检索 (Dense Retrieval)
   - 优点: 理解语义相似性
   - 缺点: 对关键词/专有名词不敏感

2. 关键词检索 (Sparse Retrieval / BM25)
   - 优点: 精确匹配关键词
   - 缺点: 不理解语义

3. 混合检索 (Hybrid Retrieval)
   - 向量检索 + 关键词检索
   - 合并结果，取两者并集
   - 公式: score = alpha * dense_score + (1-alpha) * sparse_score

4. 重排序 (Rerank)
   - 初筛: 向量检索取 Top-50
   - 精排: Cross-encoder 重新打分，取 Top-5
   - 模型: bge-reranker, cohere-rerank

5. 多查询检索 (Multi-Query)
   - 用 LLM 将用户问题改写为多个变体
   - 每个变体分别检索
   - 合并去重结果

6. HyDE (Hypothetical Document Embeddings)
   - 先让 LLM 假设性回答问题
   - 用假设回答的向量去检索
   - 适合查询和文档风格差异大的场景
"""


# ============================================================
# 八、流式响应（Streaming）
# ============================================================

# --- 8.1 SSE 概念 ---
"""
流式响应: 模型逐 Token 生成，服务器逐块推送

SSE (Server-Sent Events): 服务器单向推送
  - HTTP 长连接
  - Content-Type: text/event-stream
  - 格式: data: {...}\n\n
  - 自动重连
  - 简单可靠，LLM API 最常用

WebSocket: 双向通信
  - 适合实时交互场景
  - 实现更复杂

LLM API 流式响应格式:
  data: {"choices": [{"delta": {"content": "你"}}]}
  data: {"choices": [{"delta": {"content": "好"}}]}
  data: {"choices": [{"delta": {"content": "！"}}]}
  data: [DONE]

流式优势:
  - 首字延迟低（用户不用等全部生成完）
  - 体验更好（打字机效果）
  - 可提前中断不需要的输出
"""

# --- 8.2 流式输出实现 ---
def stream_chat_mock(client, messages, **kwargs):
    """模拟流式 API 调用（教学示例）

    实际使用:
      response = client.session.post(url, json=payload, stream=True)
      for line in response.iter_lines():
          if line.startswith(b"data: "):
              data = json.loads(line[6:])
              if data == "[DONE]":
                  break
              yield data["choices"][0]["delta"].get("content", "")
    """
    # 模拟逐字生成
    mock_reply = "你好！我是AI助手。很高兴为你服务。"
    for char in mock_reply:
        time.sleep(0.05)  # 模拟网络延迟
        yield char

# 流式消费示例
print("\n--- 流式响应 ---")
print("流式输出: ", end="")
full_response = ""
for chunk in stream_chat_mock(None, []):
    print(chunk, end="", flush=True)
    full_response += chunk
print()  # 换行
print("完整回复:", full_response)

# --- 8.3 SSE 服务端实现 ---
"""
使用 FastAPI 实现 SSE 流式端点:

  from fastapi import FastAPI
  from fastapi.responses import StreamingResponse
  import httpx

  app = FastAPI()

  @app.post("/chat/stream")
  async def chat_stream(request: dict):
      async def event_stream():
          async with httpx.AsyncClient() as client:
              async with client.stream(
                  "POST",
                  "https://api.openai.com/v1/chat/completions",
                  json={
                      "model": "gpt-3.5-turbo",
                      "messages": request["messages"],
                      "stream": True
                  },
                  headers={"Authorization": "Bearer sk-xxx"}
              ) as response:
                  for line in response.aiter_lines():
                      if line.startswith("data: "):
                          data = line[6:]
                          if data == "[DONE]":
                              break
                          yield "data: {}\n\n".format(data)

      return StreamingResponse(event_stream(), media_type="text/event-stream")

前端消费 SSE (JavaScript):
  const evtSource = new EventSource("/chat/stream");
  evtSource.onmessage = (e) => {
      const data = JSON.parse(e.data);
      document.getElementById("output").textContent += data.content;
  };
"""


# ============================================================
# 九、LangChain 框架基础
# ============================================================

# --- 9.1 核心概念 ---
"""
LangChain: 最流行的 LLM 应用开发框架

安装: pip install langchain langchain-openai

核心组件:
  1. LLM/ChatModel:     封装模型调用
  2. PromptTemplate:    Prompt 模板管理
  3. OutputParser:       输出解析器
  4. Chain:              链式组合多个组件
  5. Memory:             对话记忆
  6. Retriever:          检索器（RAG）
  7. Tool/Agent:         工具和智能体
  8. Callback:           事件回调

LangChain 版本说明:
  - LangChain (旧):      monolithic 模式，大量 chains
  - LangChain (新, v0.2+): 拆分为 langchain-core, langchain-community, langchain-experimental
  - 推荐: LCEL (LangChain Expression Language) 替代旧版 Chain

LCEL 语法:
  chain = prompt | model | parser
  response = chain.invoke({"question": "..."})
"""

# --- 9.2 Chain 模式模拟 ---
class LangChainMock(object):
    """模拟 LangChain 核心概念（教学示例）

    实际使用: pip install langchain
    """

    # --- Prompt Template ---
    class PromptTemplate(object):
        def __init__(self, input_variables, template):
            self.input_variables = input_variables
            self.template = template

        def format(self, **kwargs):
            result = self.template
            for var in self.input_variables:
                result = result.replace("{" + var + "}", str(kwargs.get(var, "")))
            return result

    # --- Output Parser ---
    class JsonOutputParser(object):
        def parse(self, text):
            try:
                return json.loads(text.strip())
            except json.JSONDecodeError as e:
                raise ValueError("JSON 解析失败: {}".format(e))

    class StrOutputParser(object):
        def parse(self, text):
            return text.strip()

    # --- Simple Chain (模拟 LCEL) ---
    class SimpleChain(object):
        def __init__(self, prompt_template, model_func, parser):
            self.prompt_template = prompt_template
            self.model_func = model_func    # 模拟 LLM 调用
            self.parser = parser

        def invoke(self, inputs):
            # Step 1: 格式化 Prompt
            prompt_text = self.prompt_template.format(**inputs)
            # Step 2: 调用模型
            response = self.model_func(prompt_text)
            # Step 3: 解析输出
            return self.parser.parse(response)

    # --- Runnable (LCEL pipe 支持) ---
    class Runnable(object):
        def __init__(self, func):
            self.func = func

        def invoke(self, input_data):
            return self.func(input_data)

        def __or__(self, other):
            """支持 | 语法: run1 | run2 | run3"""
            def composed(data):
                return other.invoke(self.invoke(data))
            return LangChainMock.Runnable(composed)

# 使用示例
print("\n--- LangChain 模拟 ---")

# 定义模板
prompt = LangChainMock.PromptTemplate(
input_variables=["question"],
template="请简短回答以下问题: {question}"
)

# 模拟模型
mock_model = lambda prompt_text: "42"  # 模拟 LLM 回答

# 构建 Chain
chain = LangChainMock.SimpleChain(
prompt_template=prompt,
model_func=mock_model,
parser=LangChainMock.StrOutputParser()
)

# 执行
answer = chain.invoke({"question": "生命的意义是什么？"})
print("问题: 生命的意义是什么？")
print("回答:", answer)

# LCEL 风格链式调用
print("\n--- LCEL 风格 ---")
step1 = LangChainMock.Runnable(lambda x: "格式化: " + str(x))
step2 = LangChainMock.Runnable(lambda x: x.upper())
step3 = LangChainMock.Runnable(lambda x: x + " [完成]")

pipe = step1 | step2 | step3
result = pipe.invoke("hello")
print("pipeline 输入: hello")
print("pipeline 输出:", result)

# --- 9.3 Memory 模拟 ---
class ConversationBufferMemory(object):
    """模拟 LangChain Memory 组件"""

    def __init__(self, max_tokens=2000):
        self.messages = []
        self.max_tokens = max_tokens

    def save_context(self, user_input, ai_output):
        """保存一轮对话"""
        self.messages.append({"role": "user", "content": user_input})
        self.messages.append({"role": "assistant", "content": ai_output})

    def load_memory(self):
        """加载记忆到消息列表"""
        return list(self.messages)

    def clear(self):
        self.messages = []

print("\n--- Memory 模拟 ---")
memory = ConversationBufferMemory()
memory.save_context("什么是Python？", "Python是一种编程语言。")
memory.save_context("它有什么特点？", "简洁、易学、生态丰富。")
print("记忆消息数:", len(memory.load_memory()))

# 实际 LangChain 用法:
# from langchain.memory import ConversationBufferMemory
# from langchain.chains import ConversationChain
# memory = ConversationBufferMemory()
# chain = ConversationChain(llm=llm, memory=memory)
# chain.predict(input="你好")

# --- 9.4 Retriever 模拟 ---
class SimpleRetriever(object):
    """模拟 LangChain Retriever"""

    def __init__(self, vector_store, top_k=3):
        self.vector_store = vector_store
        self.top_k = top_k

    def get_relevant_documents(self, query_vector):
        """检索相关文档"""
        return self.vector_store.search(query_vector, top_k=self.top_k)

    def invoke(self, query_vector):
        """LCEL 兼容"""
        return self.get_relevant_documents(query_vector)

print("\n--- Retriever 模拟 ---")
retriever = SimpleRetriever(store, top_k=2)
results = retriever.get_relevant_documents(query_vec)
print("检索结果数:", len(results))

# ============================================================
# 十、AI Agent 开发
# ============================================================

# --- 10.1 Agent 架构 ---
"""
AI Agent: LLM 作为大脑，自主规划+调用工具+使用记忆

核心组成:
1. 大脑 (LLM): 推理、规划、决策
2. 感知 (Input): 接收用户指令
3. 记忆 (Memory): 短期(对话历史) + 长期(向量存储)
4. 工具 (Tools): 搜索、计算、代码执行、API调用
5. 行动 (Action): 执行工具调用

Agent 循环:
Thought -> Action -> Observation -> Thought -> Action -> ... -> Final Answer

Agent 类型:
- ReAct: 推理+行动交替（最经典）
- Plan-Execute: 先规划全局，再逐步执行
- Self-Ask: 自问自答，分解问题
- AutoGPT: 自主设定目标并执行
- Multi-Agent: 多个 Agent 协作

常见框架:
- LangChain / LangGraph: 最流行
- AutoGen (微软): 多 Agent 对话
- CrewAI: 角色分工
- MetaGPT: 模拟软件团队
"""

# --- 10.2 ReAct 模式 ---
class ReActAgent(object):
    """ReAct Agent 模拟实现

ReAct = Reasoning + Acting
循环: Thought -> Action -> Observation -> Thought -> ... -> Answer
"""

    def __init__(self, tools_registry, max_iterations=5):
        self.tools = tools_registry
        self.max_iterations = max_iterations

    def run(self, user_question):
        """运行 Agent 循环"""
        print("\n[Agent] 用户问题: {}".format(user_question))

        # 模拟 LLM 的推理和决策过程
        # 实际由 LLM 根据系统提示自动生成
        steps = self._simulate_reasoning(user_question)

        for i, step in enumerate(steps):
            print("\n--- 迭代 {} ---".format(i + 1))
            print("Thought: {}".format(step["thought"]))

            if step.get("action"):
                action_name = step["action"]
                action_input = step["action_input"]
                print("Action: {}({})".format(action_name, action_input))

                # 执行工具
                if action_name in self.tools:
                    result = self.tools[action_name]["function"](**action_input)
                    print("Observation: {}".format(result))
                else:
                    print("Observation: 工具不存在")
            else:
                print("Final Answer: {}".format(step.get("answer", "")))
                return step.get("answer", "")

            return "达到最大迭代次数"

    def _simulate_reasoning(self, question):
        """模拟 LLM 的推理步骤"""
        # 实际由 LLM 根据以下模板生成:
        # """
        # 你是一个能使用工具的助手。
        # 可用工具: {tools}
        # 格式:
        # Thought: 思考下一步
        # Action: 工具名
        # Action Input: 工具参数(JSON)
        # Observation: 工具返回
        # ... (重复)
        # Thought: 我现在知道答案了
        # Final Answer: 最终回答
        # """
        return [
        {
        "thought": "用户想知道北京天气，我需要调用天气查询工具",
        "action": "get_weather",
        "action_input": {"city": "北京"}
        },
        {
        "thought": "获取到了北京天气信息，现在可以回答用户了",
        "answer": "北京当前天气: 晴，气温25°C，湿度40%。"
        }
        ]

# 运行 Agent
print("\n--- ReAct Agent ---")
agent = ReActAgent(TOOL_REGISTRY)
agent.run("北京今天天气怎么样？")

# --- 10.3 工具调用循环（通用版） ---
class ToolAgent(object):
    """通用工具调用 Agent"""

    def __init__(self, llm_client, tools_registry, max_steps=5):
        self.llm = llm_client
        self.tools = tools_registry
        self.max_steps = max_steps

    def get_system_prompt(self):
        """构建 Agent 系统提示"""
        tool_descs = []
        for name, tool in self.tools.items():
            params = tool["parameters"].get("properties", {})
            param_str = ", ".join(
            "{}: {}".format(p, info.get("type", "string"))
            for p, info in params.items()
            )
            tool_descs.append(
            " - {}({}): {}".format(name, param_str, tool["description"])
            )

        return (
        "你是一个能使用工具的AI助手。\n\n"
        "可用工具:\n{}\n\n"
        "规则:\n"
        "1. 如果需要使用工具，输出JSON格式: "
        '{{"tool": "工具名", "args": {{参数}}}}\n'
        "2. 如果已有足够信息，直接给出最终回答\n"
        "3. 一次只调用一个工具"
        ).format("\n".join(tool_descs))

    def run(self, user_input):
        """运行 Agent"""
        messages = [
        {"role": "system", "content": self.get_system_prompt()},
        {"role": "user", "content": user_input}
        ]

        for step in range(self.max_steps):
            # 调用 LLM（模拟）
            # response = self.llm.chat(messages)
            response = self._mock_llm_response(user_input, step)

            # 尝试解析工具调用
            try:
                parsed = json.loads(response)
                if "tool" in parsed:
                    tool_name = parsed["tool"]
                    tool_args = parsed.get("args", {})

                    # 执行工具
                    if tool_name in self.tools:
                        result = self.tools[tool_name]["function"](**tool_args)
                        # 将结果加入对话
                        messages.append({"role": "assistant", "content": response})
                        messages.append({
                        "role": "user",
                        "content": "工具返回结果: {}".format(json.dumps(result, ensure_ascii=False))
                        })
                        print("[Step {}] 调用 {} -> {}".format(step + 1, tool_name, result))
                        continue
            except (json.JSONDecodeError, ValueError):
                pass

            # 非工具调用 = 最终回答
            print("[Step {}] 最终回答: {}".format(step + 1, response[:50]))
            return response

        return "达到最大步骤数"

    @staticmethod
    def _mock_llm_response(question, step):
        """模拟 LLM 回复"""
        if step == 0:
            return json.dumps({
            "tool": "search_database",
            "args": {"query": "Python"}
            }, ensure_ascii=False)
        return "根据查询结果，找到了相关文档。"

print("\n--- 工具调用 Agent ---")
tool_agent = ToolAgent(None, TOOL_REGISTRY)
tool_agent.run("帮我搜索Python相关文档")

# --- 10.4 多 Agent 协作 ---
"""
多 Agent 协作模式:

1. 角色分工模式 (CrewAI 风格):
- Researcher: 负责信息收集
- Writer: 负责撰写内容
- Reviewer: 负责审核质量
- Editor: 负责最终编辑

2. 对话模式 (AutoGen 风格):
- Agent 间通过消息对话
- Assistant Agent + User Proxy Agent
- 可自主发起对话

3. 流水线模式 (LangGraph):
- 有向无环图 (DAG) 定义执行顺序
- 每个 Agent 处理特定阶段
- 支持条件分支、循环

4. 层级模式:
- Manager Agent 负责调度
- Worker Agents 负责执行
- Manager 决定调用哪个 Worker

LangGraph 核心概念:
- State: 全局状态对象（在节点间传递）
- Node: Agent/函数节点
- Edge: 节点间的连接
- Graph: 整个流程图
- 支持条件边、循环、人工介入
"""

class MultiAgentSimulator(object):
    """多 Agent 协作模拟"""

    def __init__(self):
        self.agents = {}
        self.results = {}

    def add_agent(self, name, role, task_func):
        self.agents[name] = {"role": role, "task": task_func}

    def run_pipeline(self, input_data):
        """流水线模式: Agent 依次执行"""
        print("\n--- 多Agent流水线 ---")
        current_data = input_data

        for name, agent in self.agents.items():
            print("\n[{}] 角色: {}".format(name, agent["role"]))
            result = agent["task"](current_data)
            self.results[name] = result
            current_data = result
            print(" 输出: {}...".format(str(result)[:50]))

        return current_data

# 模拟多 Agent
sim = MultiAgentSimulator()
sim.add_agent("researcher", "研究员", lambda x: {"research": "已收集关于'{}'的资料".format(x)})
sim.add_agent("writer", "撰写者", lambda x: {"draft": "基于{}撰写了初稿".format(x.get("research", ""))})
sim.add_agent("reviewer", "审核员", lambda x: {"final": "审核通过: {}".format(x.get("draft", ""))})

final = sim.run_pipeline("大语言模型技术")
print("\n最终结果:", final)


# ============================================================
# 十一、模型微调概念
# ============================================================

# --- 11.1 微调方法对比 ---
"""
模型微调: 在预训练模型基础上，用特定领域数据继续训练

微调方法对比:

┌──────────────┬──────────┬──────────┬──────────┬───────────┐
│ 方法 │ 训练参数 │ 显存需求 │ 效果 │ 速度 │
├──────────────┼──────────┼──────────┼──────────┼───────────┤
│ 全量微调 │ 100% │ 极高 │ 最好 │ 最慢 │
│ LoRA │ 0.1~1% │ 中等 │ 接近全量 │ 快 │
│ QLoRA │ 0.1~1% │ 低(4bit) │ 略低于LoRA│ 快 │
│ Prefix Tuning│ <0.1% │ 低 │ 一般 │ 快 │
│ P-Tuning v2 │ <0.1% │ 低 │ 较好 │ 快 │
└──────────────┴──────────┴──────────┴──────────┴───────────┘

LoRA (Low-Rank Adaptation):
- 原理: 在原权重旁加一个低秩矩阵 W' = W + BA
其中 B(d*r), A(r*d), r << d (秩远小于维度)
- 训练时只更新 B 和 A，原 W 冻结
- 推理时可将 BA 合并回 W，无额外延迟
- 可训练多个 LoRA 适配器，按需切换
- 常用秩: r=8, r=16, r=64

QLoRA (Quantized LoRA):
- 在 LoRA 基础上，将基础模型量化为 4-bit
- 显存需求大幅降低（7B 模型约需 6GB 显存）
- 基座模型用 NF4 量化，LoRA 参数保持 fp16/bf16
- 适合在消费级 GPU 上微调大模型
"""

# --- 11.2 微调数据准备 ---
class FineTuneDataFormatter(object):
    """微调数据格式化工具"""

    @staticmethod
    def to_alpaca_format(instruction, input_text, output):
        """Alpaca 格式（指令微调常用）

格式:
{
"instruction": "指令",
"input": "输入(可选)",
"output": "期望输出"
}
"""
        return {
        "instruction": instruction,
        "input": input_text or "",
        "output": output
        }

    @staticmethod
    def to_chatml_format(messages):
        """ChatML 格式（对话微调）

格式:
{
"messages": [
{"role": "system", "content": "..."},
{"role": "user", "content": "..."},
{"role": "assistant", "content": "..."}
]
}
"""
        return {"messages": messages}

    @staticmethod
    def to_sharegpt_format(conversations):
        """ShareGPT 格式

格式:
{
"conversations": [
{"from": "human", "value": "..."},
{"from": "gpt", "value": "..."}
]
}
"""
        return {"conversations": conversations}

    @staticmethod
    def format_for_training(instruction, input_text, output, system_prompt=None):
        """构建训练文本（LLaMA 风格）

将指令、输入、输出拼接为一段文本
"""
        parts = []
        if system_prompt:
            parts.append(system_prompt)
        parts.append("### Instruction:\n{}".format(instruction))
        if input_text:
            parts.append("### Input:\n{}".format(input_text))
        parts.append("### Response:\n{}".format(output))
        return "\n\n".join(parts)

print("\n--- 微调数据格式 ---")

# Alpaca 格式
alpaca_data = FineTuneDataFormatter.to_alpaca_format(
instruction="将以下句子翻译成英文",
input_text="今天天气真好",
output="The weather is really nice today."
)
print("Alpaca 格式:", json.dumps(alpaca_data, ensure_ascii=False))

# ChatML 格式
chatml_data = FineTuneDataFormatter.to_chatml_format([
{"role": "system", "content": "你是翻译助手"},
{"role": "user", "content": "翻译: 你好"},
{"role": "assistant", "content": "Hello"}
])
print("ChatML 格式:", json.dumps(chatml_data, ensure_ascii=False))

# 训练文本
train_text = FineTuneDataFormatter.format_for_training(
instruction="将以下句子翻译成英文",
input_text="今天天气真好",
output="The weather is really nice today.",
system_prompt="你是一个专业的中英翻译助手。"
)
print("\n训练文本:")
print(train_text)

# --- 11.3 微调注意事项 ---
"""
微调最佳实践:

1. 数据质量 > 数据数量
- 100条高质量数据 > 10000条低质量数据
- 确保 instruction/output 一致性
- 去重、清洗、人工审核

2. 数据量建议
- 简单任务: 100~500 条
- 领域适配: 500~5000 条
- 复杂能力: 5000~50000 条
- 不建议超过 10 万条（易过拟合）

3. 学习率设置
- 全量微调: 1e-5 ~ 2e-5
- LoRA: 1e-4 ~ 2e-4 (更高，因为只训少量参数)
- QLoRA: 1e-4 ~ 2e-4

4. 评估方法
- 人工评估: 最可靠
- BLEU/ROUGE: 文本生成质量
- 困惑度 (Perplexity): 模型困惑度
- 对比测试: 微调前后对比

5. 常见问题
- 过拟合: 训练集表现好，泛化差 -> 减少epoch/数据量
- 灾难遗忘: 微调后丧失原有能力 -> 混合通用数据训练
- 格式崩溃: 输出格式混乱 -> 统一训练数据格式

6. 微调工具
- LLaMA-Factory: 开箱即用的 Web UI 微调工具
- Axolotl: 配置文件驱动
- Unsloth: 2x 加速，省显存
- transformers: HuggingFace 官方库（灵活但复杂）
"""


# ============================================================
# 十二、LLM 应用架构与实践
# ============================================================

# --- 12.1 模型网关 ---
class ModelGateway(object):
    """模型网关: 统一管理多个 LLM 模型的调用

功能:
- 多模型路由: 根据任务选择最合适的模型
- 负载均衡: 多个实例间分配请求
- 限流: 防止过载
- 缓存: 缓存相同请求的响应
- 日志: 记录请求和响应
- 降级: 主模型失败时切换备用模型
"""

    def __init__(self):
        self.models = {} # model_name -> config
        self.call_count = {} # model_name -> count

    def register_model(self, name, client, priority=0, max_tokens=4096):
        """注册模型"""
        self.models[name] = {
        "client": client,
        "priority": priority,
        "max_tokens": max_tokens,
        "available": True
        }
        self.call_count[name] = 0

    def route(self, messages, preferred_model=None, **kwargs):
        """路由请求到合适的模型"""
        # 策略1: 优先使用指定模型
        if preferred_model and preferred_model in self.models:
            if self.models[preferred_model]["available"]:
                return self._call_model(preferred_model, messages, **kwargs)

        # 策略2: 按优先级选择
        sorted_models = sorted(
        self.models.items(),
        key=lambda x: x[1]["priority"],
        reverse=True
        )

        for name, config in sorted_models:
            if config["available"]:
                return self._call_model(name, messages, **kwargs)

        return {"error": "没有可用的模型"}

    def _call_model(self, model_name, messages, **kwargs):
        """调用指定模型（模拟）"""
        self.call_count[model_name] = self.call_count.get(model_name, 0) + 1
        return {
        "model": model_name,
        "response": "（模拟回复）",
        "tokens_used": 100
        }

    def get_stats(self):
        """获取调用统计"""
        return dict(self.call_count)

print("\n--- 模型网关 ---")
gateway = ModelGateway()
gateway.register_model("gpt-4", client=None, priority=10)
gateway.register_model("gpt-3.5-turbo", client=None, priority=5)
gateway.register_model("llama3", client=None, priority=1)

result = gateway.route([{"role": "user", "content": "你好"}])
print("路由结果:", result)
print("调用统计:", gateway.get_stats())

# --- 12.2 限流 ---
class TokenBucketRateLimiter(object):
    """令牌桶限流器"""

    def __init__(self, rate, capacity):
        """
Args:
rate: 令牌生成速率 (个/秒)
capacity: 桶容量
"""
        self.rate = rate
        self.capacity = capacity
        self.tokens = capacity
        self.last_time = time.time()

    def acquire(self):
        """尝试获取一个令牌"""
        now = time.time()
        elapsed = now - self.last_time
        self.last_time = now

        # 补充令牌
        self.tokens = min(self.capacity, self.tokens + elapsed * self.rate)

        if self.tokens >= 1:
            self.tokens -= 1
            return True
        return False

print("\n--- 限流 ---")
limiter = TokenBucketRateLimiter(rate=2, capacity=5) # 2个/秒，桶容量5
for i in range(8):
    allowed = limiter.acquire()
    print("请求{}: {}".format(i + 1, "通过" if allowed else "限流"))
    time.sleep(0.1)

# --- 12.3 缓存 ---
class ResponseCache(object):
    """LLM 响应缓存"""

    def __init__(self, max_size=1000):
        self.cache = {}
        self.max_size = max_size
        self.order = [] # LRU 顺序

    @staticmethod
    def _make_key(messages, model):
        """生成缓存键"""
        return json.dumps({"messages": messages, "model": model}, sort_keys=True)

    def get(self, messages, model):
        key = self._make_key(messages, model)
        if key in self.cache:
            # 更新 LRU 顺序
            self.order.remove(key)
            self.order.append(key)
            return self.cache[key]
        return None

    def set(self, messages, model, response):
        key = self._make_key(messages, model)

        # LRU 淘汰
        if len(self.cache) >= self.max_size and self.order:
            oldest = self.order.pop(0)
            del self.cache[oldest]

        self.cache[key] = response
        self.order.append(key)

print("\n--- 响应缓存 ---")
cache = ResponseCache(max_size=10)
msgs = [{"role": "user", "content": "你好"}]
cache.set(msgs, "gpt-3.5", "你好！有什么可以帮你的？")
cached = cache.get(msgs, "gpt-3.5")
print("缓存命中:", cached is not None)
print("缓存内容:", cached)

# --- 12.4 最佳实践汇总 ---
"""
LLM 应用开发最佳实践:

1. Prompt 管理
- 版本控制: 将 Prompt 作为代码管理
- A/B 测试: 对比不同 Prompt 效果
- 模板化: 使用变量+模板，避免硬编码
- 文档化: 记录 Prompt 设计意图和变更历史

2. 成本控制
- 模型分级: 简单任务用小模型，复杂任务用大模型
- 缓存: 相同请求直接返回缓存
- 批处理: 合并多个请求
- 截断: 控制上下文长度
- 流式: 生成到足够内容即停止

3. 延迟优化
- 流式响应: 首字延迟低
- 模型选择: 小模型更快
- 并行调用: 无依赖的请求并行处理
- 预计算: 提前生成常用内容

4. 可靠性
- 重试机制: 指数退避重试
- 降级策略: 主模型失败切备用
- 超时控制: 设置合理超时
- 熔断: 错误率过高时熔断
- 监控: 记录延迟、错误率、Token 使用

5. 安全
- 输入过滤: 过滤恶意 Prompt (Prompt Injection)
- 输出审查: 检查模型输出是否合规
- 敏感信息: 不在 Prompt 中包含敏感数据
- 限流: 防止滥用
- 审计日志: 记录所有请求

6. 评估
- 自动评估: 用 LLM 评估 LLM 输出
- 人工评估: 人工打分
- 在线评估: A/B 测试，用户反馈
- 指标: 准确率、相关性、流畅度

7. 常见架构模式
┌──────────────┐ ┌──────────────┐ ┌──────────────┐
│ 用户请求 │──>│ API 网关 │──>│ 模型路由 │
└──────────────┘ │ (鉴权/限流) │ │ (选择模型) │
└──────────────┘ └──────┬───────┘
│
┌──────────────────────┼──────────────────────┐
│ │ │
┌──────v──────┐ ┌────────v───────┐ ┌───────v──────┐
│ RAG 检索 │ │ Function Call │ │ 直接对话 │
│ (向量库) │ │ (工具调用) │ │ (LLM) │
└─────────────┘ └─────────────────┘ └──────────────┘
│ │ │
└──────────────────────┼──────────────────────┘
│
┌──────v──────┐
│ 响应处理 │
│ (缓存/日志) │
└─────────────┘
"""


# ============================================================
# 总结: LLM 知识体系全景
# ============================================================

print("\n" + "=" * 60)
print("LLM 大语言模型 完整学习指南 - 全部内容执行完毕！")
print("=" * 60)

"""
LLM 学习路线推荐:

入门阶段:
1. 理解 Token / Embedding / Context 基本概念 (本文 二~六章)
2. 学会调用 LLM API (本文 四章)
3. 掌握 Prompt Engineering (本文 三章)

进阶阶段:
4. 实现 RAG 系统 (本文 六~七章)
-> 动手搭建一个文档问答系统
5. 学习 Function Calling (本文 五章)
-> 让 LLM 能调用外部工具
6. 掌握 LangChain 框架 (本文 九章)
-> pip install langchain, 跟着官方教程

高级阶段:
7. 开发 AI Agent (本文 十章)
-> LangGraph / AutoGen / CrewAI
8. 模型微调实践 (本文 十一章)
-> LLaMA-Factory + 开源模型
9. 构建生产级应用 (本文 十二章)
-> 模型网关 + 限流 + 缓存 + 监控

推荐学习资源:
- OpenAI API 文档: https://platform.openai.com/docs
- LangChain 文档: https://python.langchain.com
- LangGraph 文档: https://langchain-ai.github.io/langgraph
- HuggingFace 课程: https://huggingface.co/learn
- 论文: Attention is All You Need (Transformer)
- 论文: LoRA (低秩微调)
- 论文: InstructGPT (RLHF)

实践项目建议:
1. 个人知识库问答 (RAG): 上传文档 -> 提问 -> 回答
2. 代码助手: 选定代码 -> 解释/优化/补全
3. 客服机器人: FAQ + 多轮对话 + 人工接管
4. 数据分析助手: 自然语言 -> SQL -> 图表
5. 多 Agent 协作: 需求分析 -> 设计 -> 编码 -> 测试
"""
