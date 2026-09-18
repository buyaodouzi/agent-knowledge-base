# -*- coding: utf-8 -*-
"""
AI 开发框架深入指南
LangChain / LlamaIndex / AutoGen / CrewAI 深度对比与实战

对应总纲(0.py) 二十(B6): AI 开发框架

目录:
一、框架概述与对比
二、LangChain 深入
三、LlamaIndex 深入
四、AutoGen 深入
五、CrewAI 深入
六、LangGraph 深入
七、框架选型决策
八、自定义框架构建
九、性能优化与调试
十、最佳实践总结

兼容性说明:
- 目标 Python 版本: 3.6.8
- 使用纯 Python 实现核心逻辑，无第三方依赖
- 实际使用: pip install langchain langgraph llama-index autogen crewai
"""

import re
import json
import time
import math
import random
import hashlib
from collections import defaultdict, deque
from abc import ABCMeta, abstractmethod

# ============================================================
# 一、框架概述与对比
# ============================================================

print("=" * 60)
print("一、框架概述与对比")
print("=" * 60)

print("""
主流 AI 开发框架:

┌───────────────┬──────────┬──────────┬──────────┬──────────┬──────────┐
│ 框架 │ 定位 │ 核心能力 │ 适用场景 │ 学习曲线 │ 生态 │
├───────────────┼──────────┼──────────┼──────────┼──────────┼──────────┤
│ LangChain │ 通用LLM │ Chain │ 通用开发 │ 中等 │ 最丰富 │
│ LangGraph │ 状态机 │ Graph │ 复杂流程 │ 较高 │ 新兴 │
│ LlamaIndex │ 数据框架 │ Index │ RAG/搜索 │ 中等 │ RAG最强 │
│ AutoGen │ 多Agent │ 对话 │ 多智能体 │ 中等 │ 中等 │
│ CrewAI │ 团队模拟 │ Role │ 任务协作 │ 简单 │ 中等 │
│ Semantic Kernel│ 企业级 │ Plugin │ 微软生态 │ 中等 │ 中等 │
│ Haystack │ 管道式 │ Pipeline │ 搜索/RAG │ 中等 │ 较丰富 │
└───────────────┴──────────┴──────────┴──────────┴──────────┴──────────┘

选择框架的关键考量:
1. 项目复杂度: 简单 → LangChain, 复杂 → LangGraph
2. 核心需求: RAG → LlamaIndex, Agent → AutoGen/CrewAI
3. 团队经验: 新手 → CrewAI, 专家 → 自定义
4. 生态成熟度: LangChain 最成熟
5. 性能要求: 高性能 → 自定义或 Haystack
""")


# ============================================================
# 二、LangChain 深入
# ============================================================

print("=" * 60)
print("二、LangChain 深入")
print("=" * 60)

print("""
LangChain 核心概念:
- Chain: 链式调用，将多个步骤串联
- Prompt: 提示词模板
- LLM: 语言模型接口
- Memory: 对话记忆
- Agent: 智能体
- Tool: 工具
- Retriever: 检索器
- Output Parser: 输出解析
""")


# --- LangChain 核心抽象的纯 Python 实现 ---

class LLMInterface(object):
    """LLM 接口 (模拟)"""

    def __init__(self, model="gpt-4o", temperature=0.7):
        self.model = model
        self.temperature = temperature
        self.call_count = 0

    def invoke(self, prompt, **kwargs):
        """调用 LLM (模拟)"""
        self.call_count += 1
        # 模拟不同类型的回复
        if "总结" in prompt:
            return "总结: " + prompt[:50] + "..."
        elif "翻译" in prompt:
            return "Translation of: " + prompt[:50]
        elif "分类" in prompt:
            return "分类结果: general"
        else:
            return "模拟回复: 基于 '{}' 的分析结果".format(prompt[:30])

    def stream(self, prompt, **kwargs):
        """流式输出"""
        response = self.invoke(prompt, **kwargs)
        for char in response:
            yield char
            time.sleep(0.01)


class PromptTemplate(object):
    """LangChain 风格的 Prompt 模板"""

    def __init__(self, template, input_variables=None):
        self.template = template
        self.input_variables = input_variables or self._extract_variables()

    def _extract_variables(self):
        """提取模板变量"""
        return re.findall(r'\{(\w+)\}', self.template)

    def format(self, **kwargs):
        """格式化"""
        result = self.template
        for var in self.input_variables:
            if var in kwargs:
                result = result.replace("{" + var + "}", str(kwargs[var]))
        return result

    def partial(self, **kwargs):
        """部分填充"""
        template = self.format(**kwargs)
        remaining = [v for v in self.input_variables if v not in kwargs]
        return PromptTemplate(template, remaining)


class ChatPromptTemplate(PromptTemplate):
    """聊天 Prompt 模板"""

    def __init__(self, messages, input_variables=None):
        # messages: [{"role": "system", "content": "..."}, ...]
        self.messages = messages
        self.input_variables = input_variables or self._extract_all_variables()

    def _extract_all_variables(self):
        variables = set()
        for msg in self.messages:
            variables.update(re.findall(r'\{(\w+)\}', msg["content"]))
        return list(variables)

    def format_messages(self, **kwargs):
        """格式化为消息列表"""
        formatted = []
        for msg in self.messages:
            content = msg["content"]
            for var in self.input_variables:
                if var in kwargs:
                    content = content.replace("{" + var + "}", str(kwargs[var]))
            formatted.append({"role": msg["role"], "content": content})
        return formatted

    def format(self, **kwargs):
        """格式化为字符串"""
        messages = self.format_messages(**kwargs)
        return "\n".join("{}: {}".format(m["role"], m["content"]) for m in messages)


class OutputParser(object):
    """输出解析器"""

    def parse(self, text):
        """解析输出"""
        raise NotImplementedError

    def get_format_instructions(self):
        """获取格式说明"""
        return ""


class SimpleJsonParser(OutputParser):
    """JSON 输出解析器"""

    def parse(self, text):
        try:
            # 尝试提取 JSON
            json_match = re.search(r'\{.*\}', text, re.DOTALL)
            if json_match:
                return json.loads(json_match.group())
            return {"raw": text}
        except json.JSONDecodeError:
            return {"raw": text}

    def get_format_instructions(self):
        return "请以 JSON 格式输出: {\"key\": \"value\"}"


class Chain(object):
    """Chain 基类"""

    def __init__(self, **kwargs):
        self.memory = kwargs.get("memory")
        self.callbacks = kwargs.get("callbacks", [])

    def invoke(self, input_data):
        """执行 Chain"""
        raise NotImplementedError

    def _trigger_callbacks(self, event, data):
        """触发回调"""
        for cb in self.callbacks:
            if hasattr(cb, event):
                getattr(cb, event)(data)


class LLMChain(Chain):
    """LLM 链: Prompt → LLM → Output Parser"""

    def __init__(self, llm, prompt, output_parser=None, **kwargs):
        super(LLMChain, self).__init__(**kwargs)
        self.llm = llm
        self.prompt = prompt
        self.output_parser = output_parser

    def invoke(self, input_data):
        """执行链"""
        self._trigger_callbacks("on_chain_start", {"input": input_data})

        # 1. 格式化 Prompt
        if isinstance(input_data, dict):
            formatted = self.prompt.format(**input_data)
        else:
            formatted = self.prompt.format(input=input_data)

        # 2. 调用 LLM
        response = self.llm.invoke(formatted)

        # 3. 解析输出
        if self.output_parser:
            result = self.output_parser.parse(response)
        else:
            result = response

        self._trigger_callbacks("on_chain_end", {"output": result})
        return result


class SequentialChain(Chain):
    """顺序链: 多个 Chain 串联执行"""

    def __init__(self, chains, input_variables=None, output_variables=None, **kwargs):
        super(SequentialChain, self).__init__(**kwargs)
        self.chains = chains
        self.input_variables = input_variables or []
        self.output_variables = output_variables or []

    def invoke(self, input_data):
        """顺序执行"""
        data = dict(input_data)

        for i, chain in enumerate(self.chains):
            print(" [Chain {}] 执行...".format(i + 1))
            result = chain.invoke(data)
            if isinstance(result, dict):
                data.update(result)
            else:
                data["chain_{}_output".format(i + 1)] = result

        return data


# --- LangChain 测试 ---
print("\n--- LangChain 核心测试 ---")

llm = LLMInterface(model="gpt-4o", temperature=0.5)

# Prompt 模板
prompt = PromptTemplate(
    "请根据以下主题写一段总结:\n主题: {topic}\n内容: {content}\n总结:",
    ["topic", "content"]
)

# LLM Chain
chain = LLMChain(llm=llm, prompt=prompt, output_parser=None)

result = chain.invoke({
    "topic": "人工智能",
    "content": "AI 是计算机科学的一个分支"
})
print("Chain 结果:", result[:80])

# 聊天 Prompt
chat_prompt = ChatPromptTemplate([
    {"role": "system", "content": "你是一个专业的{role}。"},
    {"role": "user", "content": "请回答: {question}"}
])

messages = chat_prompt.format_messages(role="翻译官", question="什么是 RAG?")
print("\nChat Prompt 消息:")
for msg in messages:
    print(" {}: {}...".format(msg["role"], msg["content"][:50]))

# JSON 解析器
json_llm = LLMInterface()
json_chain = LLMChain(
    llm=json_llm,
    prompt=PromptTemplate("分类以下文本: {text}\n返回: {{\"category\": \"...\"}}", ["text"]),
    output_parser=SimpleJsonParser()
)
json_result = json_chain.invoke({"text": "Python 编程"})
print("\nJSON 解析结果:", json_result)


# ============================================================
# 三、LlamaIndex 深入
# ============================================================

print("\n" + "=" * 60)
print("三、LlamaIndex 深入")
print("=" * 60)

print("""
LlamaIndex 核心概念:
- Document: 文档
- Node: 文档节点 (分块)
- Index: 索引 (Vector/List/Tree/Keyword)
- Query Engine: 查询引擎
- Response Synthesizer: 响应合成器
- Retriever: 检索器
""")


# --- LlamaIndex 核心抽象的纯 Python 实现 ---

class Document(object):
    """LlamaIndex 文档"""

    def __init__(self, text, metadata=None, doc_id=None):
        self.text = text
        self.metadata = metadata or {}
        self.id_ = doc_id or hashlib.md5(text[:100].encode()).hexdigest()[:12]

    def get_content(self):
        return self.text

    def get_metadata(self):
        return self.metadata


class TextSplitter(object):
    """文本分割器"""

    def __init__(self, chunk_size=200, chunk_overlap=20):
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap

    def split_text(self, text):
        """分割文本"""
        if len(text) <= self.chunk_size:
            return [text]

        chunks = []
        start = 0
        while start < len(text):
            end = min(start + self.chunk_size, len(text))
            chunks.append(text[start:end])
            if end >= len(text):
                break
            start = end - self.chunk_overlap
        return chunks

    def split_documents(self, documents):
        """分割文档为节点"""
        nodes = []
        for doc in documents:
            chunks = self.split_text(doc.get_content())
            for i, chunk in enumerate(chunks):
                node = Node(
                    text=chunk,
                    doc_id=doc.id_,
                    node_id="{}_{}".format(doc.id_, i),
                    metadata=doc.get_metadata()
                )
            nodes.append(node)
        return nodes


class Node(object):
    """文档节点"""

    def __init__(self, text, doc_id=None, node_id=None, metadata=None):
        self.text = text
        self.doc_id = doc_id
        self.id_ = node_id or hashlib.md5(text[:100].encode()).hexdigest()[:12]
        self.metadata = metadata or {}
        self.embedding = None
        self.relationships = {}

    def get_content(self):
        return self.text

    def set_embedding(self, embedding):
        self.embedding = embedding


class VectorIndex(object):
    """向量索引 (LlamaIndex 风格)"""

    def __init__(self, nodes=None, dim=64):
        self.nodes = nodes or []
        self.dim = dim
        self.embeddings = []

    def add_nodes(self, nodes):
        """添加节点"""
        for node in nodes:
            if node.embedding is None:
                # 简化: 基于文本哈希生成 embedding
                node.set_embedding(self._text_to_vector(node.text))
            self.nodes.append(node)
            self.embeddings.append(node.embedding)

    def _text_to_vector(self, text):
        """文本转向量 (简化)"""
        vector = [0.0] * self.dim
        for i, char in enumerate(text[:self.dim]):
            vector[i] = ord(char) / 256.0
            # 归一化
            norm = math.sqrt(sum(v * v for v in vector))
            if norm > 0:
                vector = [v / norm for v in vector]
        return vector

    def query(self, query_text, top_k=3):
        """检索"""
        query_vec = self._text_to_vector(query_text)

        scored = []
        for node, emb in zip(self.nodes, self.embeddings):
            sim = self._cosine_sim(query_vec, emb)
            scored.append((sim, node))

        scored.sort(key=lambda x: x[0], reverse=True)
        return scored[:top_k]

    def _cosine_sim(self, v1, v2):
        dot = sum(a * b for a, b in zip(v1, v2))
        n1 = math.sqrt(sum(a * a for a in v1))
        n2 = math.sqrt(sum(b * b for b in v2))
        return dot / max(n1 * n2, 1e-10)


class QueryEngine(object):
    """查询引擎"""

    def __init__(self, index, llm=None):
        self.index = index
        self.llm = llm or LLMInterface()

    def query(self, question, top_k=3):
        """查询"""
        # 1. 检索
        retrieved = self.index.query(question, top_k=top_k)

        # 2. 构建上下文
        context = "\n".join(
            "片段{}: {}".format(i + 1, node.text[:50])
            for i, (score, node) in enumerate(retrieved)
        )

        # 3. 生成
        prompt = "上下文:\n{}\n\n问题: {}\n回答:".format(context, question)
        response = self.llm.invoke(prompt)

        return {
            "question": question,
            "answer": response,
            "source_nodes": [
            {"score": score, "text": node.text[:80], "doc_id": node.doc_id}
            for score, node in retrieved
        ]
        }


# --- LlamaIndex 测试 ---
print("\n--- LlamaIndex 核心测试 ---")

# 创建文档
documents = [
    Document("Python 是一种高级编程语言，支持面向对象编程。它有简洁的语法和丰富的标准库。",
    metadata={"source": "python-intro.pdf"}),
    Document("FastAPI 是现代 Python Web 框架，基于 Starlette 和 Pydantic，支持异步和自动文档生成。",
    metadata={"source": "fastapi-docs.pdf"}),
    Document("机器学习是人工智能的分支，通过数据训练模型进行预测和决策。",
    metadata={"source": "ml-basics.pdf"}),
]

# 分割
splitter = TextSplitter(chunk_size=100, chunk_overlap=20)
nodes = splitter.split_documents(documents)

print("文档数: {}, 节点数: {}".format(len(documents), len(nodes)))

# 索引
index = VectorIndex(dim=64)
index.add_nodes(nodes)

# 查询引擎
engine = QueryEngine(index, llm=LLMInterface())

# 查询
result = engine.query("Python 有什么特点？")
print("\n查询: Python 有什么特点？")
print("答案:", result["answer"][:60])
print("来源:")
for src in result["source_nodes"]:
    print(" (score={:.3f}) {}...".format(src["score"], src["text"][:40]))


# ============================================================
# 四、AutoGen 深入
# ============================================================

print("\n" + "=" * 60)
print("四、AutoGen 深入")
print("=" * 60)

print("""
AutoGen 核心概念:
- AssistantAgent: AI 助手 Agent
- UserProxyAgent: 用户代理 (可自动或人工)
- GroupChat: 群聊 (多 Agent 对话)
- ConversableAgent: 可对话 Agent 基类

工作模式:
UserProxy → Assistant → UserProxy → Assistant → ... → 完成
""")


class ConversableAgent(object):
    """AutoGen 风格的可对话 Agent"""

    def __init__(self, name, system_message="", llm=None, human_input_mode="NEVER"):
        self.name = name
        self.system_message = system_message
        self.llm = llm or LLMInterface()
        self.human_input_mode = human_input_mode # NEVER, TERMINATE, ALWAYS
        self.chat_history = []
        self._consecutive_auto_reply = 0
        self.max_consecutive_auto_reply = 10

    def generate_reply(self, messages, sender=None):
        """生成回复"""
        # 构建完整 prompt
        prompt = self.system_message + "\n"
        for msg in messages[-5:]: # 最近5条
            prompt += "{}: {}\n".format(msg.get("name", "user"), msg.get("content", ""))

        # 调用 LLM
        response = self.llm.invoke(prompt)

        if "TERMINATE" in response or self._consecutive_auto_reply >= self.max_consecutive_auto_reply:
            return None # 结束对话

        self._consecutive_auto_reply += 1
        return {"content": response, "name": self.name, "role": "assistant"}

    def reset(self):
        """重置"""
        self.chat_history = []
        self._consecutive_auto_reply = 0


class AssistantAgent(ConversableAgent):
    """AI 助手 Agent"""

    def __init__(self, name, system_message="", llm=None):
        super(AssistantAgent, self).__init__(name, system_message, llm, "NEVER")


class UserProxyAgent(ConversableAgent):
    """用户代理 Agent"""

    def __init__(self, name, human_input_mode="NEVER", system_message=""):
        super(UserProxyAgent, self).__init__(name, system_message, None, human_input_mode)
        self.max_consecutive_auto_reply = 10

    def generate_reply(self, messages, sender=None):
        """用户代理的回复"""
        if self.human_input_mode == "ALWAYS":
            # 实际场景中会等待人工输入
            return {"content": "[模拟人工输入]", "name": self.name}

        # 自动模式
        last_msg = messages[-1] if messages else {}
        content = last_msg.get("content", "")

        if "请完成" in content or "TERMINATE" in content:
            return None

        # 自动跟进
        self._consecutive_auto_reply += 1
        if self._consecutive_auto_reply > 3:
            return {"content": "TERMINATE", "name": self.name}

        return {"content": "收到，请继续。", "name": self.name}


class GroupChat(object):
    """群聊"""

    def __init__(self, agents, messages=None, max_round=10):
        self.agents = agents
        self.messages = messages or []
        self.max_round = max_round
        self._agent_index = 0

    def run(self, initial_message):
        """运行群聊"""
        self.messages.append({
            "content": initial_message,
            "name": "user",
            "role": "user"
        })

        print("\n--- GroupChat 开始 ---")
        print("[user]: {}".format(initial_message[:60]))

        for round_num in range(self.max_round):
            # 选择下一个 agent
            current_agent = self.agents[self._agent_index % len(self.agents)]
            self._agent_index += 1

            # 生成回复
            reply = current_agent.generate_reply(self.messages, sender=current_agent)

            if reply is None:
                print("[{}]: (对话结束)".format(current_agent.name))
                break

            self.messages.append(reply)
            print("[{}]: {}...".format(current_agent.name, reply["content"][:60]))

        return self.messages


# --- AutoGen 测试 ---
print("\n--- AutoGen 核心测试 ---")

assistant = AssistantAgent(
    "AI_Assistant",
    system_message="你是一个有帮助的 AI 助手。当任务完成时回复 TERMINATE。"
)
user_proxy = UserProxyAgent("User", human_input_mode="NEVER")

chat = GroupChat([user_proxy, assistant], max_round=6)
chat.run("请帮我分析 Python 语言的优势。")

# ============================================================
# 五、CrewAI 深入
# ============================================================

print("\n" + "=" * 60)
print("五、CrewAI 深入")
print("=" * 60)

print("""
CrewAI 核心概念:
- Crew: 团队 (管理多个 Agent)
- Agent: 角色化的 Agent
- Task: 任务
- Process: 执行流程 (sequential/hierarchical)
- Tool: 工具

工作模式:
Crew
├─ Agent1 (Researcher) → Task1
├─ Agent2 (Writer) → Task2
└─ Agent3 (Reviewer) → Task3

Process: sequential (依次执行) 或 hierarchical (管理者调度)
""")


class CrewAgent(object):
    """CrewAI 风格的 Agent"""

    def __init__(self, role, goal, backstory="", tools=None, llm=None):
        self.role = role
        self.goal = goal
        self.backstory = backstory
        self.tools = tools or []
        self.llm = llm or LLMInterface()
        self.results = []

    def execute_task(self, task, context=None):
        """执行任务"""
        prompt = "你是{}, 你的目标是: {}\n".format(self.role, self.goal)
        if self.backstory:
            prompt += "背景: {}\n".format(self.backstory)
        if context:
            prompt += "上下文: {}\n".format(context)
        prompt += "\n任务: {}\n".format(task.description)
        prompt += "请完成任务并输出结果:"

        result = self.llm.invoke(prompt)
        self.results.append({"task": task.name, "result": result})
        return result

    def __repr__(self):
        return "CrewAgent(role={})".format(self.role)


class CrewTask(object):
    """CrewAI 任务"""

    def __init__(self, description, agent, expected_output=None, name=None):
        self.description = description
        self.agent = agent
        self.expected_output = expected_output or "文本结果"
        self.name = name or description[:20]
        self.result = None

    def execute(self, context=None):
        """执行任务"""
        print(" [Task: {}] 分配给 {} →".format(self.name, self.agent.role))
        result = self.agent.execute_task(self, context)
        self.result = result
        return result


class Crew(object):
    """CrewAI 团队"""

    def __init__(self, agents, tasks, process="sequential"):
        self.agents = agents
        self.tasks = tasks
        self.process = process # sequential, hierarchical
        self.results = []

    def kickoff(self, inputs=None):
        """启动团队"""
        print("\n=== Crew 启动 (process={}) ===".format(self.process))
        print("Agent 数量: {}".format(len(self.agents)))
        print("Task 数量: {}".format(len(self.tasks)))

        if self.process == "sequential":
            return self._run_sequential(inputs)
        elif self.process == "hierarchical":
            return self._run_hierarchical(inputs)
        else:
            raise ValueError("未知 process: {}".format(self.process))

    def _run_sequential(self, inputs):
        """顺序执行"""
        context = inputs.get("context", "") if inputs else ""
        results = []

        for i, task in enumerate(self.tasks):
            print("\n--- 步骤 {} ---".format(i + 1))
            result = task.execute(context)
            results.append({"task": task.name, "agent": task.agent.role, "result": result[:60]})
            # 将结果作为下一个任务的上下文
            context = result

        self.results = results
        return {
            "status": "completed",
            "final_result": results[-1]["result"] if results else "",
            "all_results": results
        }

    def _run_hierarchical(self, inputs):
        """层级执行 (简化)"""
        # Manager 分配任务
        manager = self.agents[0]
        workers = self.agents[1:]

        results = []
        for task in self.tasks:
            # Manager 分配
            worker = workers[i % len(workers)] if workers else manager
            task.agent = worker
            result = task.execute()
            results.append({"task": task.name, "agent": worker.role, "result": result[:60]})

        return {
            "status": "completed",
            "all_results": results
        }


# --- CrewAI 测试 ---
print("\n--- CrewAI 核心测试 ---")

researcher = CrewAgent(
    "研究员",
    "收集和分析信息",
    "擅长快速找到关键信息"
)
writer = CrewAgent(
    "作者",
    "撰写高质量内容",
    "有丰富的写作经验"
)
reviewer = CrewAgent(
    "审核者",
    "确保内容质量",
    "严格的质量标准"
)

task1 = CrewTask("研究 AI Agent 技术的现状和发展趋势", researcher, name="研究")
task2 = CrewTask("基于研究结果撰写一份技术报告", writer, name="撰写")
task3 = CrewTask("审核报告的质量和准确性", reviewer, name="审核")

crew = Crew(agents=[researcher, writer, reviewer],
    tasks=[task1, task2, task3],
    process="sequential")

result = crew.kickoff({"context": "AI Agent 领域"})
print("\n最终结果:", result["final_result"][:60])
print("\n所有结果:")
for r in result["all_results"]:
    print(" {}: {} → {}...".format(r["task"], r["agent"], r["result"]))


# ============================================================
# 六、LangGraph 深入
# ============================================================

print("\n" + "=" * 60)
print("六、LangGraph 深入")
print("=" * 60)

print("""
LangGraph 核心概念:
- State: 状态 (贯穿整个图)
- Node: 节点 (处理函数)
- Edge: 边 (节点间连接)
- Conditional Edge: 条件边 (根据状态选择下一节点)
- Graph: 有向图 (StateGraph)

示意图:
START → plan → execute → reflect → should_continue?
├─ yes → plan
└─ no → END
""")


class State(object):
    """LangGraph 状态"""

    def __init__(self, **kwargs):
        self._data = kwargs

    def get(self, key, default=None):
        return self._data.get(key, default)

    def set(self, key, value):
        self._data[key] = value
        return self

    def update(self, **kwargs):
        self._data.update(kwargs)
        return self

    def to_dict(self):
        return dict(self._data)

    def __repr__(self):
        return "State({})".format(self._data)


class StateGraph(object):
    """LangGraph 风格的状态图"""

    def __init__(self, state_class=State):
        self.state_class = state_class
        self.nodes = {} # {name: func}
        self.edges = [] # [(from, to, condition_func)]
        self.entry_point = None
        self.exit_points = set()

    def add_node(self, name, func):
        """添加节点"""
        self.nodes[name] = func
        return self

    def add_edge(self, from_node, to_node):
        """添加边 (无条件)"""
        self.edges.append((from_node, to_node, None))
        return self

    def add_conditional_edge(self, from_node, condition_func, mapping):
        """添加条件边
condition_func: state → key
mapping: {key: node_name}
"""
        self.edges.append((from_node, mapping, condition_func))
        return self

    def set_entry_point(self, name):
        """设置入口"""
        self.entry_point = name
        return self

    def add_exit_point(self, name):
        """添加出口"""
        self.exit_points.add(name)
        return self

    def compile(self):
        """编译图"""
        # 验证
        if not self.entry_point:
            raise ValueError("未设置入口节点")
        return CompiledGraph(self)


class CompiledGraph(object):
    """编译后的图"""

    def __init__(self, graph):
        self.graph = graph
        self._build_adjacency()

    def _build_adjacency(self):
        """构建邻接表"""
        self.adjacency = defaultdict(list)
        for from_node, to_node, condition in self.graph.edges:
            if condition is None and isinstance(to_node, str):
                # 无条件边
                self.adjacency[from_node].append(("always", to_node, None))
            elif callable(condition):
                # 条件边
                self.adjacency[from_node].append(("conditional", to_node, condition))

    def invoke(self, initial_state):
        """执行图"""
        state = initial_state
        current = self.graph.entry_point
        visited = []
        max_steps = 20

        print("\n[LangGraph] 开始执行")
        print("[LangGraph] 入口: {}".format(current))
        print("[LangGraph] 初始状态: {}".format(state.to_dict()))

        for step in range(max_steps):
            if current in self.graph.exit_points:
                print("[LangGraph] 到达出口: {}".format(current))
                break

            if current not in self.graph.nodes:
                print("[LangGraph] 节点 {} 不存在".format(current))
                break

            # 执行节点
            print("\n[LangGraph] 执行节点: {}".format(current))
            func = self.graph.nodes[current]
            state = func(state)
            visited.append(current)
            print("[LangGraph] 状态更新: {}".format(state.to_dict()))

            # 选择下一节点
            next_node = self._get_next(current, state)
            if next_node is None:
                print("[LangGraph] 无下一节点")
                break
            current = next_node

        return {
            "final_state": state.to_dict(),
            "visited_nodes": visited
        }

    def _get_next(self, current, state):
        """获取下一节点"""
        transitions = self.adjacency.get(current, [])

        for kind, target, condition in transitions:
            if kind == "always":
                return target
            elif kind == "conditional" and callable(condition):
                key = condition(state)
                if isinstance(target, dict):
                    return target.get(key)
                return target

        return None


# --- LangGraph 测试 ---
print("\n--- LangGraph 核心测试 ---")

# 定义节点函数
def plan_node(state):
    """规划节点"""
    state.set("plan", ["step1", "step2", "step3"])
    state.set("step_index", 0)
    return state

def execute_node(state):
    """执行节点"""
    idx = state.get("step_index", 0)
    plan = state.get("plan", [])
    if idx < len(plan):
        results = state.get("results", [])
        results.append("完成: {}".format(plan[idx]))
        state.set("results", results)
        state.set("step_index", idx + 1)
    return state

def reflect_node(state):
    """反思节点"""
    results = state.get("results", [])
    state.set("reflection", "已完成 {} 步".format(len(results)))
    return state

def should_continue(state):
    """条件判断"""
    idx = state.get("step_index", 0)
    plan = state.get("plan", [])
    if idx < len(plan):
        return "continue"
    return "stop"

# 构建图
graph = StateGraph(State)
graph.add_node("plan", plan_node)
graph.add_node("execute", execute_node)
graph.add_node("reflect", reflect_node)

graph.set_entry_point("plan")
graph.add_edge("plan", "execute")
graph.add_edge("execute", "reflect")
graph.add_conditional_edge("reflect", should_continue, {
    "continue": "execute",
    "stop": "END"
})
graph.add_exit_point("END")

# 编译并执行
compiled = graph.compile()
result = compiled.invoke(State(input="完成任务"))

print("\n[LangGraph] 最终结果:")
print(" 访问节点: {}".format(result["visited_nodes"]))
print(" 最终状态: {}".format(result["final_state"]))


# ============================================================
# 七、框架选型决策
# ============================================================

print("\n" + "=" * 60)
print("七、框架选型决策")
print("=" * 60)

print("""
框架选型决策树:

开始
│
├─ 需要 RAG?
│ ├─ 是 → LlamaIndex (RAG 生态最强)
│ │ 或 LangChain + Chroma (通用)
│ └─ 否 ↓
│
├─ 需要 Agent?
│ ├─ 单 Agent → LangChain Agent
│ ├─ 多 Agent 对话 → AutoGen
│ ├─ 角色分工团队 → CrewAI
│ └─ 复杂状态流程 → LangGraph
│
├─ 需要简单链式调用?
│ └─ LangChain (最简单)
│
├─ 需要高性能/自定义?
│ └─ 自定义框架
│
└─ 微软技术栈?
└─ Semantic Kernel

具体场景推荐:
┌──────────────────────┬──────────────┬──────────────────────┐
│ 场景 │ 推荐框架 │ 原因 │
├──────────────────────┼──────────────┼──────────────────────┤
│ 简单 Q&A │ LangChain │ 上手快，文档丰富 │
│ 复杂 RAG │ LlamaIndex │ RAG 生态最强 │
│ 多 Agent 协作 │ CrewAI │ 角色分工直观 │
│ Agent 对话 │ AutoGen │ 对话模式自然 │
│ 复杂流程控制 │ LangGraph │ 状态机，条件分支 │
│ 搜索引擎应用 │ Haystack │ Pipeline 设计 │
│ 企业级集成 │ Semantic K. │ 微软生态 │
│ 高性能生产环境 │ 自定义 │ 最灵活可控 │
└──────────────────────┴──────────────┴──────────────────────┘
""")


# ============================================================
# 八、自定义框架构建
# ============================================================

print("=" * 60)
print("八、自定义框架构建")
print("=" * 60)

print("""
自定义框架优势:
- 完全可控: 核心逻辑自己掌握
- 性能优化: 针对场景优化
- 依赖最少: 减少第三方依赖
- 灵活扩展: 易于定制

核心组件:
1. LLM 客户端: 统一模型调用接口
2. Prompt 管理: 模板和版本管理
3. Memory: 对话记忆
4. Chain/Flow: 执行流程
5. Tool: 工具调用
6. Retriever: 检索
""")


class CustomLLMClient(object):
    """自定义 LLM 客户端"""

    def __init__(self, config=None):
        self.config = config or {}
        self.providers = {} # {name: {invoke: func, ...}}
        self.default_provider = None
        self.call_count = 0
        self.total_tokens = 0
        self.cache = {}

    def register_provider(self, name, invoke_func, cost_per_1k=0):
        """注册模型提供者"""
        self.providers[name] = {
            "invoke": invoke_func,
            "cost_per_1k": cost_per_1k
        }
        if not self.default_provider:
            self.default_provider = name

    def invoke(self, prompt, provider=None, use_cache=True, **kwargs):
        """调用 LLM"""
        provider = provider or self.default_provider

        # 缓存检查
        cache_key = hashlib.md5(
            (prompt + str(kwargs)).encode()
        ).hexdigest()
        if use_cache and cache_key in self.cache:
            return self.cache[cache_key]

        if provider not in self.providers:
            raise ValueError("未知的 provider: " + str(provider))

        self.call_count += 1
        result = self.providers[provider]["invoke"](prompt, **kwargs)

        # 估算 token
        tokens = len(prompt) // 4 + len(result) // 4
        self.total_tokens += tokens

        # 缓存
        if use_cache:
            self.cache[cache_key] = result

        return result

    def get_stats(self):
        return {
            "total_calls": self.call_count,
            "total_tokens": self.total_tokens,
            "cache_size": len(self.cache)
        }


class CustomChainBuilder(object):
    """链式构建器"""

    def __init__(self, llm_client):
        self.llm = llm_client
        self.steps = []

    def add_prompt(self, template, **fixed_vars):
        """添加 Prompt 步骤"""
        self.steps.append(("prompt", template, fixed_vars))
        return self

    def add_llm(self):
        """添加 LLM 调用步骤"""
        self.steps.append(("llm",))
        return self

    def add_parser(self, parser_func):
        """添加解析步骤"""
        self.steps.append(("parser", parser_func))
        return self

    def add_transform(self, transform_func):
        """添加变换步骤"""
        self.steps.append(("transform", transform_func))
        return self

    def add_condition(self, condition_func, true_chain, false_chain):
        """添加条件分支"""
        self.steps.append(("condition", condition_func, true_chain, false_chain))
        return self

    def build(self):
        """构建执行链"""
        steps = list(self.steps)
        llm = self.llm

        def execute(input_data):
            data = input_data
            for step in steps:
                if step[0] == "prompt":
                    template, fixed = step[1], step[2]
                    data = template.format(**{**fixed, **data} if isinstance(data, dict) else {"input": data})
                elif step[0] == "llm":
                    data = llm.invoke(data if isinstance(data, str) else str(data))
                elif step[0] == "parser":
                    data = step[1](data)
                elif step[0] == "transform":
                    data = step[1](data)
                elif step[0] == "condition":
                    cond_result = step[1](data)
                    chain = step[2] if cond_result else step[3]
                    data = chain.execute(data) if chain else data
            return data

        # 创建可执行对象
        executor = type("ChainExecutor", (), {"execute": execute, "steps": steps})
        return executor


# 测试自定义框架
client = CustomLLMClient()

# 注册模拟 provider
client.register_provider("mock", lambda prompt, **kw: "回复: " + prompt[:30])

builder = CustomChainBuilder(client)
chain = builder.add_prompt("分析以下内容: {input}\n分析:")
chain = builder.add_llm()
chain = builder.add_parser(lambda x: {"parsed": x})
chain = builder.add_transform(lambda x: x["parsed"].upper())
chain = chain.build()

result = chain.execute({"input": "Python 语言"})
print("\n自定义链结果:", result[:60])
print("LLM 统计:", client.get_stats())


# ============================================================
# 九、性能优化与调试
# ============================================================

print("\n" + "=" * 60)
print("九、性能优化与调试")
print("=" * 60)

print("""
性能优化策略:

1. 批处理 (Batching)
- 合并多个请求为批量调用
- 减少 API 调用次数

2. 缓存 (Caching)
- 精确缓存: 相同 Prompt 直接返回
- 语义缓存: 语义相似的复用

3. 并行 (Parallelism)
- 多个独立步骤并行执行
- 异步 IO 减少等待

4. 流式 (Streaming)
- 逐 token 返回，提升体验
- 减少首 token 延迟

5. 模型选择
- 简单任务用小模型
- 复杂任务用大模型
- 路由策略

6. Token 优化
- 精简 Prompt
- 压缩上下文
- 限制输出长度

调试技巧:
- 全链路日志 (trace_id 贯穿)
- 每步中间结果记录
- LLM 输出格式验证
- 超时和重试配置
""")


class PerformanceOptimizer(object):
    """性能优化器"""

    def __init__(self):
        self.batch_queue = []
        self.batch_size = 5
        self.batch_timeout = 0.1

    def add_to_batch(self, request):
        """加入批量队列"""
        self.batch_queue.append(request)
        if len(self.batch_queue) >= self.batch_size:
            return self._process_batch()
        return None

    def _process_batch(self):
        """处理批量"""
        batch = list(self.batch_queue)
        self.batch_queue = []
        # 模拟批量处理
        results = []
        for req in batch:
            results.append("batch_result: " + str(req)[:20])
        return results

    @staticmethod
    def parallel_execute(tasks, max_workers=4):
        """并行执行 (简化模拟)"""
        results = []
        for task in tasks:
            # 模拟并行
            result = task() if callable(task) else task
            results.append(result)
        return results

    @staticmethod
    def estimate_tokens(text):
        """估算 Token 数"""
        # 简化: 中文约 1 字 = 1-2 token，英文约 4 字符 = 1 token
        chinese_chars = len(re.findall(r'[\u4e00-\u9fff]', text))
        other_chars = len(text) - chinese_chars
        return int(chinese_chars * 1.5 + other_chars / 4)


# 测试性能优化
optimizer = PerformanceOptimizer()

# 批处理
print("\n--- 批处理测试 ---")
for i in range(7):
    result = optimizer.add_to_batch("request_{}".format(i))
    if result:
        print(" 批量结果: {}".format(result))

# Token 估算
print("\n--- Token 估算 ---")
texts = ["Python 是一种编程语言", "This is an English sentence.", "混合中英文 text 测试 text"]
for text in texts:
    tokens = PerformanceOptimizer.estimate_tokens(text)
    print(" '{}' → ~{} tokens".format(text[:30], tokens))
# ============================================================
# 十、最佳实践总结
# ============================================================

print("\n" + "=" * 60)
print("十、最佳实践总结")
print("=" * 60)

print("""
框架使用原则:

  1. 按需选择
     - 不要为了用框架而用框架
     - 简单需求可以自定义实现
     - 复杂场景选专业框架

  2. 抽象适度
     - 过度抽象 = 增加复杂度
     - 直接 API 调用往往最简单
     - 框架应减少而非增加复杂度

  3. 可维护性
     - 框架代码也需要测试
     - 版本锁定避免 breaking changes
     - 保持升级路径

  4. 性能意识
     - 框架可能引入额外开销
     - 关键路径考虑直接调用
     - 监控框架层延迟

  5. 生态利用
     - 利用框架社区组件
     - 避免重复造轮子
     - 但要理解内部原理

框架对比总结:
  ┌──────────────┬────────────────┬────────────────┬────────────────┐
  │ 维度          │ LangChain       │ LlamaIndex      │ AutoGen/CrewAI │
  ├──────────────┼────────────────┼────────────────┼────────────────┤
  │ 适合          │ 通用 LLM 应用    │ RAG/搜索应用     │ 多 Agent 系统   │
  │ 优势          │ 生态最丰富       │ RAG 最专业       │ 多 Agent 最强   │
  │ 劣势          │ 过度抽象        │ 非 RAG 场景弱    │ 灵活性受限     │
  │ 上手          │ 中等             │ 中等             │ 简单           │
  │ 生产          │ 需要封装         │ 较好             │ 需要          │
  │ 推荐          │ 入门首选         │ RAG 首选         │ Agent 首选     │
  └──────────────┴────────────────┴────────────────┴────────────────┘

学习路线:
  入门: LangChain 基础 → Chain/Prompt/Memory
  进阶: LlamaIndex RAG → AutoGen 多 Agent
  应用: LangGraph 复杂流程 → CrewAI 团队
  高级: 自定义框架 → 性能优化 → 生产化

推荐资源:
  LangChain:  https://python.langchain.com/
  LangGraph:  https://langchain-ai.github.io/langgraph/
  LlamaIndex: https://docs.llamaindex.ai/
  AutoGen:    https://microsoft.github.io/autogen/
  CrewAI:     https://docs.crewai.com/
  Haystack:   https://haystack.deepset.ai/
  Semantic Kernel: https://learn.microsoft.com/semantic-kernel/
""")

print("=" * 60)
print("AI 开发框架深入指南 - 全部内容执行完毕！")
print("=" * 60)
