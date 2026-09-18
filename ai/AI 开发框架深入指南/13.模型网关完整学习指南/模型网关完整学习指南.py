# -*- coding: utf-8 -*-
"""
模型网关完整学习指南
统一 LLM API 管理与路由分发

对应总纲(0.py) 二十(C3): 模型网关

目录:
一、模型网关概述
二、统一 API 接口设计
三、多模型路由策略
四、负载均衡与故障转移
五、请求限流与配额管理
六、缓存策略
七、日志与监控
八、安全与鉴权
九、生产化部署
十、最佳实践总结

兼容性说明:
- 目标 Python 版本: 3.6.8
- 使用纯 Python 实现核心逻辑，无第三方依赖
- 实际使用: pip install fastapi uvicorn httpx redis
"""

import re
import json
import time
import math
import random
import hashlib
import threading
from collections import defaultdict, deque, OrderedDict
from abc import ABCMeta, abstractmethod

# ============================================================
# 一、模型网关概述
# ============================================================

print("=" * 60)
print("一、模型网关概述")
print("=" * 60)

print("""
1. 什么是模型网关?

模型网关 (Model Gateway) 是统一管理多个 LLM 服务的中间层。

┌─────────────────────────────────────────────────────┐
│ 模型网关 │
│ │
│ ┌──────────┐ ┌──────────┐ ┌──────────────────┐ │
│ │ 路由策略 │ │ 负载均衡 │ │ 限流/配额/缓存 │ │
│ └──────────┘ └──────────┘ └──────────────────┘ │
│ ┌──────────┐ ┌──────────┐ ┌──────────────────┐ │
│ │ 鉴权/安全 │ │ 日志/监控 │ │ 故障转移/重试 │ │
│ └──────────┘ └──────────┘ └──────────────────┘ │
│ │
│ 统一 API: /v1/chat/completions │
└──────────────────┬──────────────────────────────────┘
│
┌─────────────┼─────────────┐
│ │ │
┌────┴────┐ ┌────┴────┐ ┌────┴────┐
│ OpenAI │ │ Claude │ │ 本地模型 │
│ GPT-4o │ │ 3.5 │ │ Qwen │
└─────────┘ └─────────┘ └─────────┘

2. 为什么需要模型网关?

- 统一接口: 屏蔽不同 LLM 厂商的 API 差异
- 成本优化: 按场景路由到最经济的模型
- 高可用: 故障自动转移，多模型热备
- 安全管控: 统一鉴权、审计、内容过滤
- 弹性伸缩: 限流、配额、负载均衡
- 可观测: 全链路日志、监控、追踪

3. 核心能力:

┌──────────────┬──────────────────────────────────────┐
│ 能力 │ 说明 │
├──────────────┼──────────────────────────────────────┤
│ 统一接口 │ OpenAI 兼容 API 格式 │
│ 多模型路由 │ 按任务类型/成本/延迟选择模型 │
│ 负载均衡 │ 轮询/加权/最少连接 │
│ 故障转移 │ 主模型失败自动切换备选 │
│ 限流配额 │ 按用户/租户/IP 限流 │
│ 缓存 │ 语义缓存减少重复调用 │
│ 内容安全 │ 输入/输出过滤 │
│ 审计日志 │ 全量请求/响应记录 │
│ 监控告警 │ 延迟/错误率/Token 消耗 │
└──────────────┴──────────────────────────────────────┘
""")


# ============================================================
# 二、统一 API 接口设计
# ============================================================

print("=" * 60)
print("二、统一 API 接口设计")
print("=" * 60)

print("""
统一接口设计原则:
1. OpenAI 兼容: /v1/chat/completions 格式
2. 请求/响应标准化: 统一参数和返回格式
3. 流式支持: SSE (Server-Sent Events) 流式返回
4. 错误码统一: HTTP 状态码 + 业务错误码
""")


class Message(object):
    """对话消息"""

    def __init__(self, role, content, name=None):
        self.role = role # system, user, assistant, tool
        self.content = content
        self.name = name

    def to_dict(self):
        d = {"role": self.role, "content": self.content}
        if self.name:
            d["name"] = self.name
        return d

    @staticmethod
    def from_dict(d):
        return Message(d.get("role", "user"), d.get("content", ""), d.get("name"))

    def __repr__(self):
        return "Message(role={}, content={}...)".format(self.role, self.content[:30])


class ChatRequest(object):
    """统一聊天请求"""

    def __init__(self, messages, model=None, temperature=0.7, max_tokens=1000,
        stream=False, top_p=1.0, **kwargs):
        self.messages = messages
        self.model = model
        self.temperature = temperature
        self.max_tokens = max_tokens
        self.stream = stream
        self.top_p = top_p
        self.extra = kwargs

    def to_dict(self):
        return {
            "model": self.model,
            "messages": [m.to_dict() if isinstance(m, Message) else m for m in self.messages],
            "temperature": self.temperature,
            "max_tokens": self.max_tokens,
            "stream": self.stream,
            "top_p": self.top_p
        }

    @staticmethod
    def from_dict(d):
        messages = [Message.from_dict(m) if isinstance(m, dict) else m for m in d.get("messages", [])]
        return ChatRequest(
            messages=messages,
            model=d.get("model"),
            temperature=d.get("temperature", 0.7),
            max_tokens=d.get("max_tokens", 1000),
            stream=d.get("stream", False),
            top_p=d.get("top_p", 1.0)
        )


class ChatResponse(object):
    """统一聊天响应"""

    def __init__(self, content, model, finish_reason="stop", usage=None):
        self.content = content
        self.model = model
        self.finish_reason = finish_reason
        self.usage = usage or {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0}
        self.created = int(time.time())
        self.id = "chatcmpl-" + hashlib.md5(str(time.time()).encode()).hexdigest()[:12]

    def to_dict(self):
        return {
            "id": self.id,
            "object": "chat.completion",
            "created": self.created,
            "model": self.model,
            "choices": [{
                "index": 0,
                "message": {"role": "assistant", "content": self.content},
                "finish_reason": self.finish_reason
            }],
            "usage": self.usage
        }


class APIError(object):
    """统一错误响应"""

    ERROR_CODES = {
        "invalid_request": (400, "请求参数错误"),
        "auth_failed": (401, "认证失败"),
        "forbidden": (403, "权限不足"),
        "not_found": (404, "资源不存在"),
        "rate_limit": (429, "请求过于频繁"),
        "model_error": (500, "模型内部错误"),
        "model_unavailable": (503, "模型不可用"),
        "timeout": (504, "请求超时"),
    }

    @staticmethod
    def to_dict(error_type, message=None):
        http_code, default_msg = APIError.ERROR_CODES.get(error_type, (500, "未知错误"))
        return {
            "error": {
                "type": error_type,
                "message": message or default_msg,
                "code": http_code
            }
        }


# 测试接口
print("\n--- 统一接口测试 ---")

req = ChatRequest(
    messages=[Message("user", "什么是 Python?")],
    model="gpt-4o",
    temperature=0.5,
    max_tokens=500
)
print("请求:", json.dumps(req.to_dict(), ensure_ascii=False, indent=2))

resp = ChatResponse(
    content="Python 是一种高级编程语言...",
    model="gpt-4o",
    usage={"prompt_tokens": 10, "completion_tokens": 20, "total_tokens": 30}
)
print("\n响应:", json.dumps(resp.to_dict(), ensure_ascii=False, indent=2))


# ============================================================
# 三、多模型路由策略
# ============================================================

print("\n" + "=" * 60)
print("三、多模型路由策略")
print("=" * 60)

print("""
路由策略:
1. 静态路由: 指定 model → 固定 provider
2. 成本路由: 选择最经济的模型
3. 延迟路由: 选择延迟最低的模型
4. 质量路由: 按任务复杂度选择模型
5. 负载路由: 选择负载最低的模型
6. 回退路由: 主模型失败 → 备用模型
""")


class ModelProvider(object):
    """模型提供者"""

    def __init__(self, name, model, provider, cost_per_1k=0.0,
        avg_latency=0.5, max_tokens=4096, capabilities=None):
        self.name = name
        self.model = model
        self.provider = provider # openai, anthropic, local
        self.cost_per_1k = cost_per_1k # 每 1k token 成本 (美元)
        self.avg_latency = avg_latency # 平均延迟 (秒)
        self.max_tokens = max_tokens
        self.capabilities = capabilities or []
        self.healthy = True
        self.request_count = 0
        self.error_count = 0
        self.total_latency = 0.0

    def estimate_cost(self, input_tokens, output_tokens):
        """估算成本"""
        total_tokens = input_tokens + output_tokens
        return (total_tokens / 1000) * self.cost_per_1k

    def get_health_score(self):
        """健康分数"""
        if self.request_count == 0:
            return 1.0
        return 1.0 - (self.error_count / self.request_count)

    def get_avg_latency(self):
        """获取平均延迟"""
        if self.request_count == 0:
            return self.avg_latency
        return self.total_latency / self.request_count

    def __repr__(self):
        return "ModelProvider({}, model={}, cost=${}/1k)".format(
            self.provider, self.model, self.cost_per_1k)


class ModelRouter(object):
    """模型路由器"""

    def __init__(self):
        self.providers = {}
        self.routing_rules = []

    def register_provider(self, provider):
        self.providers[provider.name] = provider

    def add_rule(self, rule_func, priority=0):
        """添加路由规则"""
        self.routing_rules.append((priority, rule_func))
        self.routing_rules.sort(key=lambda x: -x[0]) # 按优先级降序

    def route(self, request, strategy="auto"):
        """路由请求到合适的模型"""
        # 先检查显式指定的模型
        if request.model and request.model in self.providers:
            return self.providers[request.model]

        # 按策略路由
        if strategy == "cost":
            return self._route_by_cost(request)
        elif strategy == "latency":
            return self._route_by_latency(request)
        elif strategy == "quality":
            return self._route_by_quality(request)
        elif strategy == "load":
            return self._route_by_load(request)
        else: # auto
            return self._route_auto(request)

    def _route_by_cost(self, request):
        """按成本路由"""
        healthy = [p for p in self.providers.values() if p.healthy]
        if not healthy:
            return None
        return min(healthy, key=lambda p: p.cost_per_1k)

    def _route_by_latency(self, request):
        """按延迟路由"""
        healthy = [p for p in self.providers.values() if p.healthy]
        if not healthy:
            return None
        return min(healthy, key=lambda p: p.get_avg_latency())

    def _route_by_quality(self, request):
        """按质量路由"""
        healthy = [p for p in self.providers.values() if p.healthy]
        if not healthy:
            return None
        # 按成本排序作为质量代理 (贵的通常更好)
        return max(healthy, key=lambda p: p.cost_per_1k)

    def _route_by_load(self, request):
        """按负载路由"""
        healthy = [p for p in self.providers.values() if p.healthy]
        if not healthy:
            return None
        return min(healthy, key=lambda p: p.request_count)

    def _route_auto(self, request):
        """自动路由: 检查自定义规则，然后按成本+延迟综合"""
        # 检查自定义规则
        for priority, rule_func in self.routing_rules:
            provider = rule_func(request, self.providers)
            if provider:
                return provider

        # 综合评分: 低成本 + 低延迟 + 高健康
        healthy = [p for p in self.providers.values() if p.healthy]
        if not healthy:
            return None

        def score(p):
            cost_score = 1.0 / (p.cost_per_1k + 0.001) # 成本越低分越高
            latency_score = 1.0 / (p.get_avg_latency() + 0.1) # 延迟越低分越高
            health_score = p.get_health_score()
            return cost_score * 0.4 + latency_score * 0.3 + health_score * 0.3

        return max(healthy, key=score)


# 注册模型提供者
router = ModelRouter()

router.register_provider(ModelProvider(
    "gpt4o", "gpt-4o", "openai", cost_per_1k=0.01, avg_latency=1.5, max_tokens=4096,
    capabilities=["chat", "vision", "function_calling"]))
router.register_provider(ModelProvider(
    "gpt35", "gpt-3.5-turbo", "openai", cost_per_1k=0.001, avg_latency=0.8, max_tokens=4096,
    capabilities=["chat", "function_calling"]))
router.register_provider(ModelProvider(
    "claude35", "claude-3-5-sonnet", "anthropic", cost_per_1k=0.008, avg_latency=1.2, max_tokens=8192,
    capabilities=["chat", "vision", "long_context"]))
router.register_provider(ModelProvider(
    "qwen", "qwen-2.5-72b", "local", cost_per_1k=0.0005, avg_latency=2.0, max_tokens=8192,
    capabilities=["chat", "long_context"]))

# 添加路由规则: 超长上下文用 claude
def long_context_rule(request, providers):
    total_chars = sum(len(m.content) for m in request.messages)
    if total_chars > 5000:
        return providers.get("claude35")
    return None

router.add_rule(long_context_rule, priority=10)

# 测试路由
print("\n--- 路由测试 ---")

# 普通请求 - 成本路由
req1 = ChatRequest(messages=[Message("user", "你好")])
p1 = router.route(req1, strategy="cost")
print("成本路由 → {} ({})".format(p1.name, p1.provider))

# 普通请求 - 延迟路由
p2 = router.route(req1, strategy="latency")
print("延迟路由 → {} ({})".format(p2.name, p2.provider))

# 质量路由
p3 = router.route(req1, strategy="quality")
print("质量路由 → {} ({})".format(p3.name, p3.provider))

# 自动路由
p4 = router.route(req1, strategy="auto")
print("自动路由 → {} ({})".format(p4.name, p4.provider))

# 长文本请求 - 触发自定义规则
long_text = "A" * 6000
req2 = ChatRequest(messages=[Message("user", long_text)])
p5 = router.route(req2, strategy="auto")
print("长文本路由 → {} ({})".format(p5.name, p5.provider))


# ============================================================
# 四、负载均衡与故障转移
# ============================================================

print("\n" + "=" * 60)
print("四、负载均衡与故障转移")
print("=" * 60)

print("""
负载均衡策略:
1. 轮询 (Round Robin): 依次分配
2. 加权轮询 (Weighted): 按权重分配
3. 最少连接 (Least Connections): 分配给连接最少的
4. 一致性哈希 (Consistent Hashing): 相同请求路由到相同节点

故障转移:
1. 健康检查: 定期探测模型可用性
2. 自动切换: 主模型失败 → 备选模型
3. 熔断器: 连续失败 → 熔断 → 半开 → 恢复
4. 降级: 高级模型不可用 → 降级到基础模型
""")


class LoadBalancer(object):
    """负载均衡器"""

    def __init__(self):
        self.providers = []
        self.weights = []
        self._rr_index = 0 # 轮询索引
        self._connection_counts = defaultdict(int)

    def add_provider(self, provider, weight=1):
        self.providers.append(provider)
        self.weights.append(weight)

    def select_round_robin(self):
        """轮询"""
        if not self.providers:
            return None
        healthy = [p for p in self.providers if p.healthy]
        if not healthy:
            return None
        provider = healthy[self._rr_index % len(healthy)]
        self._rr_index = (self._rr_index + 1) % len(healthy)
        return provider

    def select_weighted(self):
        """加权轮询"""
        healthy = [(p, w) for p, w in zip(self.providers, self.weights) if p.healthy]
        if not healthy:
            return None

        total = sum(w for _, w in healthy)
        r = random.uniform(0, total)
        upto = 0
        for provider, weight in healthy:
            upto += weight
            if upto >= r:
                return provider
        return healthy[-1][0]

    def select_least_connections(self):
        """最少连接"""
        healthy = [p for p in self.providers if p.healthy]
        if not healthy:
            return None
        return min(healthy, key=lambda p: self._connection_counts[p.name])

    def acquire(self, provider):
        """获取连接"""
        self._connection_counts[provider.name] += 1

    def release(self, provider):
        """释放连接"""
        self._connection_counts[provider.name] -= 1


class CircuitBreaker(object):
    """熔断器"""

    def __init__(self, failure_threshold=5, recovery_timeout=30):
        self.failure_threshold = failure_threshold
        self.recovery_timeout = recovery_timeout
        self.failure_count = 0
        self.last_failure_time = None
        self.state = "closed" # closed, open, half_open

    def record_success(self):
        """记录成功"""
        self.failure_count = 0
        self.state = "closed"

    def record_failure(self):
        """记录失败"""
        self.failure_count += 1
        self.last_failure_time = time.time()

        if self.failure_count >= self.failure_threshold:
            self.state = "open"
            print("[CircuitBreaker] 熔断器开启! 失败次数={}".format(self.failure_count))

    def can_execute(self):
        """检查是否可以执行"""
        if self.state == "closed":
            return True
        elif self.state == "open":
            # 检查是否过了恢复时间
            if self.last_failure_time:
                elapsed = time.time() - self.last_failure_time
                if elapsed >= self.recovery_timeout:
                    self.state = "half_open"
                    print("[CircuitBreaker] 熔断器半开，尝试恢复")
                    return True
            return False
        else: # half_open
            return True


class FailoverHandler(object):
    """故障转移处理器"""

    def __init__(self, load_balancer):
        self.lb = load_balancer
        self.circuit_breakers = {}
        self.failover_count = 0

    def get_circuit_breaker(self, provider_name):
        """获取熔断器"""
        if provider_name not in self.circuit_breakers:
            self.circuit_breakers[provider_name] = CircuitBreaker()
        return self.circuit_breakers[provider_name]

    def execute_with_failover(self, request, strategy="round_robin", max_retries=3):
        """带故障转移的执行"""
        for attempt in range(max_retries):
            # 选择提供者
            if strategy == "round_robin":
                provider = self.lb.select_round_robin()
            elif strategy == "weighted":
                provider = self.lb.select_weighted()
            elif strategy == "least_connections":
                provider = self.lb.select_least_connections()
            else:
                provider = self.lb.select_round_robin()

            if not provider:
                return {"error": "无可用模型提供者"}

            # 检查熔断器
            cb = self.get_circuit_breaker(provider.name)
            if not cb.can_execute():
                print("[Failover] {} 熔断中，跳过".format(provider.name))
                continue

            # 模拟调用
            self.lb.acquire(provider)
            try:
                # 模拟成功/失败
                if random.random() > 0.3: # 70% 成功率
                    result = "来自 {} 的响应".format(provider.name)
                    cb.record_success()
                    self.lb.release(provider)
                    return {"result": result, "provider": provider.name, "attempts": attempt + 1}
                else:
                    raise Exception("模拟调用失败")

            except Exception as e:
                cb.record_failure()
                self.lb.release(provider)
                self.failover_count += 1
                print("[Failover] {} 失败 (尝试 {}): {}".format(provider.name, attempt + 1, str(e)))

        return {"error": "所有重试均已失败"}


# 测试负载均衡和故障转移
lb = LoadBalancer()
lb.add_provider(router.providers["gpt4o"], weight=3)
lb.add_provider(router.providers["gpt35"], weight=1)
lb.add_provider(router.providers["qwen"], weight=2)

print("\n--- 负载均衡测试 ---")
for i in range(6):
    p = lb.select_round_robin()
    print(" 轮询 {}: → {}".format(i + 1, p.name))

print("\n--- 加权轮询测试 ---")
selections = defaultdict(int)
for _ in range(100):
    p = lb.select_weighted()
    if p:
        selections[p.name] += 1
for name, count in selections.items():
    print(" {}: {} 次 ({:.0%})".format(name, count, count / 100))

print("\n--- 故障转移测试 ---")
failover = FailoverHandler(lb)
for i in range(3):
    result = failover.execute_with_failover(req1, strategy="round_robin", max_retries=3)
    print(" 请求 {}: {}".format(i + 1, result))
print("总故障转移次数:", failover.failover_count)

# ============================================================
# 五、请求限流与配额管理
# ============================================================

print("\n" + "=" * 60)
print("五、请求限流与配额管理")
print("=" * 60)

print("""
限流算法:
1. 固定窗口 (Fixed Window): 每个时间窗口内固定请求数
2. 滑动窗口 (Sliding Window): 平滑限流
3. 令牌桶 (Token Bucket): 允许突发流量
4. 漏桶 (Leaky Bucket): 匀速处理

配额管理:
- 按用户配额: 每用户每日/每月 Token 限制
- 按租户配额: 多租户隔离
- 按模型配额: 不同模型不同配额
""")


class RateLimiter(object):
    """限流器"""

    def __init__(self):
        self.limiters = {}

    def check(self, key, max_requests, window_seconds):
        """检查限流 (固定窗口)"""
        now = time.time()
        if key not in self.limiters:
            self.limiters[key] = {"count": 0, "window_start": now}

        limiter = self.limiters[key]

        # 重置窗口
        if now - limiter["window_start"] >= window_seconds:
            limiter["count"] = 0
            limiter["window_start"] = now

        # 检查
        if limiter["count"] >= max_requests:
            return False, "请求过于频繁，请 {} 秒后重试".format(
                int(window_seconds - (now - limiter["window_start"])))

        limiter["count"] += 1
        return True, "通过"


class TokenBucket(object):
    """令牌桶限流"""

    def __init__(self, capacity, refill_rate):
        self.capacity = capacity # 桶容量
        self.refill_rate = refill_rate # 每秒补充令牌数
        self.tokens = capacity # 当前令牌数
        self.last_refill = time.time()

    def consume(self, tokens=1):
        """消耗令牌"""
        now = time.time()
        # 补充令牌
        elapsed = now - self.last_refill
        self.tokens = min(self.capacity, self.tokens + elapsed * self.refill_rate)
        self.last_refill = now

        if self.tokens >= tokens:
            self.tokens -= tokens
            return True
        return False

    def get_available(self):
        """获取可用令牌数"""
        now = time.time()
        elapsed = now - self.last_refill
        return min(self.capacity, self.tokens + elapsed * self.refill_rate)


class QuotaManager(object):
    """配额管理器"""

    def __init__(self):
        self.quotas = {} # {user_id: {model: {daily_limit, daily_used, monthly_limit, monthly_used}}}
        self.daily_reset_time = None

    def set_quota(self, user_id, model, daily_limit=None, monthly_limit=None):
        """设置配额"""
        if user_id not in self.quotas:
            self.quotas[user_id] = {}
        self.quotas[user_id][model] = {
            "daily_limit": daily_limit,
            "daily_used": 0,
            "monthly_limit": monthly_limit,
            "monthly_used": 0
        }

    def check_quota(self, user_id, model, tokens_needed=1):
        """检查配额"""
        if user_id not in self.quotas or model not in self.quotas[user_id]:
            return True, "无配额限制"

        quota = self.quotas[user_id][model]

        # 检查日配额
        if quota["daily_limit"] is not None:
            if quota["daily_used"] + tokens_needed > quota["daily_limit"]:
                return False, "日配额已用完 ({} / {})".format(
                    quota["daily_used"], quota["daily_limit"])

        # 检查月配额
        if quota["monthly_limit"] is not None:
            if quota["monthly_used"] + tokens_needed > quota["monthly_limit"]:
                return False, "月配额已用完 ({} / {})".format(
                    quota["monthly_used"], quota["monthly_limit"])

        return True, "配额充足"

    def consume(self, user_id, model, tokens):
        """消费配额"""
        if user_id in self.quotas and model in self.quotas[user_id]:
            quota = self.quotas[user_id][model]
            quota["daily_used"] += tokens
            quota["monthly_used"] += tokens

    def get_usage(self, user_id, model=None):
        """获取使用情况"""
        if user_id not in self.quotas:
            return {}
        if model:
            return self.quotas[user_id].get(model, {})
        return self.quotas[user_id]

    def reset_daily(self):
        """重置日配额"""
        for user_id in self.quotas:
            for model in self.quotas[user_id]:
                self.quotas[user_id][model]["daily_used"] = 0


# 测试限流和配额
rate_limiter = RateLimiter()

print("\n--- 固定窗口限流测试 ---")
print("(限制: 3次/10秒)")
for i in range(5):
    allowed, msg = rate_limiter.check("user_1", max_requests=3, window_seconds=10)
    print(" 请求 {}: {} - {}".format(i + 1, "通过" if allowed else "拒绝", msg))

print("\n--- 令牌桶限流测试 ---")
bucket = TokenBucket(capacity=5, refill_rate=1) # 容量5，每秒补充1个
for i in range(8):
    ok = bucket.consume(1)
    print(" 请求 {}: {} (可用令牌: {:.1f})".format(
        i + 1, "通过" if ok else "拒绝", bucket.get_available()))
    time.sleep(0.3)

print("\n--- 配额管理测试 ---")
quota_mgr = QuotaManager()
quota_mgr.set_quota("user_1", "gpt-4o", daily_limit=1000, monthly_limit=30000)
quota_mgr.set_quota("user_2", "gpt-3.5-turbo", daily_limit=10000)

# 模拟消费
quota_mgr.consume("user_1", "gpt-4o", 500)
quota_mgr.consume("user_1", "gpt-4o", 300)

ok, msg = quota_mgr.check_quota("user_1", "gpt-4o", 300)
print("user_1 请求 300 tokens: {} - {}".format("通过" if ok else "拒绝", msg))

ok, msg = quota_mgr.check_quota("user_1", "gpt-4o", 300)
print("user_1 再请求 300 tokens: {} - {}".format("通过" if ok else "拒绝", msg))

print("\n配额使用情况:", quota_mgr.get_usage("user_1", "gpt-4o"))


# ============================================================
# 六、缓存策略
# ============================================================

print("\n" + "=" * 60)
print("六、缓存策略")
print("=" * 60)

print("""
缓存策略:
1. 精确缓存: 完全相同的请求 → 命中缓存
2. 语义缓存: 语义相似的请求 → 命中缓存 (需 Embedding)
3. 前缀缓存: 共享前缀的 prompt → 缓存前缀

缓存层级:
- 内存缓存 (LRU): 热点请求
- Redis 缓存: 跨实例共享
- 持久化缓存: 历史结果
""")


class ResponseCache(object):
    """响应缓存 (LRU)"""

    def __init__(self, max_size=1000, ttl=3600):
        self.cache = OrderedDict()
        self.max_size = max_size
        self.ttl = ttl # 缓存有效期 (秒)
        self.hit_count = 0
        self.miss_count = 0

    def _make_key(self, request):
        """生成缓存键"""
        # 标准化: 模型 + 消息 + 参数
        messages_str = json.dumps([m.to_dict() if isinstance(m, Message) else m for m in request.messages],
            ensure_ascii=False, sort_keys=True)
        key_str = "{}|{}|{}|{}".format(
            request.model or "auto",
            messages_str,
            request.temperature,
            request.max_tokens
        )
        return hashlib.md5(key_str.encode()).hexdigest()

    def get(self, request):
        """获取缓存"""
        key = self._make_key(request)

        if key in self.cache:
            entry = self.cache[key]

            # 检查 TTL
            if time.time() - entry["timestamp"] > self.ttl:
                del self.cache[key]
                self.miss_count += 1
                return None

            # LRU: 移到末尾
            self.cache.move_to_end(key)
            self.hit_count += 1
            return entry["response"]

        self.miss_count += 1
        return None

    def put(self, request, response):
        """存入缓存"""
        key = self._make_key(request)

        # 超出容量
        while len(self.cache) >= self.max_size:
            self.cache.popitem(last=False)

        self.cache[key] = {
            "response": response,
            "timestamp": time.time()
        }

    def get_stats(self):
        """获取缓存统计"""
        total = self.hit_count + self.miss_count
        return {
            "cache_size": len(self.cache),
            "hit_count": self.hit_count,
            "miss_count": self.miss_count,
            "hit_rate": self.hit_count / max(total, 1)
        }

    def clear(self):
        """清空缓存"""
        self.cache.clear()
        self.hit_count = 0
        self.miss_count = 0


# 测试缓存
cache = ResponseCache(max_size=100, ttl=60)

print("\n--- 缓存测试 ---")

req_a = ChatRequest(messages=[Message("user", "什么是 Python?")], model="gpt-4o")
req_b = ChatRequest(messages=[Message("user", "什么是 Python?")], model="gpt-4o") # 相同请求
req_c = ChatRequest(messages=[Message("user", "什么是 Java?")], model="gpt-4o") # 不同请求

# 第一次请求 A (miss)
r = cache.get(req_a)
print("请求 A (第一次): {} - {}".format("命中" if r else "未命中", r or "需要调用模型"))
if not r:
    cache.put(req_a, "Python 是一种高级编程语言...")

# 第二次请求 A (hit)
r = cache.get(req_a)
print("请求 A (第二次): {} - {}".format("命中" if r else "未命中", r or "需要调用模型"))

# 请求 B (与 A 相同，应命中)
r = cache.get(req_b)
print("请求 B (同 A): {} - {}".format("命中" if r else "未命中", r or "需要调用模型"))

# 请求 C (不同，miss)
r = cache.get(req_c)
print("请求 C (不同): {} - {}".format("命中" if r else "未命中", r or "需要调用模型"))

print("\n缓存统计:", cache.get_stats())


# ============================================================
# 七、日志与监控
# ============================================================

print("\n" + "=" * 60)
print("七、日志与监控")
print("=" * 60)

print("""
监控指标:
- 请求量: QPS, 按模型/用户/路径分布
- 延迟: P50, P95, P99 响应时间
- 错误率: 4xx, 5xx, 模型错误
- Token 使用: 输入/输出 token, 按模型分布
- 成本: 累计花费, 按用户/模型
- 缓存: 命中率, 缓存大小
- 限流: 被限流请求数
""")


class MetricsCollector(object):
    """指标收集器"""

    def __init__(self):
        self.request_count = 0
        self.error_count = 0
        self.latencies = [] # 延迟历史
        self.token_usage = defaultdict(lambda: {"input": 0, "output": 0})
        self.cost_by_model = defaultdict(float)
        self.latency_percentiles = {}

    def record_request(self, model, latency, input_tokens, output_tokens, cost, error=False):
        """记录请求"""
        self.request_count += 1
        if error:
            self.error_count += 1

        self.latencies.append(latency)
        self.token_usage[model]["input"] += input_tokens
        self.token_usage[model]["output"] += output_tokens
        self.cost_by_model[model] += cost

    def get_latency_percentiles(self):
        """获取延迟分位数"""
        if not self.latencies:
            return {}

        sorted_lat = sorted(self.latencies)
        n = len(sorted_lat)
        return {
            "p50": sorted_lat[int(n * 0.5)],
            "p90": sorted_lat[int(n * 0.9)],
            "p95": sorted_lat[int(n * 0.95)],
            "p99": sorted_lat[min(int(n * 0.99), n - 1)],
        }

    def get_summary(self):
        """获取摘要"""
        return {
            "total_requests": self.request_count,
            "error_count": self.error_count,
            "error_rate": self.error_count / max(self.request_count, 1),
            "latency_percentiles": self.get_latency_percentiles(),
            "token_usage": dict(self.token_usage),
            "total_cost": sum(self.cost_by_model.values()),
            "cost_by_model": dict(self.cost_by_model)
        }


class RequestLogger(object):
    """请求日志器"""

    def __init__(self, max_logs=1000):
        self.logs = deque(maxlen=max_logs)

    def log(self, request, response, provider, latency, error=None):
        """记录日志"""
        entry = {
            "timestamp": time.time(),
            "trace_id": response.id if response else "error",
            "model": request.model,
            "provider": provider,
            "latency": latency,
            "input_tokens": response.usage.get("prompt_tokens", 0) if response else 0,
            "output_tokens": response.usage.get("completion_tokens", 0) if response else 0,
            "status": "success" if not error else "error",
            "error": error
        }
        self.logs.append(entry)

    def get_recent(self, n=10):
        """获取最近日志"""
        return list(self.logs)[-n:]

    def filter_by_status(self, status):
        """按状态过滤"""
        return [log for log in self.logs if log["status"] == status]


# 测试监控
metrics = MetricsCollector()
logger = RequestLogger()

# 模拟请求
for i in range(50):
    model = random.choice(["gpt-4o", "gpt-3.5-turbo", "qwen"])
    latency = random.uniform(0.3, 3.0)
    input_tokens = random.randint(100, 500)
    output_tokens = random.randint(50, 300)
    cost = (input_tokens + output_tokens) / 1000 * 0.01
    error = random.random() < 0.05 # 5% 错误率

    metrics.record_request(model, latency, input_tokens, output_tokens, cost, error)

summary = metrics.get_summary()
print("\n--- 监控指标 ---")
print("总请求数: {}".format(summary["total_requests"]))
print("错误数: {} ({:.1%})".format(summary["error_count"], summary["error_rate"]))
print("延迟分位数:")
for p, v in summary["latency_percentiles"].items():
    print(" {}: {:.2f}s".format(p.upper(), v))
print("Token 使用:")
for model, tokens in summary["token_usage"].items():
    print(" {}: 输入{} / 输出{}".format(model, tokens["input"], tokens["output"]))
print("总成本: ${:.4f}".format(summary["total_cost"]))


# ============================================================
# 八、安全与鉴权
# ============================================================

print("\n" + "=" * 60)
print("八、安全与鉴权")
print("=" * 60)

print("""
安全措施:
1. API Key 鉴权: 每个 API Key 对应一个用户/租户
2. 请求签名: HMAC 签名验证
3. 内容过滤: 输入/输出安全检查
4. 敏感信息脱敏: 日志中不记录完整内容
5. 速率限制: 防止滥用
6. IP 白名单: 限制来源 IP
""")


class APIKeyManager(object):
    """API Key 管理器"""

    def __init__(self):
        self.keys = {} # {api_key: {user_id, permissions, rate_limit}}

    def create_key(self, user_id, permissions=None, rate_limit=100):
        """创建 API Key"""
        api_key = "sk-" + hashlib.md5(
            (str(user_id) + str(time.time())).encode()
        ).hexdigest()[:32]

        self.keys[api_key] = {
            "user_id": user_id,
            "permissions": permissions or ["chat"],
            "rate_limit": rate_limit, # 每分钟请求数
            "created_at": time.time(),
            "active": True
        }
        return api_key

    def validate(self, api_key):
        """验证 API Key"""
        if api_key not in self.keys:
            return False, "无效的 API Key"

        key_info = self.keys[api_key]
        if not key_info["active"]:
            return False, "API Key 已禁用"

        return True, key_info

    def revoke(self, api_key):
        """吊销 API Key"""
        if api_key in self.keys:
            self.keys[api_key]["active"] = False
            return True
        return False


class ContentFilter(object):
    """内容安全过滤器"""

    def __init__(self):
        self.blocked_patterns = [
            r"密码\s*[:：]",
            r"api[_-]?key\s*[:：]",
            r"secret\s*[:：]",
            r"token\s*[:：]",
        ]
        self._compile_patterns()

    def _compile_patterns(self):
        self.compiled = [re.compile(p, re.IGNORECASE) for p in self.blocked_patterns]

    def check_input(self, text):
        """检查输入"""
        for pattern in self.compiled:
            if pattern.search(text):
                return False, "输入包含敏感信息"
        return True, "通过"

    def check_output(self, text):
        """检查输出"""
        # 模拟内容安全检查
        dangerous_keywords = ["暴力", "违法", "攻击"]
        for kw in dangerous_keywords:
            if kw in text:
                return False, "输出包含不安全内容: " + kw
        return True, "通过"

    def sanitize(self, text):
        """脱敏处理"""
        for pattern in self.compiled:
            text = pattern.sub("[已脱敏]", text)
        return text


# 测试安全
key_manager = APIKeyManager()
content_filter = ContentFilter()

print("\n--- API Key 管理测试 ---")
api_key = key_manager.create_key("user_123", permissions=["chat", "embeddings"], rate_limit=60)
print("创建 API Key: {}...".format(api_key[:20]))

valid, info = key_manager.validate(api_key)
print("验证结果: {} - 用户: {}".format(valid, info.get("user_id", "N/A") if valid else info))

valid, msg = key_manager.validate("sk-invalid-key")
print("无效 Key 验证: {} - {}".format(valid, msg))

print("\n--- 内容过滤测试 ---")
test_inputs = [
    "帮我解释一下 Python 的装饰器",
    "我的密码: 123456，帮我分析",
    "API_KEY: sk-xxx，帮我处理",
]
for text in test_inputs:
    ok, msg = content_filter.check_input(text)
    print("输入: '{}...' → {} ({})".format(text[:20], "通过" if ok else "拒绝", msg))

sanitized = content_filter.sanitize("我的密码: 123456")
print("脱敏后:", sanitized)


# ============================================================
# 九、生产化部署
# ============================================================

print("\n" + "=" * 60)
print("九、生产化部署")
print("=" * 60)

print("""
部署架构:

┌──────────┐ ┌──────────────┐ ┌───────────┐
│ 客户端 │───→│ API Gateway │───→│ 模型网关 │
└──────────┘ │ (Nginx/K8s) │ └─────┬─────┘
└──────────────┘ │
┌─┴───┐
┌────────┤ LB ├────────┐
│ └─────┘ │
┌──┴──┐ ┌──┴──┐ ┌──┴──┐
│网关1 │ │网关2│ │网关3│
└──┬──┘ └──┬──┘ └──┬──┘
│ │ │
┌──┴────────┴────────┴──┐
│ 模型提供者 │
│ OpenAI/Claude/本地 │
└─────────────────────────┘

- 水平扩展: 多实例无状态部署 (状态存 Redis)
- 健康检查: /health, /ready 接口
- 配置中心: 动态更新路由/限流/配额
- 日志收集: ELK/Loki
- 监控告警: Prometheus + Grafana
- 追踪: OpenTelemetry / Jaeger
""")


class ModelGateway(object):
    """完整模型网关"""

    def __init__(self, config=None):
        self.config = config or {}
        self.router = ModelRouter()
        self.load_balancer = LoadBalancer()
        self.rate_limiter = RateLimiter()
        self.quota_manager = QuotaManager()
        self.cache = ResponseCache(
            max_size=config.get("cache_size", 1000),
            ttl=config.get("cache_ttl", 3600)
        )
        self.metrics = MetricsCollector()
        self.logger = RequestLogger()
        self.key_manager = APIKeyManager()
        self.content_filter = ContentFilter()

    def chat(self, api_key, messages, model=None, **kwargs):
        """统一聊天接口"""
        start_time = time.time()

        # 1. 鉴权
        valid, key_info = self.key_manager.validate(api_key)
        if not valid:
            return APIError.to_dict("auth_failed", key_info)

        user_id = key_info["user_id"]

        # 2. 内容过滤 (输入)
        for msg in messages:
            ok, msg_err = self.content_filter.check_input(msg.content if isinstance(msg, Message) else msg.get("content", ""))
            if not ok:
                return APIError.to_dict("invalid_request", msg_err)

        # 3. 限流
        allowed, rate_msg = self.rate_limiter.check(user_id, max_requests=60, window_seconds=60)
        if not allowed:
            return APIError.to_dict("rate_limit", rate_msg)

        # 4. 构建请求
        request = ChatRequest(messages=messages, model=model, **kwargs)

        # 5. 检查缓存
        cached = self.cache.get(request)
        if cached:
            self.metrics.record_request(model or "cached", 0, 0, 0, 0)
            return cached.to_dict() if isinstance(cached, ChatResponse) else cached

        # 6. 配额检查
        target_model = model or "auto"
        quota_ok, quota_msg = self.quota_manager.check_quota(user_id, target_model)
        if not quota_ok:
            return APIError.to_dict("forbidden", quota_msg)

        # 7. 路由
        provider = self.router.route(request, strategy="auto")
        if not provider:
            return APIError.to_dict("model_unavailable", "无可用模型")

        # 8. 模拟调用模型
        response = ChatResponse(
            content="来自 {} 的模拟响应".format(provider.name),
            model=provider.model,
            usage={"prompt_tokens": 100, "completion_tokens": 50, "total_tokens": 150}
        )
        # 9. 内容过滤 (输出)
        ok, out_msg = self.content_filter.check_output(response.content)
        if not ok:
            return APIError.to_dict("model_error", out_msg)

        # 10. 记录
        latency = time.time() - start_time
        cost = provider.estimate_cost(100, 50)
        self.metrics.record_request(provider.model, latency, 100, 50, cost)
        self.quota_manager.consume(user_id, provider.model, 150)
        self.cache.put(request, response)
        self.logger.log(request, response, provider.name, latency)

        return response.to_dict()

    def health(self):
        """健康检查"""
        return {
            "status": "healthy",
            "providers": len(self.router.providers),
            "healthy_providers": sum(1 for p in self.router.providers.values() if p.healthy),
            "cache_size": self.cache.get_stats()["cache_size"],
            "cache_hit_rate": self.cache.get_stats()["hit_rate"]
        }

    def get_dashboard(self):
        """获取仪表盘数据"""
        return {
            "metrics": self.metrics.get_summary(),
            "cache": self.cache.get_stats(),
            "providers": {
                name: {
                    "healthy": p.healthy,
                    "requests": p.request_count,
                    "errors": p.error_count,
                    "avg_latency": p.get_avg_latency()
                }
                for name, p in self.router.providers.items()
            }
        }


# 测试完整网关
gateway = ModelGateway({
    "cache_size": 500,
    "cache_ttl": 300
})

# 注册模型
gateway.router.register_provider(ModelProvider(
    "gpt4o", "gpt-4o", "openai", cost_per_1k=0.01, avg_latency=1.5))
gateway.router.register_provider(ModelProvider(
    "gpt35", "gpt-3.5-turbo", "openai", cost_per_1k=0.001, avg_latency=0.8))
gateway.router.register_provider(ModelProvider(
    "qwen", "qwen-2.5-72b", "local", cost_per_1k=0.0005, avg_latency=2.0))

# 创建用户和 API Key
user_key = gateway.key_manager.create_key("user_001", rate_limit=100)
gateway.quota_manager.set_quota("user_001", "auto", daily_limit=10000, monthly_limit=300000)

print("\n--- 完整网关测试 ---")

# 正常请求
result = gateway.chat(
    api_key=user_key,
    messages=[Message("user", "什么是 RAG?")],
    model=None
)
print("正常请求:", json.dumps(result, ensure_ascii=False, indent=2)[:200])

# 重复请求 (缓存)
result2 = gateway.chat(
    api_key=user_key,
    messages=[Message("user", "什么是 RAG?")],
    model=None
)
print("\n重复请求 (应命中缓存)")

# 无效 Key
result3 = gateway.chat(
    api_key="sk-invalid",
    messages=[Message("user", "测试")]
)
print("\n无效 Key:", json.dumps(result3, ensure_ascii=False))

print("\n--- 健康检查 ---")
print(json.dumps(gateway.health(), ensure_ascii=False, indent=2))

print("\n--- 仪表盘 ---")
dash = gateway.get_dashboard()
print("总请求: {}".format(dash["metrics"]["total_requests"]))
print("缓存命中率: {:.1%}".format(dash["cache"]["hit_rate"]))
print("模型状态:")
for name, info in dash["providers"].items():
    print(" {}: healthy={}, requests={}".format(name, info["healthy"], info["requests"]))


# ============================================================
# 十、最佳实践总结
# ============================================================

print("\n" + "=" * 60)
print("十、最佳实践总结")
print("=" * 60)

print("""
模型网关设计原则:

1. 接口统一
- OpenAI 兼容 API 格式
- 屏蔽底层模型差异
- 流式/非流式统一处理

2. 路由智能
- 按成本/延迟/质量动态路由
- 支持自定义路由规则
- 长上下文自动切换模型

3. 高可用
- 多模型热备 + 故障转移
- 熔断器防止级联失败
- 降级策略保证基本可用

4. 成本可控
- 实时 Token 计数
- 用户/租户配额管理
- 缓存减少重复调用

5. 安全合规
- API Key 鉴权
- 内容安全过滤
- 敏感信息脱敏
- 全量审计日志

6. 可观测
- P50/P95/P99 延迟监控
- 按模型/用户维度统计
- 全链路 trace_id 追踪

常见问题与解决方案:
┌────────────────┬──────────────────────────────────┐
│ 问题 │ 解决方案 │
├────────────────┼──────────────────────────────────┤
│ 模型不可用 │ 故障转移 + 熔断器 │
│ 延迟过高 │ 缓存 + 路由到低延迟模型 │
│ 成本超预算 │ 配额管理 + 小模型预筛 + 缓存 │
│ 请求突增 │ 令牌桶限流 + 排队 │
│ 内容不安全 │ 输入/输出双层过滤 │
│ 缓存命中率低 │ 语义缓存 + TTL 调优 │
│ 多租户隔离 │ API Key + 配额 + 日志隔离 │
└────────────────┴──────────────────────────────────┘

技术选型:
- API 框架: FastAPI (异步 + 高性能)
- 缓存: Redis (分布式缓存 + TTL)
- 限流: Redis + Lua (原子操作)
- 监控: Prometheus + Grafana
- 日志: ELK / Loki
- 追踪: OpenTelemetry / Jaeger
- 部署: Docker + K8s

开源方案:
- LiteLLM: 统一 LLM API 代理
- One API: OpenAI 接口管理和分发
- FastChat: 多模型 serving 框架
- vLLM: 高性能 LLM 推理引擎

学习路线:
入门: 理解 API 网关概念 → 实现统一接口
进阶: 路由策略 → 负载均衡 → 故障转移
应用: 限流配额 → 缓存 → 安全鉴权
生产: 监控告警 → K8s 部署 → 多租户

推荐资源:
LiteLLM: https://github.com/BerriAI/litellm
One API: https://github.com/songquanpeng/one-api
FastChat: https://github.com/lm-sys/FastChat
vLLM: https://github.com/vllm-project/vllm
""")

print("=" * 60)
print("模型网关完整学习指南 - 全部内容执行完毕！")
print("=" * 60)
