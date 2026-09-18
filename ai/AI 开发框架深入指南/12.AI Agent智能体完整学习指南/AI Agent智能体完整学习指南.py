# -*- coding: utf-8 -*-
"""
AI Agent 智能体完整学习指南
从 ReAct 到 Multi-Agent 的全链路实现

对应总纲(0.py) 二十(C2): AI Agent 智能体

目录:
一、Agent 概述与架构
二、ReAct 模式 (Reasoning + Acting)
三、Function Calling 机制
四、Planning 与任务分解
五、Memory 记忆系统
六、Tool Use 工具调用
七、Multi-Agent 多智能体协作
八、Agent 评估与调试
九、生产化实践
十、框架对比与选型
十一、最佳实践总结

兼容性说明:
- 目标 Python 版本: 3.6.8
- 使用纯 Python 实现核心算法，无第三方依赖
- 实际使用: pip install langchain langgraph autogen crewai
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
# 一、Agent 概述与架构
# ============================================================

print("=" * 60)
print("一、Agent 概述与架构")
print("=" * 60)

print("""
1. 什么是 AI Agent?

AI Agent = LLM + Planning + Memory + Tools

┌─────────────────────────────────────────────────┐
│ AI Agent │
│ ┌───────────┐ ┌──────────┐ ┌───────────┐ │
│ │ Planning │ │ Memory │ │ Tools │ │
│ │ 任务规划 │ │ 记忆系统 │ │ 工具调用 │ │
│ └─────┬─────┘ └─────┬────┘ └─────┬─────┘ │
│ │ │ │ │
│ └───────────────┼──────────────┘ │
│ │ │
│ ┌────┴────┐ │
│ │ LLM │ │
│ │ 大脑 │ │
│ └─────────┘ │
└─────────────────────────────────────────────────┘

2. Agent 核心能力:
- 感知 (Perception): 理解用户意图和环境
- 规划 (Planning): 分解任务，制定执行步骤
- 记忆 (Memory): 短期 + 长期记忆管理
- 行动 (Action): 调用工具执行操作
- 反思 (Reflection): 评估结果，调整策略

3. Agent vs Chatbot vs Copilot:

┌──────────┬──────────────┬──────────────┬──────────────┐
│ 特性 │ Chatbot │ Copilot │ Agent │
├──────────┼──────────────┼──────────────┼──────────────┤
│ 自主性 │ 低(被动响应) │ 中(辅助完成) │ 高(自主执行) │
│ 规划能力 │ 无 │ 有限 │ 多步规划 │
│ 工具使用 │ 无 │ 预设工具 │ 动态选择 │
│ 记忆 │ 对话级 │ 会话级 │ 长期记忆 │
│ 错误恢复 │ 无 │ 人工介入 │ 自我修正 │
│ 适用场景 │ 简单问答 │ 代码辅助 │ 复杂任务 │
└──────────┴──────────────┴──────────────┴──────────────┘

4. Agent 架构模式:

a) ReAct (Reasoning + Acting):
Thought → Action → Observation → Thought → ... → Answer

b) Plan-and-Execute:
Plan: [Step1, Step2, Step3, ...]
Execute: 逐步执行，每步可动态调整

c) Reflexion:
Action → Evaluate → Reflect → Improve → Retry

d) LATS (Language Agent Tree Search):
生成多个候选 → 评估 → 选择最优 → 前进
""")

# ============================================================
# 二、ReAct 模式 (Reasoning + Acting)
# ============================================================

print("=" * 60)
print("二、ReAct 模式 (Reasoning + Acting)")
print("=" * 60)

print("""
ReAct 模式: 交替进行推理(Thought)和行动(Action)
Thought → Action → Observation → Thought → ... → Final Answer

核心循环:
1. Thought: 推理当前状态，决定下一步
2. Action: 选择并调用工具
3. Observation: 观察工具返回结果
4. 重复直到得出最终答案
""")


# --- 工具定义 ---
class Tool(object):
    """工具基类"""
    __metaclass__ = ABCMeta

    def __init__(self, name, description):
        self.name = name
        self.description = description

    @abstractmethod
    def run(self, input_text):
        """执行工具"""
        pass

    def __repr__(self):
        return "Tool(name={}, desc={})".format(self.name, self.description)


class CalculatorTool(Tool):
    """计算器工具"""

    def __init__(self):
        super(CalculatorTool, self).__init__(
            "calculator",
            "数学计算工具，输入数学表达式返回结果。例如: '3 + 5 * 2'"
        )

    def run(self, input_text):
        try:
            expr = input_text.strip()
            # 安全的 eval
            allowed = set('0123456789+-*/.() ')
            if not all(c in allowed for c in expr):
                return "错误: 表达式包含不允许的字符"
            result = eval(expr)
            return "计算结果: {} = {}".format(expr, result)
        except Exception as e:
            return "计算错误: {}".format(str(e))


class SearchTool(Tool):
    """模拟搜索工具"""

    def __init__(self):
        self._knowledge = {
            "python": "Python是一种高级编程语言，由Guido van Rossum创建。支持面向对象、函数式编程。",
            "fastapi": "FastAPI是一个现代、快速的Web框架，基于Python 3.7+，使用Starlette和Pydantic。",
            "langchain": "LangChain是一个用于开发LLM应用的开源框架，支持链式调用、Agent、记忆等。",
            "agent": "AI Agent是能够自主感知、规划、行动的智能体，核心是LLM+工具+记忆。",
        }

        super(SearchTool, self).__init__(
            "search",
            "知识搜索工具，输入关键词返回相关知识。例如: 'python' 或 'fastapi'"
        )

    def run(self, input_text):
        query = input_text.strip().lower()
        results = []
        for key, value in self._knowledge.items():
            if key in query or query in key:
                results.append(value)
        if results:
            return "搜索结果: " + " | ".join(results)
        return "未找到与 '{}' 相关的信息".format(input_text)


class TimeTool(Tool):
    """时间工具"""

    def __init__(self):
        super(TimeTool, self).__init__(
            "time",
            "获取当前时间。输入 'now' 获取当前时间。"
        )

    def run(self, input_text):
        now = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime())
        return "当前时间: {}".format(now)


# --- ReAct Agent 实现 ---
class ReActAgent(object):
    """ReAct 模式 Agent"""

    def __init__(self, tools, max_iterations=10):
        self.tools = {tool.name: tool for tool in tools}
        self.max_iterations = max_iterations
        self.history = []

    def _build_tool_descriptions(self):
        """构建工具描述"""
        descs = []
        for name, tool in self.tools.items():
            descs.append("- {}: {}".format(name, tool.description))
        return "\n".join(descs)

    def _simulate_llm(self, query, observations):
        """模拟 LLM 推理 (实际使用时替换为真实 LLM 调用)"""

        if not observations:
            # 第一步：分析问题
            if "计算" in query or any(c in query for c in '+-*/'):
                return {
                    "thought": "用户需要数学计算，我应该使用 calculator 工具",
                    "action": "calculator",
                    "action_input": query.replace("计算", "").strip(),
                    "is_final": False
                }
            elif "时间" in query or "几点" in query:
                return {
                    "thought": "用户询问时间，我应该使用 time 工具",
                    "action": "time",
                    "action_input": "now",
                    "is_final": False
                }
            elif any(kw in query for kw in ["什么是", "解释", "介绍"]):
                keyword = query.replace("什么是", "").replace("解释", "").replace("介绍一下", "").strip()
                return {
                    "thought": "用户需要信息查询，我应该使用 search 工具搜索 '{}'".format(keyword),
                    "action": "search",
                    "action_input": keyword,
                    "is_final": False
                }
            else:
                return {
                    "thought": "我应该先搜索相关信息",
                    "action": "search",
                    "action_input": query,
                    "is_final": False
                }

        # 有观察结果后，决定是否继续
        last_obs = observations[-1]

        # 如果已有足够信息，给出最终答案
        if len(observations) >= 1:
            collected_info = " ".join(observations)
            return {
                "thought": "已获取信息: {}. 现在可以给出最终答案".format(last_obs[:50]),
                "action": None,
                "action_input": None,
                "is_final": True,
                "answer": "根据查询结果: {}。总结: {}".format(
                    last_obs, self._summarize(query, observations))
            }

        return {
            "thought": "继续处理",
            "action": None,
            "is_final": True,
            "answer": "无法完成任务"
        }

    def _summarize(self, query, observations):
        """简单摘要"""
        info = " ".join(observations)
        return "关于 '{}': {}".format(query, info[:200])

    def run(self, query):
        """执行 ReAct 循环"""
        print("\n{'='*40}")
        print("Agent 任务: {}".format(query))
        print("=" * 40)

        observations = []

        for i in range(self.max_iterations):
            print("\n--- 迭代 {} ---".format(i + 1))

            # Step 1: Thought (推理)
            step = self._simulate_llm(query, observations)
            thought = step.get("thought", "")
            print("Thought: {}".format(thought))

            # 记录历史
            self.history.append({
                "iteration": i + 1,
                "thought": thought,
                "action": step.get("action"),
                "action_input": step.get("action_input")
            })

            # 检查是否完成
            if step.get("is_final"):
                answer = step.get("answer", "")
                print("\nFinal Answer: {}".format(answer))
                return answer

            # Step 2: Action (行动)
            action_name = step.get("action")
            action_input = step.get("action_input", "")

            if action_name and action_name in self.tools:
                print("Action: {}({})".format(action_name, action_input))
                tool = self.tools[action_name]

                # Step 3: Observation (观察)
                observation = tool.run(action_input)
                print("Observation: {}".format(observation))
                observations.append(observation)
            else:
                print("Action: 无可用工具或已完成")
                break

        return "达到最大迭代次数"


# 测试 ReAct Agent
tools = [CalculatorTool(), SearchTool(), TimeTool()]
agent = ReActAgent(tools, max_iterations=5)

# 测试 1: 计算
agent.run("计算 3 + 5 * 2")

# 测试 2: 搜索
agent.run("什么是 langchain")

# 测试 3: 时间
agent.run("现在几点了")


# ============================================================
# 三、Function Calling 机制
# ============================================================

print("\n" + "=" * 60)
print("三、Function Calling 机制")
print("=" * 60)

print("""
Function Calling: LLM 根据用户意图选择并调用预定义函数

流程:
用户消息 → LLM 分析意图 → 选择函数 + 生成参数 → 执行函数 → 结果回传 LLM → 最终回复
""")


class FunctionRegistry(object):
    """函数注册中心"""

    def __init__(self):
        self._functions = {}

    def register(self, name, func, description, parameters):
        """注册函数"""
        self._functions[name] = {
            "func": func,
            "schema": {
                "name": name,
                "description": description,
                "parameters": parameters
            }
        }

    def get_schemas(self):
        """获取所有函数的 schema (用于传给 LLM)"""
        return [f["schema"] for f in self._functions.values()]

    def call(self, name, **kwargs):
        """调用函数"""
        if name not in self._functions:
            return {"error": "函数 '{}' 未注册".format(name)}
        try:
            result = self._functions[name]["func"](**kwargs)
            return {"result": result}
        except Exception as e:
            return {"error": str(e)}


class FunctionCallingAgent(object):
    """Function Calling Agent"""

    def __init__(self, registry):
        self.registry = registry

    def _simulate_intent_detection(self, query):
        """模拟 LLM 的意图检测 (实际使用 GPT/Claude API)"""
        query_lower = query.lower()

        schemas = self.registry.get_schemas()

        # 简单的意图匹配
        if "天气" in query or "weather" in query_lower:
            # 提取城市
            city = "北京"
            for c in ["上海", "广州", "深圳", "杭州", "成都"]:
                if c in query:
                    city = c
                    break
            return {
                "function": "get_weather",
                "arguments": {"city": city}
            }
        elif "汇率" in query or "exchange" in query_lower:
            return {
                "function": "get_exchange_rate",
                "arguments": {"from_currency": "USD", "to_currency": "CNY"}
            }
        elif "翻译" in query or "translate" in query_lower:
            text = query.replace("翻译", "").replace("translate", "").strip()
            return {
                "function": "translate_text",
                "arguments": {"text": text, "target_lang": "en"}
            }
        else:
            return None

    def run(self, query):
        """执行 Function Calling"""
        print("\n用户: {}".format(query))

        # LLM 分析意图
        intent = self._simulate_intent_detection(query)

        if intent is None:
            print("Agent: 无法识别需要调用的函数")
            return None

        func_name = intent["function"]
        arguments = intent["arguments"]

        print("LLM 决策: 调用 {}({})".format(func_name, arguments))

        # 执行函数
        result = self.registry.call(func_name, **arguments)
        print("函数结果: {}".format(result))

        # LLM 整合结果
        if "result" in result:
            print("Agent: {}".format(result["result"]))
        else:
            print("Agent: 调用失败 - {}".format(result.get("error")))

        return result


# 定义函数
def get_weather(city):
    """获取天气 (模拟)"""
    weathers = {
        "北京": {"temp": 15, "condition": "晴", "humidity": 40},
        "上海": {"temp": 22, "condition": "多云", "humidity": 65},
        "广州": {"temp": 28, "condition": "雨", "humidity": 80},
    }
    w = weathers.get(city, {"temp": 20, "condition": "未知", "humidity": 50})
    return "{}当前天气: {}°C, {}, 湿度{}%".format(
        city, w["temp"], w["condition"], w["humidity"])


def get_exchange_rate(from_currency, to_currency):
    """获取汇率 (模拟)"""
    rates = {
        ("USD", "CNY"): 7.25,
        ("EUR", "CNY"): 7.85,
        ("CNY", "USD"): 0.138,
    }
    rate = rates.get((from_currency, to_currency), 6.0)
    return "1 {} = {} {}".format(from_currency, rate, to_currency)


def translate_text(text, target_lang):
    """翻译文本 (模拟)"""
    translations = {
        ("你好", "en"): "Hello",
        ("世界", "en"): "World",
        ("你好世界", "en"): "Hello World",
    }
    result = translations.get((text, target_lang), "[翻译: {} → {}]".format(text, target_lang))
    return result


# 注册和测试
registry = FunctionRegistry()
registry.register("get_weather", get_weather,
    "获取指定城市的天气信息",
    {"city": {"type": "string", "description": "城市名称"}})
registry.register("get_exchange_rate", get_exchange_rate,
    "获取货币汇率",
    {"from_currency": {"type": "string"},
        "to_currency": {"type": "string"}})
registry.register("translate_text", translate_text,
    "翻译文本",
    {"text": {"type": "string"},
        "target_lang": {"type": "string"}})

fc_agent = FunctionCallingAgent(registry)
fc_agent.run("北京天气怎么样？")
fc_agent.run("美元对人民币汇率")
fc_agent.run("翻译 你好世界")


# ============================================================
# 四、Planning 与任务分解
# ============================================================

print("\n" + "=" * 60)
print("四、Planning 与任务分解")
print("=" * 60)

print("""
Planning: 将复杂任务分解为可执行的子任务

策略:
1. Top-Down: 从总目标分解到具体步骤
2. Divide & Conquer: 分而治之
3. Chain: 链式分解 (A → B → C)
4. DAG: 有向无环图 (并行子任务)
""")


class Task(object):
    """任务节点"""

    def __init__(self, name, description="", dependencies=None):
        self.name = name
        self.description = description
        self.dependencies = dependencies or []
        self.status = "pending" # pending, running, done, failed
        self.result = None
        self.subtasks = []

    def add_subtask(self, subtask):
        self.subtasks.append(subtask)

    def is_ready(self):
        """检查依赖是否满足"""
        return all(dep.status == "done" for dep in self.dependencies)

    def __repr__(self):
        return "Task({})".format(self.name)


class Planner(object):
    """任务规划器"""

    def __init__(self):
        self.tasks = []

    def plan(self, goal):
        """根据目标生成计划"""
        # 模拟 LLM 生成计划
        print("目标: {}".format(goal))
        print("\n生成的计划:")

        # 示例: 构建 RAG 应用
        if "rag" in goal.lower() or "知识库" in goal:
            self.tasks = self._plan_rag(goal)
        elif "agent" in goal.lower() or "智能体" in goal:
            self.tasks = self._plan_agent(goal)
        else:
            self.tasks = self._plan_generic(goal)

        self._print_plan()
        return self.tasks

    def _plan_rag(self, goal):
        """RAG 项目计划"""
        # 创建任务
        t1 = Task("data_collect", "收集和清洗文档数据")
        t2 = Task("chunking", "文档分块处理", dependencies=[t1])
        t3 = Task("embedding", "向量化分块", dependencies=[t2])
        t4 = Task("indexing", "构建向量索引", dependencies=[t3])
        t5 = Task("retrieval", "实现检索逻辑", dependencies=[t4])
        t6 = Task("generation", "实现生成和引用", dependencies=[t5])
        t7 = Task("evaluation", "评估和优化", dependencies=[t6])
        t8 = Task("deploy", "部署上线", dependencies=[t7])
        return [t1, t2, t3, t4, t5, t6, t7, t8]

    def _plan_agent(self, goal):
        """Agent 项目计划"""
        t1 = Task("define_tools", "定义工具集")
        t2 = Task("build_memory", "构建记忆系统", dependencies=[t1])
        t3 = Task("implement_react", "实现 ReAct 循环", dependencies=[t1, t2])
        t4 = Task("add_planning", "添加任务规划能力", dependencies=[t3])
        t5 = Task("add_reflection", "添加反思机制", dependencies=[t4])
        t6 = Task("test_agent", "测试和调试", dependencies=[t5])
        return [t1, t2, t3, t4, t5, t6]

    def _plan_generic(self, goal):
        """通用计划"""
        t1 = Task("analyze", "分析需求")
        t2 = Task("design", "设计方案", dependencies=[t1])
        t3 = Task("implement", "实现功能", dependencies=[t2])
        t4 = Task("test", "测试验证", dependencies=[t3])
        t5 = Task("deploy", "部署发布", dependencies=[t4])
        return [t1, t2, t3, t4, t5]

    def _print_plan(self):
        for i, task in enumerate(self.tasks, 1):
            deps = [d.name for d in task.dependencies] if task.dependencies else []
            print(" {}. {} - {} (依赖: {})".format(
                i, task.name, task.description, deps if deps else "无"))

    def get_execution_order(self):
        """获取执行顺序 (拓扑排序)"""
        order = []
        remaining = list(self.tasks)

        while remaining:
            # 找到所有可执行的任务
            ready = [t for t in remaining if t.is_ready()]

            if not ready:
                # 没有就绪任务，可能有循环依赖
                print("警告: 检测到循环依赖!")
                break

            for task in ready:
                order.append(task)
                task.status = "done"
                remaining.remove(task)

        return order


# 测试规划器
planner = Planner()
planner.plan("构建一个 RAG 知识库系统")

print("\n执行顺序 (拓扑排序):")
order = planner.get_execution_order()
for i, task in enumerate(order, 1):
    print(" {}. {}".format(i, task.name))

# ============================================================
# 五、Memory 记忆系统
# ============================================================

print("\n" + "=" * 60)
print("五、Memory 记忆系统")
print("=" * 60)

print("""
Agent Memory 类型:

┌─────────────────────────────────────────────────┐
│ Memory Architecture │
│ │
│ ┌─────────┐ ┌──────────┐ ┌─────────────┐ │
│ │ Short │ │ Long-Term │ │ Episodic │ │
│ │ Term │ │ Memory │ │ Memory │ │
│ │ (对话历史)│ │ (知识库) │ │ (经验记录) │ │
│ └─────────┘ └──────────┘ └─────────────┘ │
│ │
│ ┌─────────────────────────────────────────┐ │
│ │ Semantic Memory │ │
│ │ (语义记忆: 概念、关系) │ │
│ └─────────────────────────────────────────┘ │
└─────────────────────────────────────────────────┘
""")


class ShortTermMemory(object):
    """短期记忆 - 对话历史"""

    def __init__(self, max_size=20):
        self.max_size = max_size
        self.messages = deque(maxlen=max_size)

    def add(self, role, content, metadata=None):
        """添加消息"""
        msg = {
            "role": role,
            "content": content,
            "timestamp": time.time(),
            "metadata": metadata or {}
        }
        self.messages.append(msg)

    def get_recent(self, n=5):
        """获取最近 n 条消息"""
        return list(self.messages)[-n:]

    def get_all(self):
        """获取所有消息"""
        return list(self.messages)

    def format_for_llm(self, max_tokens=2000):
        """格式化为 LLM 输入"""
        formatted = []
        total_chars = 0
        for msg in reversed(self.messages):
            text = "{}: {}".format(msg["role"], msg["content"])
            if total_chars + len(text) > max_tokens:
                break
            formatted.insert(0, text)
            total_chars += len(text)
        return "\n".join(formatted)

    def clear(self):
        """清空记忆"""
        self.messages.clear()


class LongTermMemory(object):
    """长期记忆 - 基于向量检索 (简化版)"""

    def __init__(self):
        self._memories = []
        self._id_counter = 0

    def store(self, content, metadata=None):
        """存储记忆"""
        mem_id = self._id_counter
        self._id_counter += 1
        memory = {
            "id": mem_id,
            "content": content,
            "metadata": metadata or {},
            "timestamp": time.time(),
            "access_count": 0
        }
        self._memories.append(memory)
        return mem_id

    def retrieve(self, query, top_k=3):
        """检索记忆 (简化: 关键词匹配)"""
        query_words = set(query.lower().split())
        scored = []
        for mem in self._memories:
            mem_words = set(mem["content"].lower().split())
            overlap = len(query_words & mem_words)
            if overlap > 0:
                # Jaccard 相似度
                score = overlap / len(query_words | mem_words)
                scored.append((score, mem))

        scored.sort(key=lambda x: x[0], reverse=True)

        # 更新访问计数
        for score, mem in scored[:top_k]:
            mem["access_count"] += 1

        return [mem for score, mem in scored[:top_k]]

    def forget(self, memory_id):
        """遗忘 (删除记忆)"""
        self._memories = [m for m in self._memories if m["id"] != memory_id]

    def get_all(self):
        """获取所有记忆"""
        return list(self._memories)


class EpisodicMemory(object):
    """情景记忆 - 经验记录"""

    def __init__(self):
        self._episodes = []

    def record_episode(self, task, actions, outcome, reflection=None):
        """记录一次完整的执行经历"""
        episode = {
            "task": task,
            "actions": actions,
            "outcome": outcome,
            "reflection": reflection,
            "timestamp": time.time()
        }
        self._episodes.append(episode)
        return episode

    def get_similar_episodes(self, task, top_k=3):
        """获取相似任务的过往经验"""
        task_words = set(task.lower().split())
        scored = []
        for ep in self._episodes:
            ep_words = set(ep["task"].lower().split())
            overlap = len(task_words & ep_words)
            if overlap > 0:
                scored.append((overlap, ep))

        scored.sort(key=lambda x: x[0], reverse=True)
        return [ep for _, ep in scored[:top_k]]

    def get_all_episodes(self):
        return list(self._episodes)


class AgentMemory(object):
    """Agent 完整记忆系统"""

    def __init__(self):
        self.short_term = ShortTermMemory(max_size=10)
        self.long_term = LongTermMemory()
        self.episodic = EpisodicMemory()

    def remember_interaction(self, role, content):
        """记录交互"""
        self.short_term.add(role, content)

    def learn(self, content, metadata=None):
        """学习新知识 (存入长期记忆)"""
        return self.long_term.store(content, metadata)

    def recall(self, query, top_k=3):
        """回忆相关知识"""
        return self.long_term.retrieve(query, top_k)

    def record_experience(self, task, actions, outcome, reflection=None):
        """记录执行经验"""
        return self.episodic.record_episode(task, actions, outcome, reflection)

    def get_context(self, query, max_tokens=1000):
        """获取用于 LLM 的上下文"""
        context_parts = []

        # 短期记忆
        recent = self.short_term.format_for_llm(max_tokens // 2)
        if recent:
            context_parts.append("[对话历史]\n" + recent)

        # 长期记忆检索
        recalled = self.recall(query, top_k=2)
        if recalled:
            recall_text = "\n".join(["- " + m["content"][:100] for m in recalled])
            context_parts.append("[相关知识]\n" + recall_text)

        # 过往经验
        similar = self.episodic.get_similar_episodes(query, top_k=1)
        if similar:
            ep = similar[0]
            context_parts.append("[过往经验]\n任务: {}\n结果: {}".format(
                ep["task"], ep["outcome"]))

        return "\n\n".join(context_parts)


# 测试记忆系统
print("\n--- 记忆系统测试 ---")
memory = AgentMemory()

# 记录交互
memory.remember_interaction("user", "Python 有哪些优势？")
memory.remember_interaction("assistant", "Python 简洁、生态丰富、跨平台...")
memory.remember_interaction("user", "如何用 Python 做 Web 开发？")

# 学习新知识
memory.learn("Python 的 GIL 限制了多线程性能，建议用 multiprocessing")
memory.learn("FastAPI 是现代 Python Web 框架，支持异步和自动文档")
memory.learn("LangChain 是 LLM 应用开发框架")

# 记录经验
memory.record_experience(
    "Python Web 开发",
    ["安装 FastAPI", "定义路由", "运行服务"],
    "成功",
    "FastAPI 开发效率高，文档自动化"
)

# 检索
print("\n上下文检索 (查询: 'FastAPI Web 开发'):")
context = memory.get_context("FastAPI Web 开发")
print(context)


# ============================================================
# 六、Tool Use 工具调用
# ============================================================

print("\n" + "=" * 60)
print("六、Tool Use 工具调用")
print("=" * 60)

print("""
Tool Use 核心流程:

1. Tool Selection: LLM 根据任务选择合适工具
2. Parameter Generation: LLM 生成调用参数
3. Tool Execution: 执行工具
4. Result Processing: 处理返回结果
5. Error Handling: 错误处理和重试
""")


class ToolManager(object):
    """工具管理器"""

    def __init__(self):
        self._tools = {}

    def register(self, name, func, description, parameters_schema=None):
        self._tools[name] = {
            "func": func,
            "description": description,
            "parameters": parameters_schema or {},
            "call_count": 0,
            "success_count": 0,
            "error_count": 0
        }

    def get_tool_info(self, name):
        return self._tools.get(name)

    def list_tools(self):
        return list(self._tools.keys())

    def call(self, name, **kwargs):
        """调用工具"""
        if name not in self._tools:
            return {"error": "工具 '{}' 不存在".format(name)}

        tool = self._tools[name]
        tool["call_count"] += 1

        try:
            result = tool["func"](**kwargs)
            tool["success_count"] += 1
            return {"result": result, "success": True}
        except Exception as e:
            tool["error_count"] += 1
            return {"error": str(e), "success": False}

    def get_stats(self):
        """获取工具调用统计"""
        stats = {}
        for name, tool in self._tools.items():
            stats[name] = {
                "calls": tool["call_count"],
                "successes": tool["success_count"],
                "errors": tool["error_count"],
                "success_rate": tool["success_count"] / max(tool["call_count"], 1)
            }
        return stats


# 定义工具函数
def read_file(filepath):
    """读取文件 (模拟)"""
    mock_files = {
        "/data/readme.txt": "这是一个示例项目\n版本: 1.0.0",
        "/data/config.json": '{"debug": true, "port": 8080}',
    }
    if filepath in mock_files:
        return mock_files[filepath]
    raise FileNotFoundError("文件不存在: {}".format(filepath))


def write_file(filepath, content):
    """写入文件 (模拟)"""
    return "已写入 {} 字节到 {}".format(len(content), filepath)


def execute_command(command):
    """执行命令 (模拟)"""
    if "echo" in command:
        return command.replace("echo", "").strip()
    elif "ls" in command:
        return "file1.txt\nfile2.txt\nconfig.json"
    elif "date" in command:
        return time.strftime("%Y-%m-%d %H:%M:%S")
    else:
        return "命令执行完成: {}".format(command)


def web_search(query):
    """网页搜索 (模拟)"""
    return "搜索 '{}' 的结果: 找到 5 条相关信息...".format(query)


def code_execution(code):
    """代码执行 (模拟)"""
    if "print" in code:
        return "输出: " + code.split('"')[1] if '"' in code else "执行成功"
    return "代码执行完成"


# 注册工具
tool_manager = ToolManager()
tool_manager.register("read_file", read_file,
    "读取文件内容",
    {"filepath": {"type": "string"}})
tool_manager.register("write_file", write_file,
    "写入文件",
    {"filepath": {"type": "string"},
        "content": {"type": "string"}})
tool_manager.register("execute_command", execute_command,
    "执行系统命令",
    {"command": {"type": "string"}})
tool_manager.register("web_search", web_search,
    "搜索网页",
    {"query": {"type": "string"}})
tool_manager.register("code_execution", code_execution,
    "执行代码",
    {"code": {"type": "string"}})

# 测试工具调用
print("\n工具列表:", tool_manager.list_tools())

print("\n--- 工具调用测试 ---")
print(tool_manager.call("read_file", filepath="/data/readme.txt"))
print(tool_manager.call("web_search", query="Python Agent"))
print(tool_manager.call("execute_command", command="ls -la"))
print(tool_manager.call("read_file", filepath="/nonexistent.txt"))

print("\n--- 工具调用统计 ---")
for name, stat in tool_manager.get_stats().items():
    print(" {}: 调用{}次, 成功{}次, 成功率{:.0%}".format(
        name, stat["calls"], stat["successes"], stat["success_rate"]))


# ============================================================
# 七、Multi-Agent 多智能体协作
# ============================================================

print("\n" + "=" * 60)
print("七、Multi-Agent 多智能体协作")
print("=" * 60)

print("""
Multi-Agent 模式:

1. 串行 (Sequential): Agent1 → Agent2 → Agent3
2. 并行 (Parallel): 多个 Agent 同时工作
3. 层级 (Hierarchical): Manager Agent 调度 Worker Agents
4. 对话 (Conversational): Agents 之间对话讨论
5. 竞争 (Competitive): 多个 Agent 竞争最优方案

┌──────────────────────────────────────────────────┐
│ Multi-Agent Patterns │
│ │
│ Sequential: A ──→ B ──→ C ──→ Result │
│ │
│ Parallel: A ──┐ │
│ B ──┼──→ Merge ──→ Result │
│ C ──┘ │
│ │
│ Hierarchical: Manager │
│ ├─→ Worker1 │
│ ├─→ Worker2 │
│ └─→ Worker3 │
└──────────────────────────────────────────────────┘
""")


class BaseAgent(object):
    """Agent 基类"""

    def __init__(self, name, role):
        self.name = name
        self.role = role
        self.memory = ShortTermMemory(max_size=5)

    def process(self, input_data):
        """处理输入 (子类实现)"""
        raise NotImplementedError

    def __repr__(self):
        return "{}({})".format(self.name, self.role)


class ResearcherAgent(BaseAgent):
    """研究员 Agent"""

    def __init__(self):
        super(ResearcherAgent, self).__init__("Researcher", "信息搜集")

    def process(self, input_data):
        # 模拟搜索和分析
        topic = input_data.get("topic", "")
        findings = [
            "{} 的核心概念是模块化设计".format(topic),
            "{} 在工业界有广泛应用".format(topic),
            "{} 的主要优势是可扩展性".format(topic),
        ]
        self.memory.add("assistant", "研究完成: 发现 {} 条信息".format(len(findings)))
        return {
            "agent": self.name,
            "findings": findings,
            "summary": "关于 {} 的研究发现 {} 个要点".format(topic, len(findings))
        }


class WriterAgent(BaseAgent):
    """撰写者 Agent"""

    def __init__(self):
        super(WriterAgent, self).__init__("Writer", "内容撰写")

    def process(self, input_data):
        findings = input_data.get("findings", [])
        # 模拟撰写
        article = "# 研究报告\n\n"
        for i, f in enumerate(findings, 1):
            article += "## 要点 {}\n{}\n\n".format(i, f)
        article += "\n总结: 以上是本次研究的主要发现。"
        self.memory.add("assistant", "撰写完成: {} 字".format(len(article)))
        return {
            "agent": self.name,
            "article": article,
            "word_count": len(article)
        }


class ReviewerAgent(BaseAgent):
    """审核者 Agent"""

    def __init__(self):
        super(ReviewerAgent, self).__init__("Reviewer", "质量审核")

    def process(self, input_data):
        article = input_data.get("article", "")
        # 模拟审核
        issues = []
        if len(article) < 100:
            issues.append("内容过短")
        if "总结" not in article:
            issues.append("缺少总结")
        if not issues:
            issues.append("无问题")

        self.memory.add("assistant", "审核完成: {} 个问题".format(len(issues)))
        return {
            "agent": self.name,
            "issues": issues,
            "approved": len(issues) == 1 and issues[0] == "无问题",
            "feedback": "审核通过" if not issues or issues == ["无问题"] else "需要修改: " + "; ".join(issues)
        }


class ManagerAgent(BaseAgent):
    """管理者 Agent - 调度其他 Agent"""

    def __init__(self, workers):
        super(ManagerAgent, self).__init__("Manager", "任务调度")
        self.workers = workers

    def process(self, input_data):
        """串行调度: Researcher → Writer → Reviewer"""
        print("\n[Manager] 开始调度任务: {}".format(input_data.get("topic", "")))

        results = {}
        for worker in self.workers:
            print("\n[Manager] 调度 {} 处理...".format(worker.name))
            # 将之前的结果传给下一个 agent
            worker_input = dict(input_data)
            worker_input.update(results)
            result = worker.process(worker_input)
            results[worker.name] = result
            print("[{}] 完成: {}".format(worker.name, str(result)[:80]))

        return {
            "agent": self.name,
            "final_result": results,
            "approved": results.get("Reviewer", {}).get("approved", False)
        }


# 测试 Multi-Agent
print("\n--- Multi-Agent 协作测试 ---")

researcher = ResearcherAgent()
writer = WriterAgent()
reviewer = ReviewerAgent()
manager = ManagerAgent([researcher, writer, reviewer])

result = manager.process({"topic": "AI Agent 技术"})
print("\n最终结果: 审核通过 = {}".format(result["approved"]))


# --- 并行 Multi-Agent ---
class ParallelAgentSystem(object):
    """并行多 Agent 系统"""

    def __init__(self, agents):
        self.agents = agents

    def run(self, input_data):
        """所有 Agent 并行处理 (模拟)"""
        results = []
        for agent in self.agents:
            result = agent.process(input_data)
            results.append(result)
        return self._merge(results)

    def _merge(self, results):
        """合并结果"""
        merged = {
            "total_agents": len(results),
            "results": results
        }
        return merged


print("\n--- 并行 Multi-Agent 测试 ---")
parallel_system = ParallelAgentSystem([
    ResearcherAgent(),
    ResearcherAgent(),
    ResearcherAgent(),
])
# 为每个 Agent 设置不同角色
parallel_system.agents[0].name = "Researcher-A"
parallel_system.agents[1].name = "Researcher-B"
parallel_system.agents[2].name = "Researcher-C"

p_result = parallel_system.run({"topic": "多智能体系统"})
print("并行结果: {} 个 Agent 参与".format(p_result["total_agents"]))

# ============================================================
# 八、Agent 评估与调试
# ============================================================

print("\n" + "=" * 60)
print("八、Agent 评估与调试")
print("=" * 60)

print("""
Agent 评估维度:

┌────────────────┬──────────────────────────────────────┐
│ 维度 │ 指标 │
├────────────────┼──────────────────────────────────────┤
│ 任务完成率 │ 成功完成的任务比例 │
│ 步骤效率 │ 平均执行步数 (越少越好) │
│ 工具选择准确率 │ 正确选择工具的比例 │
│ 参数生成准确率 │ 工具参数正确率 │
│ 错误恢复率 │ 出错后恢复成功的比例 │
│ 响应时间 │ 端到端延迟 │
│ Token 消耗 │ 总 Token 使用量 │
│ 用户满意度 │ 人工评分 (1-5) │
└────────────────┴──────────────────────────────────────┘
""")


class AgentEvaluator(object):
    """Agent 评估器"""

    def __init__(self):
        self.eval_results = []

    def evaluate(self, agent, test_cases):
        """评估 Agent"""
        results = []
        for case in test_cases:
            query = case["query"]
            expected = case.get("expected")
            expected_tools = case.get("expected_tools", [])

            # 运行 Agent
            start_time = time.time()
            try:
                actual = agent.run(query)
                success = True
            except Exception as e:
                actual = str(e)
                success = False

            elapsed = time.time() - start_time

            # 检查工具使用
            used_tools = [h.get("action") for h in agent.history if h.get("action")]

            # 计算得分
            tool_accuracy = self._calc_tool_accuracy(used_tools, expected_tools)
            step_count = len(agent.history)

            result = {
                "query": query,
                "success": success,
                "elapsed": elapsed,
                "steps": step_count,
                "tools_used": used_tools,
                "expected_tools": expected_tools,
                "tool_accuracy": tool_accuracy,
                "actual": str(actual)[:100] if actual else ""
            }
            results.append(result)

        self.eval_results = results
        return self._summary()

    def _calc_tool_accuracy(self, used, expected):
        if not expected:
            return 1.0
        correct = sum(1 for t in used if t in expected)
        return correct / max(len(used), 1)

    def _summary(self):
        total = len(self.eval_results)
        if total == 0:
            return {}

        success_rate = sum(1 for r in self.eval_results if r["success"]) / total
        avg_steps = sum(r["steps"] for r in self.eval_results) / total
        avg_time = sum(r["elapsed"] for r in self.eval_results) / total
        avg_tool_acc = sum(r["tool_accuracy"] for r in self.eval_results) / total

        return {
            "total_cases": total,
            "success_rate": success_rate,
            "avg_steps": avg_steps,
            "avg_time": avg_time,
            "avg_tool_accuracy": avg_tool_acc
        }

    def print_report(self):
        """打印评估报告"""
        print("\n=== Agent 评估报告 ===")
        for r in self.eval_results:
            print("\n查询: {}".format(r["query"]))
            print(" 成功: {}, 步数: {}, 耗时: {:.2f}s".format(
                r["success"], r["steps"], r["elapsed"]))
            print(" 工具使用: {} (准确率: {:.0%})".format(
                r["tools_used"], r["tool_accuracy"]))

        summary = self._summary()
        print("\n=== 总体统计 ===")
        print(" 测试用例: {}".format(summary["total_cases"]))
        print(" 成功率: {:.1%}".format(summary["success_rate"]))
        print(" 平均步数: {:.1f}".format(summary["avg_steps"]))
        print(" 平均耗时: {:.2f}s".format(summary["avg_time"]))
        print(" 工具准确率: {:.1%}".format(summary["avg_tool_accuracy"]))


# 测试评估器
evaluator = AgentEvaluator()

test_cases = [
    {"query": "计算 10 * 20", "expected_tools": ["calculator"]},
    {"query": "什么是 Python", "expected_tools": ["search"]},
    {"query": "现在几点", "expected_tools": ["time"]},
]

# 重置 agent 历史
agent.history = []
evaluator.evaluate(agent, test_cases)
evaluator.print_report()


# ============================================================
# 九、生产化实践
# ============================================================

print("\n" + "=" * 60)
print("九、生产化实践")
print("=" * 60)

print("""
生产化 Agent 关键问题:

1. 可靠性
- 工具调用失败处理 (重试、降级、fallback)
- LLM 输出解析容错
- 超时和限流

2. 可观测性
- 全链路追踪 (trace_id)
- 每步 Thought/Action/Observation 记录
- 性能指标采集

3. 安全性
- 工具调用权限控制
- 输入/输出过滤
- 敏感信息脱敏

4. 成本控制
- Token 预算管理
- 缓存策略
- 小模型预筛

5. 可扩展性
- 工具插件化
- Agent 配置化
- 多模型支持
""")


class ProductionAgent(object):
    """生产级 Agent 框架"""

    def __init__(self, config):
        self.config = config
        self.tools = {}
        self.max_iterations = config.get("max_iterations", 10)
        self.timeout = config.get("timeout", 30)
        self.retry_count = config.get("retry_count", 2)
        self.token_budget = config.get("token_budget", 4000)
        self.token_used = 0
        self.trace_id = None

        # 监控指标
        self.metrics = {
            "total_runs": 0,
            "successful_runs": 0,
            "failed_runs": 0,
            "total_iterations": 0,
            "total_tokens": 0,
            "tool_calls": defaultdict(int),
            "tool_errors": defaultdict(int),
            "avg_response_time": 0
        }

    def register_tool(self, name, func, description):
        self.tools[name] = {
            "func": func,
            "description": description,
            "calls": 0,
            "errors": 0
        }

    def _generate_trace_id(self):
        """生成 trace ID"""
        return hashlib.md5(str(time.time()).encode()).hexdigest()[:12]

    def _call_tool_with_retry(self, tool_name, **kwargs):
        """带重试的工具调用"""
        if tool_name not in self.tools:
            return {"error": "工具不存在"}

        tool = self.tools[tool_name]
        last_error = None

        for attempt in range(self.retry_count + 1):
            try:
                tool["calls"] += 1
                self.metrics["tool_calls"][tool_name] += 1
                result = tool["func"](**kwargs)
                return {"result": result, "success": True}
            except Exception as e:
                last_error = str(e)
                tool["errors"] += 1
                self.metrics["tool_errors"][tool_name] += 1
                if attempt < self.retry_count:
                    time.sleep(0.1 * (attempt + 1)) # 退避

        return {"error": last_error, "success": False}

    def _check_token_budget(self, estimated_tokens):
        """检查 Token 预算"""
        if self.token_used + estimated_tokens > self.token_budget:
            return False
        self.token_used += estimated_tokens
        return True

    def run(self, query):
        """执行 Agent"""
        self.trace_id = self._generate_trace_id()
        start_time = time.time()

        self.metrics["total_runs"] += 1
        print("\n[trace_id={}] Agent 开始执行: {}".format(self.trace_id, query[:50]))

        try:
            # 简化: 直接执行单步
            result = {"answer": "处理完成: " + query[:50], "trace_id": self.trace_id}

            elapsed = time.time() - start_time
            self.metrics["successful_runs"] += 1
            self.metrics["total_iterations"] += 1
            self.metrics["avg_response_time"] = (
                (self.metrics["avg_response_time"] * (self.metrics["total_runs"] - 1) + elapsed)
                / self.metrics["total_runs"]
            )

            return result

        except Exception as e:
            self.metrics["failed_runs"] += 1
            return {"error": str(e), "trace_id": self.trace_id}

    def get_metrics(self):
        """获取监控指标"""
        return {
            "total_runs": self.metrics["total_runs"],
            "success_rate": self.metrics["successful_runs"] / max(self.metrics["total_runs"], 1),
            "avg_response_time": self.metrics["avg_response_time"],
            "token_used": self.token_used,
            "token_budget": self.token_budget,
            "tool_stats": {
                name: {
                    "calls": t["calls"],
                    "errors": t["errors"],
                    "error_rate": t["errors"] / max(t["calls"], 1)
                }
                for name, t in self.tools.items()
            }
        }

    def health_check(self):
        """健康检查"""
        return {
            "status": "healthy",
            "tools_available": len(self.tools),
            "token_budget_remaining": self.token_budget - self.token_used,
            "success_rate": self.metrics["successful_runs"] / max(self.metrics["total_runs"], 1)
        }


# 测试生产级 Agent
prod_agent = ProductionAgent({
    "max_iterations": 5,
    "timeout": 10,
    "retry_count": 2,
    "token_budget": 4000
})

prod_agent.register_tool("search", web_search, "搜索")
prod_agent.register_tool("calculator", lambda expr: eval(expr), "计算")

# 运行几次
prod_agent.run("测试查询 1")
prod_agent.run("测试查询 2")
prod_agent.run("测试查询 3")

print("\n--- 生产 Agent 监控指标 ---")
metrics = prod_agent.get_metrics()
print("总运行次数: {}".format(metrics["total_runs"]))
print("成功率: {:.1%}".format(metrics["success_rate"]))
print("平均响应时间: {:.3f}s".format(metrics["avg_response_time"]))

print("\n--- 健康检查 ---")
health = prod_agent.health_check()
print("状态: {}".format(health["status"]))
print("可用工具: {}".format(health["tools_available"]))
print("剩余 Token 预算: {}".format(health["token_budget_remaining"]))


# ============================================================
# 十、框架对比与选型
# ============================================================

print("\n" + "=" * 60)
print("十、框架对比与选型")
print("=" * 60)

print("""
主流 Agent 框架对比:

┌───────────────┬──────────┬──────────┬──────────┬──────────┬──────────┐
│ 框架 │ 语言 │ Agent模式 │ Multi-Agt │ 工具生态 │ 学习曲线 │
├───────────────┼──────────┼──────────┼──────────┼──────────┼──────────┤
│ LangChain │ Python │ ReAct │ 支持 │ 丰富 │ 中等 │
│ LangGraph │ Python │ 图状态机 │ 强大 │ 丰富 │ 较高 │
│ AutoGen │ Python │ 对话式 │ 强大 │ 中等 │ 中等 │
│ CrewAI │ Python │ 角色扮演 │ 强大 │ 中等 │ 简单 │
│ LlamaIndex │ Python │ ReAct │ 支持 │ RAG生态 │ 中等 │
│ Semantic Kernel│ C#/Py │ 插件式 │ 支持 │ 微软生态 │ 中等 │
└───────────────┴──────────┴──────────┴──────────┴──────────┴──────────┘

选型建议:
- 快速原型: LangChain (生态最丰富)
- 复杂流程: LangGraph (状态机 + 图)
- 多 Agent 对话: AutoGen (微软出品)
- 团队模拟: CrewAI (角色分工)
- RAG + Agent: LlamaIndex
- 企业级: Semantic Kernel (微软生态)

LangChain Agent 示例 (伪代码):
from langchain.agents import create_react_agent, Tool
from langchain_openai import ChatOpenAI

tools = [
Tool(name="search", func=search_func, description="搜索"),
Tool(name="calculator", func=calc_func, description="计算"),
]
agent = create_react_agent(llm=ChatOpenAI(), tools=tools)
result = agent.invoke({"input": "什么是 RAG?"})

LangGraph 示例 (伪代码):
from langgraph.graph import StateGraph

graph = StateGraph(AgentState)
graph.add_node("plan", plan_node)
graph.add_node("execute", execute_node)
graph.add_node("reflect", reflect_node)
graph.add_edge("plan", "execute")
graph.add_edge("execute", "reflect")
graph.add_conditional_edges("reflect", should_continue)
app = graph.compile()

AutoGen 示例 (伪代码):
from autogen import AssistantAgent, UserProxyAgent

assistant = AssistantAgent("assistant", llm_config=...)
user = UserProxyAgent("user", human_input_mode="NEVER")
user.initiate_chat(assistant, message="分析这个数据集")

CrewAI 示例 (伪代码):
from crewai import Agent, Task, Crew

researcher = Agent(role="研究员", goal="收集信息")
writer = Agent(role="作者", goal="撰写报告")
crew = Crew(agents=[researcher, writer], tasks=[...])
result = crew.kickoff()
""")


# ============================================================
# 十一、最佳实践总结
# ============================================================

print("\n" + "=" * 60)
print("十一、最佳实践总结")
print("=" * 60)

print("""
Agent 设计原则:

1. 简单优先
- 先用 ReAct 跑通基本流程
- 再逐步添加 Planning/Memory/Reflection
- 避免过度设计

2. 工具设计
- 工具描述清晰 (LLM 依赖描述选择)
- 参数尽量简单 (减少 LLM 出错)
- 提供错误信息 (帮助 Agent 纠错)
- 幂等性设计 (支持重试)

3. 错误处理
- 工具调用失败 → 重试 → 降级 → fallback
- LLM 输出解析失败 → 格式约束 + 重试
- 无限循环 → max_iterations + 循环检测

4. 成本控制
- 小模型做意图分类，大模型做推理
- 缓存高频查询结果
- Token 预算管理
- 批量处理减少调用

5. 评估与迭代
- 建立测试集 (覆盖常见和边界场景)
- 持续监控成功率、步数、耗时
- A/B 测试不同 Prompt 和工具组合
- 人工审核失败案例

6. 安全
- 工具调用权限分级
- 敏感操作需人工确认
- 输入/输出安全过滤
- 审计日志

常见问题与解决方案:
┌────────────────┬──────────────────────────────────┐
│ 问题 │ 解决方案 │
├────────────────┼──────────────────────────────────┤
│ 选错工具 │ 改进工具描述，增加 few-shot │
│ 参数错误 │ 参数格式约束，增加验证 │
│ 无限循环 │ max_iterations，循环检测 │
│ 响应太慢 │ 减少迭代，缓存，小模型预筛 │
│ 忘记上下文 │ 增强记忆，检索历史 │
│ 幻觉 │ 引用约束，RAG 佐证 │
│ 多 Agent 冲突 │ 明确角色边界，Manager 协调 │
│ 不可复现 │ 固定随机种子，记录 trace │
└────────────────┴──────────────────────────────────┘

学习路线:
入门: ReAct Agent → 单工具调用 → 多工具选择
进阶: Planning → Memory → Reflection → Multi-Agent
应用: 集成真实 LLM API → 工具生态 → 生产部署
高级: 自定义 Agent 框架 → Multi-Agent 系统 → Agent 评估

推荐资源:
LangChain: https://python.langchain.com/docs/modules/agents/
LangGraph: https://langchain-ai.github.io/langgraph/
AutoGen: https://microsoft.github.io/autogen/
CrewAI: https://docs.crewai.com/
LlamaIndex: https://docs.llamaindex.ai/
AgentBench: https://github.com/THUDM/AgentBench
ReAct 论文: https://arxiv.org/abs/2210.03629
Reflexion: https://arxiv.org/abs/2303.11366
""")

print("=" * 60)
print("AI Agent 智能体完整学习指南 - 全部内容执行完毕！")
print("=" * 60)
