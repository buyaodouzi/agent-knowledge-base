"""
Python Web 开发完整学习指南
从 HTTP 基础到 Web 框架的系统性示例和详细说明

目录:
一、HTTP 协议基础
二、urllib - 标准库 HTTP 客户端
三、requests - 第三方 HTTP 客户端库
四、Flask - 轻量级 Web 框架
五、Flask 进阶 - 模板、表单、数据库
六、FastAPI - 现代异步 Web 框架
七、Django - 全栈 Web 框架
八、Jinja2 - 模板引擎
九、RESTful API 设计
十、WebSocket 实时通信
十一、Web 爬虫与数据采集
十二、认证与授权
十三、文件上传与下载
十四、Web 部署与运维

兼容性说明:
- 目标 Python 版本: 3.6.8
- f-string (3.6+) 可用
- match-case (3.10+): 不使用，改用 if-elif
- dataclass (3.7+): 使用 try/except 包裹
- walrus operator := (3.8+): 不使用
- dict 合并 | (3.9+): 不使用，改用 update() 或 {**d1, **d2}

详细代码示例见: 3.py
基础语法见: 2.py
学习路线总纲见: 0.py
"""

# ============================================================
# 一、HTTP 协议基础
# ============================================================

# --- 1.1 HTTP 协议概述 ---
"""
HTTP (HyperText Transfer Protocol) 是 Web 通信的基础协议

请求/响应模型:
客户端 (浏览器/App) --请求--> 服务器
客户端 (浏览器/App) <--响应-- 服务器

HTTP 请求组成:
请求行: GET /api/users HTTP/1.1
请求头: Host: www.example.com
Content-Type: application/json
Authorization: Bearer <token>
空行
请求体: {"name": "张三", "age": 25}

HTTP 响应组成:
状态行: HTTP/1.1 200 OK
响应头: Content-Type: application/json
Content-Length: 123
空行
响应体: {"code": 1, "data": {...}}
"""

# --- 1.2 HTTP 方法 ---
HTTP_METHODS = {
    "GET": "获取资源（幂等，可缓存）",
    "POST": "创建资源（非幂等）",
    "PUT": "完整更新资源（幂等）",
    "PATCH": "部分更新资源（非幂等）",
    "DELETE": "删除资源（幂等）",
    "HEAD": "获取响应头（无响应体）",
    "OPTIONS": "获取服务器支持的通信选项"
}

for method, desc in HTTP_METHODS.items():
    print(f" {method:8s} - {desc}")

# --- 1.3 HTTP 状态码 ---
HTTP_STATUS_CODES = {
    # 2xx 成功
    200: "OK - 请求成功",
    201: "Created - 资源创建成功",
    204: "No Content - 无返回内容",
    # 3xx 重定向
    301: "Moved Permanently - 永久重定向",
    302: "Found - 临时重定向",
    304: "Not Modified - 资源未修改",
    # 4xx 客户端错误
    400: "Bad Request - 请求参数错误",
    401: "Unauthorized - 未认证",
    403: "Forbidden - 无权限",
    404: "Not Found - 资源不存在",
    405: "Method Not Allowed - 方法不允许",
    409: "Conflict - 资源冲突",
    422: "Unprocessable Entity - 语义错误",
    429: "Too Many Requests - 请求过多",
    # 5xx 服务端错误
    500: "Internal Server Error - 服务器内部错误",
    502: "Bad Gateway - 网关错误",
    503: "Service Unavailable - 服务不可用",
    504: "Gateway Timeout - 网关超时"
}

print("\nHTTP 状态码:")
for code, desc in HTTP_STATUS_CODES.items():
    print(f" {code} - {desc}")

# --- 1.4 常用请求头 ---
COMMON_HEADERS = {
    "Content-Type": "请求体类型 (application/json, multipart/form-data 等)",
    "Authorization": "认证信息 (Bearer token, Basic auth)",
    "Accept": "客户端可接受的响应类型",
    "User-Agent": "客户端标识",
    "Cookie": "Cookie 数据",
    "Referer": "来源页面 URL",
    "X-Requested-With": "标识 AJAX 请求 (XMLHttpRequest)",
    "X-Forwarded-For": "代理转发链 (客户端真实 IP)"
}

print("\n常用请求头:")
for header, desc in COMMON_HEADERS.items():
    print(f" {header}: {desc}")

# --- 1.5 Content-Type 常见值 ---
CONTENT_TYPES = {
    "application/json": "JSON 格式（最常用）",
    "application/x-www-form-urlencoded": "表单提交（默认）",
    "multipart/form-data": "文件上传",
    "text/html": "HTML 页面",
    "text/plain": "纯文本",
    "text/css": "CSS 样式表",
    "application/javascript": "JavaScript 脚本",
    "image/png": "PNG 图片",
    "application/octet-stream": "二进制流（文件下载）",
    "application/xml": "XML 格式"
}

print("\nContent-Type 常见值:")
for ct, desc in CONTENT_TYPES.items():
    print(f" {ct}: {desc}")

# --- 1.6 URL 结构分析 ---
"""
URL (Uniform Resource Locator) 结构:

https://www.example.com:443/api/users?page=1&size=10#section

\____/ \_____________/\___/\________/\________________/\_______/
| | | | | |
scheme host port path query fragment

scheme: 协议 (http, https, ftp, ws, wss)
host: 域名或 IP
port: 端口 (http 默认 80, https 默认 443)
path: 资源路径
query: 查询参数 (key=value&key=value)
fragment: 锚点（客户端使用，不发送到服务器）
"""

from urllib.parse import urlparse, parse_qs, urlencode, urljoin

url = "https://www.example.com:443/api/users?page=1&size=10&name=%E5%BC%A0%E4%B8%89#profile"
parsed = urlparse(url)

print(f"\nURL 解析:")
print(f" scheme: {parsed.scheme}") # https
print(f" netloc: {parsed.netloc}") # www.example.com:443
print(f" path: {parsed.path}") # /api/users
print(f" params: {parsed.params}") # (空)
print(f" query: {parsed.query}") # page=1&size=10&name=...
print(f" fragment:{parsed.fragment}") # profile

# 解析查询参数
query_params = parse_qs(parsed.query)
print(f" 查询参数: {query_params}")
# {'page': ['1'], 'size': ['10'], 'name': ['张三']}

# 构建查询字符串
params = {"page": 2, "size": 20, "name": "李四"}
query_string = urlencode(params)
print(f" 构建查询: {query_string}") # page=2&size=20&name=%E6%9D%8E%E5%9B%9B

# URL 拼接
base = "https://www.example.com/api/"
joined = urljoin(base, "../v2/users")
print(f" URL拼接: {joined}") # https://www.example.com/v2/users


# ============================================================
# 二、urllib - 标准库 HTTP 客户端
# ============================================================

# --- 2.1 urllib.request - 发送 HTTP 请求 ---
from urllib.request import Request, urlopen
from urllib.error import URLError, HTTPError
import json

# 发送 GET 请求（简单方式）
try:
    # 注意: 这里使用公开 API 示例
    # 实际运行需要网络连接，以下代码仅供参考
    """
response = urlopen("http://httpbin.org/get")
html = response.read().decode("utf-8")
print(html)
"""
    print("\n[urllib] GET 请求示例（需要网络连接，此处仅展示代码）")
except Exception as e:
    print(f"请求失败: {e}")

# 发送带自定义请求头的 GET 请求
def http_get(url, headers=None, timeout=10):
    """使用 urllib 发送 GET 请求"""
    req = Request(url)
    if headers:
        for key, value in headers.items():
            req.add_header(key, value)
    try:
        with urlopen(req, timeout=timeout) as response:
            status = response.getcode()
            resp_headers = dict(response.headers)
            body = response.read().decode("utf-8")
            return {
                "status": status,
                "headers": resp_headers,
                "body": body
            }
    except HTTPError as e:
        return {
            "status": e.code,
            "headers": dict(e.headers),
            "body": e.read().decode("utf-8", errors="replace")
        }
    except URLError as e:
        return {
            "status": 0,
            "headers": {},
            "body": str(e.reason)
        }

# 发送 POST 请求
def http_post(url, data, headers=None, timeout=10):
    """使用 urllib 发送 POST 请求

Args:
url: 请求 URL
data: 字典形式的请求数据
headers: 请求头
timeout: 超时时间（秒）
Returns:
响应字典
"""
    # 将数据编码为字节
    if isinstance(data, dict):
        data = json.dumps(data).encode("utf-8")
    elif isinstance(data, str):
        data = data.encode("utf-8")

    req = Request(url, data=data, method="POST")
    if not headers:
        headers = {}
    if "Content-Type" not in headers:
        headers["Content-Type"] = "application/json"

    for key, value in headers.items():
        req.add_header(key, value)

    try:
        with urlopen(req, timeout=timeout) as response:
            status = response.getcode()
            body = response.read().decode("utf-8")
            return {"status": status, "body": body}
    except HTTPError as e:
        return {"status": e.code, "body": e.read().decode("utf-8", errors="replace")}
    except URLError as e:
        return {"status": 0, "body": str(e.reason)}

# --- 2.2 urllib.parse - URL 编解码 ---
from urllib.parse import quote, quote_plus, unquote

# URL 编码
chinese = "张三"
print(f"\nURL 编码:")
print(f" quote('张三') = {quote(chinese)}") # %E5%BC%A0%E4%B8%89
print(f" quote_plus('张三') = {quote_plus(chinese)}") # %E5%BC%A0%E4%B8%89
print(f" quote('a b/c') = {quote('a b/c')}") # a%20b/c
print(f" quote_plus('a b/c') = {quote_plus('a b/c')}") # a+b%2Fc
print(f" unquote('%E5%BC%A0%E4%B8%89') = {unquote('%E5%BC%A0%E4%B8%89')}") # 张三

# --- 2.3 urllib.request - 下载文件 ---
def download_file(url, filepath, chunk_size=8192):
    """使用 urllib 下载文件到本地

Args:
url: 文件下载 URL
filepath: 本地保存路径
chunk_size: 每次读取的字节数
"""
    try:
        with urlopen(url) as response:
            total = response.getheader("Content-Length")
            if total:
                total = int(total)
                print(f"文件大小: {total} 字节 ({total / 1024 / 1024:.2f} MB)")

            downloaded = 0
            with open(filepath, "wb") as f:
                while True:
                    chunk = response.read(chunk_size)
                    if not chunk:
                        break
                    f.write(chunk)
                    downloaded += len(chunk)
                    if total:
                        percent = downloaded / total * 100
                        print(f"\r下载进度: {percent:.1f}%", end="")
            print(f"\n下载完成: {filepath}")
            return True
    except Exception as e:
        print(f"下载失败: {e}")
        return False

# download_file("http://example.com/file.zip", "file.zip")

# --- 2.4 urllib.request - 处理 Cookie ---
from http.cookiejar import CookieJar, LWPCookieJar
from urllib.request import HTTPCookieProcessor, build_opener

def request_with_cookies(url):
    """使用 CookieJar 管理请求 Cookie"""
    # 创建 Cookie 容器
    cookie_jar = LWPCookieJar("cookies.txt")

    # 尝试加载已有 Cookie
    try:
        cookie_jar.load()
    except Exception:
        pass # 首次运行没有 Cookie 文件

    # 创建带 Cookie 处理的 opener
    handler = HTTPCookieProcessor(cookie_jar)
    opener = build_opener(handler)

    # 使用 opener 发送请求
    try:
        response = opener.open(url)
        body = response.read().decode("utf-8")

        # 保存 Cookie
        cookie_jar.save()

        # 打印 Cookie 信息
        for cookie in cookie_jar:
            print(f" Cookie: {cookie.name}={cookie.value} domain={cookie.domain}")

        return body
    except Exception as e:
        print(f"请求失败: {e}")
        return None

# --- 2.5 urllib.request - Basic 认证 ---
from urllib.request import HTTPBasicAuthHandler, build_opener
import base64

def request_with_basic_auth(url, username, password):
    """发送带 Basic 认证的 HTTP 请求"""
    # 方式1: 直接在请求头中添加认证信息
    credentials = "{}:{}".format(username, password)
    encoded = base64.b64encode(credentials.encode("utf-8")).decode("utf-8")

    req = Request(url)
    req.add_header("Authorization", "Basic {}".format(encoded))

    try:
        with urlopen(req) as response:
            return response.read().decode("utf-8")
    except Exception as e:
        print(f"认证失败: {e}")
        return None


# ============================================================
# 三、requests - 第三方 HTTP 客户端库
# ============================================================

# --- 3.1 requests 简介 ---
"""
requests 是 Python 最流行的 HTTP 客户端库
安装: pip install requests

优点:
- API 简洁直观
- 自动处理编码
- Session 管理
- 文件上传/下载
- SSL 验证
- 超时控制
- 代理支持
"""

# 尝试导入 requests（未安装时给出提示）
try:
    import requests
    HAS_REQUESTS = True
except ImportError:
    HAS_REQUESTS = False
    print("\n[提示] requests 未安装，请运行: pip install requests")
    print("以下 requests 示例代码仅供参考，无法直接运行\n")

# --- 3.2 GET 请求 ---
if HAS_REQUESTS:
    # 基础 GET 请求
    """
response = requests.get("http://httpbin.org/get")
print(response.status_code) # 200
print(response.headers) # 响应头字典
print(response.text) # 响应文本
print(response.json()) # 自动解析 JSON
print(response.content) # 响应字节
"""

    # 带查询参数的 GET 请求
    """
params = {"page": 1, "size": 10, "name": "张三"}
response = requests.get("http://httpbin.org/get", params=params)
# 实际请求 URL: http://httpbin.org/get?page=1&size=10&name=%E5%BC%A0%E4%B8%89
print(response.url)
"""

    # 带自定义请求头的 GET 请求
    """
headers = {
"User-Agent": "MyApp/1.0",
"Authorization": "Bearer token123",
"Accept": "application/json"
}
response = requests.get("http://httpbin.org/get", headers=headers)
"""

    # 带超时和重试的 GET 请求
    """
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

session = requests.Session()
retry = Retry(total=3, backoff_factor=0.3,
status_forcelist=[500, 502, 503, 504])
adapter = HTTPAdapter(max_retries=retry)
session.mount("http://", adapter)
session.mount("https://", adapter)

response = session.get("http://httpbin.org/get", timeout=5)
"""
    pass

# 封装 requests GET 方法（通用版本）
def requests_get(url, params=None, headers=None, timeout=10, **kwargs):
    """requests GET 请求封装

Args:
url: 请求 URL
params: 查询参数字典
headers: 请求头字典
timeout: 超时时间（秒）
**kwargs: 其他 requests.get 参数
Returns:
response 对象或 None
"""
    if not HAS_REQUESTS:
        print("[requests 未安装] 无法发送 GET 请求")
        return None

    try:
        response = requests.get(
            url,
            params=params,
            headers=headers,
            timeout=timeout,
            **kwargs
        )
        response.raise_for_status() # 状态码非 2xx 时抛出异常
        return response
    except requests.exceptions.Timeout:
        print(f"[超时] 请求 {url} 超时（{timeout}s）")
        return None
    except requests.exceptions.ConnectionError as e:
        print(f"[连接错误] {e}")
        return None
    except requests.exceptions.HTTPError as e:
        print(f"[HTTP错误] {e}")
        return None
    except requests.exceptions.RequestException as e:
        print(f"[请求异常] {e}")
        return None

# --- 3.3 POST 请求 ---
if HAS_REQUESTS:
    # JSON 格式 POST
    """
data = {"name": "张三", "age": 25}
response = requests.post(
"http://httpbin.org/post",
json=data # 自动设置 Content-Type: application/json
)
print(response.json())
"""

    # 表单格式 POST
    """
form_data = {"username": "admin", "password": "123456"}
response = requests.post(
"http://httpbin.org/post",
data=form_data # Content-Type: application/x-www-form-urlencoded
)
"""

    # 文件上传
    """
files = {
"file": ("report.csv", open("report.csv", "rb"), "text/csv")
}
response = requests.post(
"http://httpbin.org/post",
files=files
)
"""

    # 混合发送（文件 + 表单字段）
    """
files = {"file": open("avatar.png", "rb")}
data = {"name": "张三", "description": "头像上传"}
response = requests.post("http://httpbin.org/post", files=files, data=data)
"""
    pass

# 封装 requests POST 方法
def requests_post(url, json_data=None, data=None, files=None,
headers=None, timeout=10, **kwargs):
    """requests POST 请求封装

Args:
url: 请求 URL
json_data: JSON 数据（自动序列化）
data: 表单数据
files: 文件字典
headers: 请求头
timeout: 超时时间
Returns:
response 对象或 None
"""
    if not HAS_REQUESTS:
        print("[requests 未安装] 无法发送 POST 请求")
        return None

    try:
        response = requests.post(
            url,
            json=json_data,
            data=data,
            files=files,
            headers=headers,
            timeout=timeout,
            **kwargs
        )
        response.raise_for_status()
        return response
    except requests.exceptions.RequestException as e:
        print(f"[请求异常] {e}")
        return None

# --- 3.4 Session 会话管理 ---
if HAS_REQUESTS:
    """
# Session 保持 Cookie 和连接池
session = requests.Session()

# 设置公共请求头
session.headers.update({
"User-Agent": "MyApp/1.0",
"Accept": "application/json"
})

# 登录获取 Token
login_resp = session.post("http://httpbin.org/post", json={"user": "admin"})

# 后续请求自动携带 Cookie
# Session 会自动管理 Set-Cookie
resp = session.get("http://httpbin.org/get")

# 关闭 Session
session.close()

# 使用上下文管理器（推荐）
with requests.Session() as session:
session.headers.update({"Authorization": "Bearer token"})
resp = session.get("http://httpbin.org/get")
"""
    pass

# --- 3.5 代理设置 ---
if HAS_REQUESTS:
    """
# HTTP 代理
proxies = {
"http": "http://proxy.example.com:8080",
"https": "http://proxy.example.com:8080"
}
response = requests.get("http://httpbin.org/ip", proxies=proxies)

# 带认证的代理
proxies = {
"http": "http://user:pass@proxy.example.com:8080",
"https": "http://user:pass@proxy.example.com:8080"
}
response = requests.get("http://httpbin.org/ip", proxies=proxies)

# SOCKS5 代理（需要 pip install requests[socks]）
proxies = {
"http": "socks5://127.0.0.1:1080",
"https": "socks5://127.0.0.1:1080"
}
response = requests.get("http://httpbin.org/ip", proxies=proxies)
"""
    pass

# --- 3.6 SSL 证书验证 ---
if HAS_REQUESTS:
    """
# 默认验证 SSL 证书
response = requests.get("https://example.com")

# 跳过 SSL 验证（不推荐，仅用于测试）
response = requests.get("https://example.com", verify=False)

# 指定 CA 证书
response = requests.get("https://example.com", verify="/path/to/ca.crt")

# 客户端证书
response = requests.get(
"https://example.com",
cert=("/path/to/client.crt", "/path/to/client.key")
)
"""
    pass

# --- 3.7 流式请求与大文件下载 ---
if HAS_REQUESTS:
    """
# 流式下载大文件
url = "https://example.com/large_file.zip"
with requests.get(url, stream=True) as response:
response.raise_for_status()
total = int(response.headers.get("Content-Length", 0))

with open("large_file.zip", "wb") as f:
downloaded = 0
for chunk in response.iter_content(chunk_size=8192):
f.write(chunk)
downloaded += len(chunk)
if total > 0:
print(f"\r{downloaded}/{total} bytes ({downloaded/total*100:.1f}%)", end="")
"""
    pass

# --- 3.8 响应对象详解 ---
if HAS_REQUESTS:
    """
response = requests.get("http://httpbin.org/get")

# 响应属性
response.status_code # int: HTTP 状态码
response.ok # bool: 状态码是否为 2xx
response.reason # str: 状态码描述
response.headers # dict: 响应头
response.cookies # RequestsCookieJar: Cookie
response.url # str: 最终请求 URL（含重定向）
response.encoding # str: 编码
response.history # list: 重定向历史

# 响应内容
response.text # str: 文本内容
response.content # bytes: 二进制内容
response.json() # dict/list: JSON 解析
response.raw # urllib3 响应对象

# 检查响应
if response.status_code == 200:
data = response.json()
elif response.status_code == 404:
print("资源不存在")
"""
    pass

# --- 3.9 封装通用 HTTP 客户端类 ---
class HttpClient(object):
    """通用 HTTP 客户端封装

功能:
- GET/POST/PUT/DELETE 请求
- Session 管理
- 超时与重试
- 统一异常处理
- 响应日志
"""

    def __init__(self, base_url="", default_headers=None, timeout=30):
        """初始化客户端

Args:
base_url: 基础 URL（会自动拼接）
default_headers: 默认请求头
timeout: 默认超时时间
"""
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.default_headers = {
            "User-Agent": "HttpClient/1.0",
            "Accept": "application/json"
        }
        if default_headers:
            self.default_headers.update(default_headers)

        if HAS_REQUESTS:
            self.session = requests.Session()
            self.session.headers.update(self.default_headers)
        else:
            self.session = None

    def _build_url(self, path):
        """构建完整 URL"""
        if path.startswith("http://") or path.startswith("https://"):
            return path
        return "{}/{}".format(self.base_url, path.lstrip("/"))

    def _request(self, method, path, **kwargs):
        """发送请求（内部方法）"""
        if not self.session:
            print("[requests 未安装] 无法发送请求")
            return None

        url = self._build_url(path)
        kwargs.setdefault("timeout", self.timeout)

        try:
            response = self.session.request(method, url, **kwargs)
            response.raise_for_status()
            return response
        except requests.exceptions.Timeout:
            print("[超时] {} {} 超时".format(method, url))
            return None
        except requests.exceptions.ConnectionError:
            print("[连接错误] {} {} 连接失败".format(method, url))
            return None
        except requests.exceptions.HTTPError as e:
            print("[HTTP错误] {} 状态码={}".format(
                url, response.status_code))
            return response # 返回响应对象以便检查错误详情
        except requests.exceptions.RequestException as e:
            print("[请求异常] {}".format(e))
            return None

    def get(self, path, params=None, headers=None):
        """GET 请求"""
        return self._request("GET", path, params=params, headers=headers)

    def post(self, path, json_data=None, data=None, headers=None):
        """POST 请求"""
        return self._request("POST", path, json=json_data, data=data, headers=headers)

    def put(self, path, json_data=None, headers=None):
        """PUT 请求"""
        return self._request("PUT", path, json=json_data, headers=headers)

    def delete(self, path, headers=None):
        """DELETE 请求"""
        return self._request("DELETE", path, headers=headers)

    def close(self):
        """关闭会话"""
        if self.session:
            self.session.close()

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.close()

# 使用示例
if HAS_REQUESTS:
    """
# 创建客户端
client = HttpClient(
base_url="http://httpbin.org",
default_headers={"Authorization": "Bearer token123"},
timeout=10
)

# GET 请求
resp = client.get("/get", params={"page": 1})
if resp:
data = resp.json()
print(data)

# POST 请求
resp = client.post("/post", json_data={"name": "张三"})
if resp:
print(resp.json())

# 使用上下文管理器
with HttpClient("http://httpbin.org") as client:
resp = client.get("/get")
if resp:
print(resp.status_code)
"""
    pass


# ============================================================
# 四、Flask - 轻量级 Web 框架
# ============================================================

# --- 4.1 Flask 简介 ---
"""
Flask 是 Python 最流行的轻量级 Web 框架

特点:
- 轻量灵活，核心只包含路由和模板
- 丰富的扩展生态 (Flask-SQLAlchemy, Flask-Login 等)
- 适合中小型项目和 API 服务
- 内置开发服务器和调试器

安装: pip install flask

核心概念:
- 路由 (Routing): URL 到函数的映射
- 视图函数 (View Function): 处理请求并返回响应
- 模板 (Template): Jinja2 渲染 HTML
- 请求对象 (Request): 获取请求信息
- 响应对象 (Response): 构建响应
"""

# 尝试导入 Flask
try:
    from flask import (
        Flask, request, jsonify, render_template_string,
        redirect, url_for, session, g, abort,
        send_file, make_response, flash, Blueprint
    )
    HAS_FLASK = True
except ImportError:
    HAS_FLASK = False
    print("\n[提示] Flask 未安装，请运行: pip install flask")
    print("以下 Flask 示例代码仅供参考\n")

# --- 4.2 Flask 最小应用 ---
if HAS_FLASK:
    # 创建 Flask 应用
    app = Flask(__name__)
    app.config["SECRET_KEY"] = "dev-secret-key"

    # 定义路由 - 根路径
    @app.route("/")
    def index():
        """首页路由"""
        return jsonify({
            "message": "Hello, Flask!",
            "status": "running"
        })

    # 带参数的路由
    @app.route("/user/<username>")
    def show_user(username):
        """路径参数路由"""
        return jsonify({"username": username})

    # 指定 HTTP 方法
    @app.route("/api/data", methods=["GET", "POST"])
    def data_handler():
        """GET 和 POST 都处理的路由"""
        if request.method == "GET":
            return jsonify({"method": "GET", "data": "获取数据"})
        elif request.method == "POST":
            data = request.get_json()
            return jsonify({"method": "POST", "received": data})

    # 带类型转换的路径参数
    @app.route("/post/<int:post_id>")
    def show_post(post_id):
        """整数类型路径参数"""
        return jsonify({"post_id": post_id, "title": "示例文章"})

    # 注意: 实际运行需要调用 app.run()
    # app.run(host="0.0.0.0", port=5000, debug=True)

# --- 4.3 Flask 请求对象 ---
if HAS_FLASK:
    @app.route("/demo/request", methods=["GET", "POST"])
    def demo_request():
        """演示 Flask 请求对象的各种属性"""
        # 请求方法
        method = request.method # GET, POST, ...

        # GET 查询参数
        page = request.args.get("page", "1") # 查询参数 page
        size = request.args.get("size", type=int) # 带类型转换

        # POST 表单数据
        form_name = request.form.get("name") # 表单字段

        # JSON 数据
        json_data = request.get_json(silent=True) # 静默模式（非 JSON 时返回 None）

        # 请求头
        content_type = request.headers.get("Content-Type")
        auth = request.headers.get("Authorization")
        user_agent = request.headers.get("User-Agent")

        # Cookie
        session_id = request.cookies.get("session_id")

        # 文件上传
        # file = request.files.get("file")
        # if file:
        # file.save("/uploads/" + file.filename)

        # 客户端信息
        remote_addr = request.remote_addr # 客户端 IP

        # URL 信息
        path = request.path # 请求路径
        full_path = request.full_path # 含查询参数

        return jsonify({
            "method": method,
            "args": {"page": page, "size": size},
            "form": {"name": form_name},
            "json": json_data,
            "headers": {
            "Content-Type": content_type,
            "Authorization": auth
            },
            "remote_addr": remote_addr,
            "path": path
        })

# --- 4.4 Flask 响应构建 ---
if HAS_FLASK:
    @app.route("/demo/responses")
    def demo_responses():
        """演示不同的响应方式"""
        # 1. 直接返回字符串（自动转为 HTML 响应）
        # return "Hello World"

        # 2. 返回 JSON
        # return jsonify({"key": "value"})

        # 3. 返回模板渲染
        # return render_template_string("<h1>{{ title }}</h1>", title="Hello")

        # 4. 自定义状态码
        # return jsonify({"error": "Not Found"}), 404

        # 5. 自定义响应头
        # return jsonify({"data": "ok"}), 200, {"X-Custom-Header": "value"}

        # 6. 使用 make_response 完全控制响应
        resp = make_response(jsonify({"data": "custom response"}))
        resp.status_code = 200
        resp.headers["X-Powered-By"] = "Flask"
        resp.headers["X-Response-Time"] = "0.05s"
        return resp

    @app.route("/demo/redirect")
    def demo_redirect():
        """重定向示例"""
        # 重定向到指定 URL
        # return redirect("https://www.example.com")

        # 重定向到视图函数（通过 endpoint 名称）
        return redirect(url_for("index"))

    @app.route("/demo/abort")
    def demo_abort():
        """中止请求并返回错误"""
        # 直接返回 404
        # abort(404)

        # 自定义错误消息
        abort(400, description="参数不合法")

# --- 4.5 Flask 路由进阶 ---
if HAS_FLASK:
    # 路由装饰器参数
    @app.route("/items/", methods=["GET"], endpoint="items_list")
    def items_list():
        """列表接口 - endpoint 指定路由名称"""
        return jsonify({"items": [], "total": 0})

    # 多 URL 映射到同一视图
    @app.route("/hello")
    @app.route("/hi")
    def hello():
        """多个路由指向同一函数"""
        return jsonify({"message": "Hello!"})

    # 带尾斜杠的路由（/docs/ 和 /docs 都匹配）
    @app.route("/docs/", strict_slashes=False)
    def docs():
        """strict_slashes=False 允许有无尾斜杠都能访问"""
        return jsonify({"docs": "API documentation"})

    # URL 构建
    @app.route("/demo/url_for")
    def demo_url_for():
        """url_for 构建 URL"""
        # 通过 endpoint 名称构建 URL
        url1 = url_for("index") # /
        url2 = url_for("show_user", username="zhangsan") # /user/zhangsan
        url3 = url_for("items_list", page=2, _external=True) # 完整 URL

        return jsonify({
            "url1": url1,
            "url2": url2,
            "url3": url3
        })

# --- 4.6 Flask 模板渲染 ---
if HAS_FLASK:
    # 使用 render_template_string 内联渲染
    @app.route("/template/string")
    def template_string_demo():
        """内联模板渲染"""
        template = """
<!DOCTYPE html>
<html>
<head><title>{{ title }}</title></head>
<body>
<h1>{{ title }}</h1>
<p>用户: {{ user.name }}</p>
<p>年龄: {{ user.age }}</p>
<ul>
{% for skill in user.skills %}
<li>{{ skill }}</li>
{% endfor %}
</ul>
</body>
</html>
"""
        user = {
            "name": "张三",
            "age": 25,
            "skills": ["Python", "Flask", "SQL"]
        }
        return render_template_string(template, title="用户信息", user=user)

    # 使用 render_template 从文件加载模板
    # 模板文件需放在 templates/ 目录下
    """
@app.route("/template/file")
def template_file_demo():
return render_template("user.html", user=user)
"""
# --- 4.7 Flask 错误处理 ---
if HAS_FLASK:
    # 自定义错误处理器
    @app.errorhandler(404)
    def not_found_error(error):
        """404 错误处理器"""
        return jsonify({"error": "Not Found", "code": 404}), 404

    @app.errorhandler(500)
    def internal_error(error):
        """500 错误处理器"""
        return jsonify({"error": "Internal Server Error", "code": 500}), 500

    @app.errorhandler(400)
    def bad_request_error(error):
        """400 错误处理器"""
        return jsonify({
            "error": "Bad Request",
            "code": 400,
            "message": str(error.description)
        }), 400

    # 全局异常处理
    @app.errorhandler(Exception)
    def handle_exception(e):
        """捕获未处理的异常"""
        if isinstance(e, (404, 400, 500)):
            return  # 让上面的处理器处理
        # 记录错误日志
        # app.logger.error(f"Unhandled exception: {e}", exc_info=True)
        return jsonify({"error": "Server Error", "message": str(e)}), 500

# --- 4.8 Flask 中间件（before/after request） ---
if HAS_FLASK:
    import time as _time

    # 请求前钩子
    @app.before_request
    def before_request_handler():
        """每个请求处理前执行"""
        # 记录请求开始时间
        g.start_time = _time.time()

        # 认证检查（排除登录接口）
        # if request.endpoint != "login" and not session.get("user_id"):
        #     return jsonify({"error": "请先登录"}), 401

    # 请求后钩子
    @app.after_request
    def after_request_handler(response):
        """每个请求处理后执行"""
        # 计算响应时间
        if hasattr(g, "start_time"):
            elapsed = _time.time() - g.start_time
            response.headers["X-Response-Time"] = "{:.3f}s".format(elapsed)

        # 添加 CORS 头
        response.headers["Access-Control-Allow-Origin"] = "*"
        response.headers["Access-Control-Allow-Methods"] = "GET, POST, PUT, DELETE, OPTIONS"
        response.headers["Access-Control-Allow-Headers"] = "Content-Type, Authorization"

        return response

    # 请求 teardown 钩子（无论是否异常都执行）
    @app.teardown_request
    def teardown_request_handler(exception):
        """请求结束后执行（清理资源）"""
        # 关闭数据库连接等
        # if hasattr(g, "db"):
        #     g.db.close()
        pass

# --- 4.9 Flask Blueprint（蓝图）---
if HAS_FLASK:
    # 创建蓝图（模块化路由）
    api_bp = Blueprint("api", __name__, url_prefix="/api/v1")

    @api_bp.route("/users", methods=["GET"])
    def api_users():
        """API 蓝图 - 用户列表"""
        users = [
            {"id": 1, "name": "张三", "email": "zhangsan@example.com"},
            {"id": 2, "name": "李四", "email": "lisi@example.com"}
        ]
        return jsonify({"data": users, "total": len(users)})

    @api_bp.route("/users/<int:user_id>", methods=["GET"])
    def api_user_detail(user_id):
        """API 蓝图 - 用户详情"""
        user = {"id": user_id, "name": "张三", "email": "zhangsan@example.com"}
        return jsonify({"data": user})

    @api_bp.route("/users", methods=["POST"])
    def api_create_user():
        """API 蓝图 - 创建用户"""
        data = request.get_json()
        # 实际应验证并保存到数据库
        return jsonify({"data": data, "message": "用户创建成功"}), 201

    # 注册蓝图
    # app.register_blueprint(api_bp)

    # 蓝图的好处:
    # 1. 模块化组织路由
    # 2. 统一 URL 前缀
    # 3. 可复用于多个应用

# --- 4.10 Flask 配置管理 ---
if HAS_FLASK:
    # 方式1: 字典配置
    app.config["DEBUG"] = True
    app.config["SECRET_KEY"] = "dev-secret-key"
    app.config["JSON_AS_ASCII"] = False  # 允许中文 JSON

    # 方式2: from_object（从类加载）
    class Config(object):
        DEBUG = True
        SECRET_KEY = "my-secret-key"
        SQLALCHEMY_DATABASE_URI = "sqlite:///app.db"
        SQLALCHEMY_TRACK_MODIFICATIONS = False
        SESSION_COOKIE_HTTPONLY = True
        SESSION_COOKIE_SECURE = False

    # app.config.from_object(Config)

    # 方式3: 从环境变量加载
    import os
    app.config["DATABASE_URL"] = os.environ.get("DATABASE_URL", "sqlite:///app.db")

    # 方式4: 从文件加载
    # app.config.from_pyfile("config.py")

    # 方式5: 从环境变量前缀加载
    # app.config.from_envvar("APP_SETTINGS")

print("\n[Flask] 示例代码定义完成（需要安装 Flask 并运行 app.run() 启动服务）")

# ============================================================
# 五、Flask 进阶 - 模板、表单、数据库
# ============================================================

# --- 5.1 Jinja2 模板语法详解 ---
if HAS_FLASK:
    # Jinja2 是 Flask 的默认模板引擎
    # 模板文件放在 templates/ 目录下

    # 变量输出
    TEMPLATE_VAR = """
    <h1>{{ title }}</h1>
    <p>用户名: {{ user.name }}</p>
    <p>分数: {{ user.score if user.score else '无' }}</p>
    """

    # 条件判断
    TEMPLATE_CONDITION = """
    {% if user.is_admin %}
        <span class="badge">管理员</span>
    {% elif user.is_vip %}
        <span class="badge">VIP</span>
    {% else %}
        <span class="badge">普通用户</span>
    {% endif %}
    """

    # 循环
    TEMPLATE_LOOP = """
    <ul>
    {% for item in items %}
        <li>{{ loop.index }}. {{ item.name }} - {{ item.price }}元
            {% if not loop.last %},{% endif %}
        </li>
    {% else %}
        <li>暂无数据</li>
    {% endfor %}
    </ul>

    {# loop 对象属性:
       loop.index     - 当前迭代（1开始）
       loop.index0    - 当前迭代（0开始）
       loop.first     - 是否第一个
       loop.last      - 是否最后一个
       loop.length    - 总长度
       loop.revindex  - 从末尾开始的索引（1开始）
       loop.cycle     - 循环切换值
    #}
    """

    # 过滤器
    TEMPLATE_FILTER = """
    {# 内置过滤器 #}
    {{ name | upper }}          {# 转大写 #}
    {{ name | lower }}          {# 转小写 #}
    {{ name | capitalize }}     {# 首字母大写 #}
    {{ name | trim }}          {# 去空格 #}
    {{ text | truncate(50) }}   {# 截断 #}
    {{ price | round(2) }}     {# 保留2位小数 #}
    {{ items | length }}        {# 长度 #}
    {{ tags | join(', ') }}    {# 拼接 #}
    {{ data | tojson }}         {# 转 JSON #}
    {{ name | default('匿名') }}  {# 默认值 #}

    {# 链式过滤器 #}
    {{ name | trim | upper | default('匿名') }}
    """

    # 宏（类似函数）
    TEMPLATE_MACRO = """
    {% macro render_field(name, label, value='', type='text') %}
    <div class="form-group">
        <label for="{{ name }}">{{ label }}</label>
        <input type="{{ type }}" id="{{ name }}" name="{{ name }}" value="{{ value }}">
    </div>
    {% endmacro %}

    {# 使用宏 #}
    {{ render_field('username', '用户名') }}
    {{ render_field('email', '邮箱', type='email') }}
    {{ render_field('age', '年龄', type='number') }}
    """

    # 模板继承
    TEMPLATE_EXTEND = """
    {# base.html 基础模板 #}
    <!DOCTYPE html>
    <html>
    <head>
        <title>{% block title %}默认标题{% endblock %}</title>
    </head>
    <body>
        <nav>{% block nav %}导航栏{% endblock %}</nav>
        <main>{% block content %}{% endblock %}</main>
        <footer>{% block footer %}页脚{% endblock %}</footer>
    </body>
    </html>

    {# child.html 子模板 #}
    {% extends "base.html" %}
    {% block title %}用户列表{% endblock %}
    {% block content %}
        <h1>用户列表</h1>
        {% for user in users %}
            <p>{{ user.name }}</p>
        {% endfor %}
    {% endblock %}
    """

    # 包含其他模板
    TEMPLATE_INCLUDE = """
    {# header.html #}
    <header>网站头部</header>

    {# main.html #}
    {% include "header.html" %}
    <main>内容</main>
    {% include "footer.html" with context %}
    """

    # 测试模板渲染
    @app.route("/template/demo")
    def template_demo():
        items = [
            {"name": "商品A", "price": 99.5},
            {"name": "商品B", "price": 199.0},
            {"name": "商品C", "price": 49.9}
        ]
        return render_template_string(TEMPLATE_LOOP, items=items)

# --- 5.2 Flask-WTF 表单处理 ---
if HAS_FLASK:
    # Flask-WTF 是 Flask 的表单处理扩展
    # 安装: pip install flask-wtf
    try:
        from flask_wtf import FlaskForm
        from wtforms import (
            StringField, PasswordField, IntegerField,
            SelectField, TextAreaField, BooleanField,
            SubmitField, FileField
        )
        from wtforms.validators import (
            DataRequired, Email, Length, EqualTo,
            NumberRange, Optional, Regexp
        )
        HAS_WTF = True
    except ImportError:
        HAS_WTF = False

    if HAS_WTF:
        class LoginForm(FlaskForm):
            """登录表单"""
            username = StringField(
                "用户名",
                validators=[
                    DataRequired(message="用户名不能为空"),
                    Length(min=3, max=20, message="用户名长度3-20字符")
                ]
            )
            password = PasswordField(
                "密码",
                validators=[
                    DataRequired(message="密码不能为空"),
                    Length(min=6, max=50, message="密码长度6-50字符")
                ]
            )
            remember = BooleanField("记住我", default=False)
            submit = SubmitField("登录")

        class RegistrationForm(FlaskForm):
            """注册表单"""
            username = StringField(
                "用户名",
                validators=[
                    DataRequired(),
                    Length(min=3, max=20),
                    Regexp(r'^[a-zA-Z0-9_]+$', message="只能包含字母、数字、下划线")
                ]
            )
            email = StringField(
                "邮箱",
                validators=[
                    DataRequired(),
                    Email(message="邮箱格式不正确")
                ]
            )
            age = IntegerField(
                "年龄",
                validators=[
                    Optional(),
                    NumberRange(min=18, max=120, message="年龄范围18-120")
                ]
            )
            city = SelectField(
                "城市",
                choices=[
                    ("beijing", "北京"),
                    ("shanghai", "上海"),
                    ("guangzhou", "广州")
                ]
            )
            bio = TextAreaField("个人简介", validators=[Optional()])
            password = PasswordField(
                "密码",
                validators=[DataRequired(), Length(min=6, max=50)]
            )
            confirm_password = PasswordField(
                "确认密码",
                validators=[
                    DataRequired(),
                    EqualTo("password", message="两次密码必须一致")
                ]
            )
            avatar = FileField("头像")
            submit = SubmitField("注册")

        # 使用表单
        @app.route("/login", methods=["GET", "POST"])
        def login():
            """登录页面"""
            form = LoginForm()
            if form.validate_on_submit():  # POST 且验证通过
                username = form.username.data
                password = form.password.data
                remember = form.remember.data
                # 验证用户名密码...
                # session["user_id"] = user.id
                flash("登录成功", "success")
                return redirect(url_for("index"))
            return render_template_string(
                """
                <form method="post">
                    {{ form.hidden_tag() }}
                    {{ form.username.label }} {{ form.username() }}
                    {{ form.password.label }} {{ form.password() }}
                    {{ form.remember() }} {{ form.remember.label }}
                    {{ form.submit() }}
                </form>
                """,
                form=form
            )
    else:
        print("[提示] Flask-WTF 未安装，表单示例仅展示代码")

# --- 5.3 Flask-SQLAlchemy 数据库集成 ---
if HAS_FLASK:
    # Flask-SQLAlchemy 是 Flask 的 ORM 扩展
    # 安装: pip install flask-sqlalchemy
    try:
        from flask_sqlalchemy import SQLAlchemy
        HAS_SQLALCHEMY = True
    except ImportError:
        HAS_SQLALCHEMY = False

    if HAS_SQLALCHEMY:
        # 配置数据库
        # app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///app.db"
        # app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

        # db = SQLAlchemy(app)

        # 定义模型
        """
        class User(db.Model):
            # 用户模型
            __tablename__ = "users"

            id = db.Column(db.Integer, primary_key=True)
            username = db.Column(db.String(80), unique=True, nullable=False)
            email = db.Column(db.String(120), unique=True, nullable=False)
            age = db.Column(db.Integer, default=0)
            is_active = db.Column(db.Boolean, default=True)
            created_at = db.Column(db.DateTime, default=datetime.utcnow)

            # 关联关系
            posts = db.relationship("Post", backref="author", lazy="dynamic")

            def __repr__(self):
                return f"<User {self.username}>"

        class Post(db.Model):
            # 文章模型
            __tablename__ = "posts"

            id = db.Column(db.Integer, primary_key=True)
            title = db.Column(db.String(200), nullable=False)
            content = db.Column(db.Text)
            author_id = db.Column(db.Integer, db.ForeignKey("users.id"))
            published = db.Column(db.Boolean, default=False)
            created_at = db.Column(db.DateTime, default=datetime.utcnow)
        """

        # CRUD 操作示例
        """
        # 创建
        user = User(username="zhangsan", email="zhangsan@example.com", age=25)
        db.session.add(user)
        db.session.commit()

        # 查询
        user = User.query.filter_by(username="zhangsan").first()
        users = User.query.filter(User.age >= 18).order_by(User.created_at.desc()).all()

        # 分页查询
        page = request.args.get("page", 1, type=int)
        per_page = 10
        pagination = User.query.paginate(page=page, per_page=per_page, error_out=False)
        users = pagination.items

        # 更新
        user.age = 26
        db.session.commit()

        # 删除
        db.session.delete(user)
        db.session.commit()

        # 原生 SQL
        result = db.session.execute("SELECT * FROM users WHERE age > :age", {"age": 20})
        for row in result:
            print(row)
        """
        pass
    else:
        print("[提示] Flask-SQLAlchemy 未安装，ORM 示例仅展示代码")

# --- 5.4 Flask 原生 SQLite 数据库操作 ---
if HAS_FLASK:
    import sqlite3

    # 数据库连接函数
    def get_db():
        """获取数据库连接（存储到 g 对象）"""
        if not hasattr(g, "db"):
            g.db = sqlite3.connect("app.db")
            g.db.row_factory = sqlite3.Row  # 返回类似字典的行对象
        return g.db

    # 请求数据库关闭
    @app.teardown_appcontext
    def close_db(exception=None):
        """应用上下文结束后关闭数据库"""
        if hasattr(g, "db"):
            g.db.close()

    # 初始化数据库
    def init_db():
        """创建数据库表"""
        conn = sqlite3.connect("app.db")
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                email TEXT UNIQUE NOT NULL,
                age INTEGER DEFAULT 0,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS posts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                content TEXT,
                author_id INTEGER,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (author_id) REFERENCES users (id)
            );
        """)
        conn.commit()
        conn.close()

    # 使用原生 SQLite 的路由
    @api_bp.route("/sqlite/users", methods=["GET"])
    def sqlite_users():
        """查询用户列表"""
        db = get_db()
        users = db.execute("SELECT * FROM users ORDER BY id DESC").fetchall()
        return jsonify({
            "data": [dict(user) for user in users],
            "total": len(users)
        })

    @api_bp.route("/sqlite/users", methods=["POST"])
    def sqlite_create_user():
        """创建用户"""
        data = request.get_json()
        if not data or not data.get("username") or not data.get("email"):
            return jsonify({"error": "用户名和邮箱不能为空"}), 400

        db = get_db()
        try:
            db.execute(
                "INSERT INTO users (username, email, age) VALUES (?, ?, ?)",
                (data["username"], data["email"], data.get("age", 0))
            )
            db.commit()
        except sqlite3.IntegrityError as e:
            return jsonify({"error": "用户名或邮箱已存在", "detail": str(e)}), 409

        user = db.execute(
            "SELECT * FROM users WHERE username = ?", (data["username"],)
        ).fetchone()
        return jsonify({"data": dict(user), "message": "创建成功"}), 201

# --- 5.5 Flask Session 与 Cookie ---
if HAS_FLASK:
    # Session（服务端会话）
    @app.route("/session/set/<key>/<value>")
    def set_session(key, value):
        """设置 Session"""
        session[key] = value
        return jsonify({"message": "Session 已设置", "key": key, "value": value})

    @app.route("/session/get/<key>")
    def get_session_value(key):
        """获取 Session"""
        value = session.get(key)
        return jsonify({"key": key, "value": value})

    @app.route("/session/clear")
    def clear_session():
        """清除所有 Session"""
        session.clear()
        return jsonify({"message": "Session 已清除"})

    # Cookie（客户端）
    @app.route("/cookie/set")
    def set_cookie():
        """设置 Cookie"""
        resp = make_response(jsonify({"message": "Cookie 已设置"}))
        # 设置 Cookie（最大存活时间 3600 秒）
        resp.set_cookie("username", "zhangsan", max_age=3600, httponly=True)
        # 安全 Cookie（HTTPS 时设置）
        # resp.set_cookie("token", "abc123", max_age=3600, secure=True, samesite="Lax")
        return resp

    @app.route("/cookie/get")
    def get_cookie():
        """读取 Cookie"""
        username = request.cookies.get("username")
        return jsonify({"username": username})

# --- 5.6 Flask 文件上传 ---
if HAS_FLASK:
    import os

    # 文件上传路由
    @app.route("/upload", methods=["POST"])
    def upload_file():
        """文件上传"""
        if "file" not in request.files:
            return jsonify({"error": "未选择文件"}), 400

        file = request.files["file"]

        # 检查文件名是否为空
        if file.filename == "":
            return jsonify({"error": "文件名为空"}), 400

        # 安全地保存文件
        from werkzeug.utils import secure_filename
        filename = secure_filename(file.filename)

        # 创建上传目录
        upload_dir = os.path.join(app.root_path, "uploads")
        os.makedirs(upload_dir, exist_ok=True)

        # 保存文件
        file_path = os.path.join(upload_dir, filename)
        file.save(file_path)

        return jsonify({
            "message": "上传成功",
            "filename": filename,
            "size": os.path.getsize(file_path)
        }), 201

    # 文件下载路由
    @app.route("/download/<filename>")
    def download_file(filename):
        """文件下载"""
        from werkzeug.utils import secure_filename
        filename = secure_filename(filename)
        upload_dir = os.path.join(app.root_path, "uploads")
        file_path = os.path.join(upload_dir, filename)

        if not os.path.exists(file_path):
            abort(404)

        return send_file(
            file_path,
            as_attachment=True,
            download_name=filename
        )
# --- 5.7 Flask 日志记录 ---
if HAS_FLASK:
    import logging

    # 配置日志
    handler = logging.FileHandler("flask_app.log", encoding="utf-8")
    handler.setLevel(logging.INFO)
    formatter = logging.Formatter(
        "%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S"
    )
    handler.setFormatter(formatter)

    # 不重复添加 handler
    if not app.logger.handlers:
        app.logger.addHandler(handler)
    app.logger.setLevel(logging.INFO)

    # 在路由中使用日志
    @app.route("/demo/log")
    def demo_log():
        """演示日志记录"""
        app.logger.debug("调试信息")
        app.logger.info("用户访问了 /demo/log")
        app.logger.warning("这是一条警告")
        # app.logger.error("这是一条错误")
        return jsonify({"message": "日志已记录"})

# --- 5.8 Flask 测试 ---
if HAS_FLASK:
    # Flask 测试客户端
    # 在测试环境使用 test_client() 模拟请求

    def test_api():
        """Flask API 测试示例"""
        # 创建测试客户端
        client = app.test_client()

        # 测试 GET 请求
        response = client.get("/")
        assert response.status_code == 200
        data = response.get_json()
        assert data["message"] == "Hello, Flask!"

        # 测试 POST 请求
        response = client.post("/api/data", json={"name": "test"})
        assert response.status_code == 200

        # 测试带参数的请求
        response = client.get("/api/data?page=1&size=10")
        assert response.status_code == 200

        # 测试错误情况
        response = client.get("/nonexistent")
        assert response.status_code == 404

        print("[测试] 所有测试通过")

    # 注意: 测试时不要调用 app.run()
    # test_client() 不需要运行实际服务器

    # 使用 pytest 测试
    """
    # test_app.py
    import pytest
    from your_app import app

    @pytest.fixture
    def client():
        app.config["TESTING"] = True
        with app.test_client() as client:
            yield client

    def test_index(client):
        response = client.get("/")
        assert response.status_code == 200
    """
    pass

print("\n[Flask 进阶] 模板、表单、数据库示例定义完成")

# ============================================================
# 七、Django - 全栈 Web 框架
# ============================================================

# --- 7.1 Django 简介 ---
"""
Django 是 Python 最流行的全栈 Web 框架

特点:
  - "batteries included" 内置完整功能
  - MTV 架构 (Model-Template-View)
  - 强大的 ORM
  - 自动化 Admin 后台
  - 完善的认证系统
  - 中间件机制

安装: pip install django
创建项目: django-admin startproject myproject
创建应用: python manage.py startapp myapp

MTV 架构:
  Model (模型)     - 数据层，ORM 映射数据库
  Template (模板)  - 表现层，渲染 HTML
  View (视图)      - 控制层，处理请求和业务逻辑
"""

try:
    import django
    HAS_DJANGO = True
except ImportError:
    HAS_DJANGO = False
    print("\n[提示] Django 未安装，请运行: pip install django")
    print("以下 Django 示例代码仅供参考\n")

if HAS_DJANGO:
    # --- 7.2 Django 项目结构 ---
    """
    myproject/
    ├── manage.py              # 管理脚本
    ├── myproject/            # 项目配置包
    │   ├── __init__.py
    │   ├── settings.py        # 项目配置
    │   ├── urls.py            # 根 URL 路由
    │   ├── wsgi.py            # WSGI 部署入口
    │   └── asgi.py            # ASGI 部署入口
    ├── myapp/                # 应用模块
    │   ├── __init__.py
    │   ├── models.py          # 数据模型
    │   ├── views.py            # 视图函数
    │   ├── urls.py            # 应用路由
    │   ├── admin.py           # Admin 配置
    │   ├── forms.py           # 表单
    │   ├── serializers.py     # DRF 序列化
    │   └── tests.py           # 测试
    └── templates/            # HTML 模板
    """
    pass

# --- 7.3 Django URL 配置 ---
# urls.py
DJANGO_URLS = """
from django.urls import path, include
from django.contrib import admin

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/', include('myapp.urls')),
    path('api/auth/', include('rest_framework.urls')),
]
"""

# myapp/urls.py
DJANGO_APP_URLS = """
from django.urls import path
from . import views

app_name = 'myapp'

urlpatterns = [
    # 函数视图
    path('users/', views.user_list, name='user_list'),
    path('users/<int:user_id>/', views.user_detail, name='user_detail'),

    # 类视图
    path('posts/', views.PostListView.as_view(), name='post_list'),
    path('posts/<int:pk>/', views.PostDetailView.as_view(), name='post_detail'),

    # DRF 视图集
    path('articles/', include('myapp.article_urls')),
]
"""

# --- 7.4 Django 视图函数 ---
DJANGO_VIEWS_FUNC = """
from django.http import JsonResponse, HttpResponse, HttpRequest
from django.shortcuts import render, redirect, get_object_or_404
from django.views.decorators.http import require_http_methods
from django.contrib.auth.decorators import login_required
from .models import User, Post

# 函数视图
def user_list(request):
    \"\"\"用户列表\"\"\"
    users = User.objects.all()
    data = [{'id': u.id, 'name': u.name} for u in users]
    return JsonResponse({'data': data})

@require_http_methods(["GET", "POST"])
def user_detail(request, user_id):
    \"\"\"用户详情\"\"\"
    user = get_object_or_404(User, pk=user_id)
    if request.method == 'POST':
        # 处理 POST
        user.name = request.POST.get('name')
        user.save()
        return redirect('user_detail', user_id=user.id)
    return JsonResponse({'id': user.id, 'name': user.name})
"""

# --- 7.5 Django 类视图 ---
DJANGO_VIEWS_CLASS = """
from django.views import View
from django.views.generic import ListView, DetailView, CreateView
from django.contrib.auth.mixins import LoginRequiredMixin

class PostListView(ListView):
    \"\"\"文章列表视图\"\"\"
    model = Post
    template_name = 'post_list.html'
    context_object_name = 'posts'
    paginate_by = 10

    def get_queryset(self):
        # 过滤查询
        queryset = super().get_queryset()
        category = self.request.GET.get('category')
        if category:
            queryset = queryset.filter(category=category)
        return queryset

class PostDetailView(DetailView):
    \"\"\"文章详情视图\"\"\"
    model = Post
    template_name = 'post_detail.html'
    context_object_name = 'post'

class PostCreateView(LoginRequiredMixin, CreateView):
    \"\"\"创建文章\"\"\"
    model = Post
    fields = ['title', 'content', 'category']
    template_name = 'post_form.html'

    def form_valid(self, form):
        form.instance.author = self.request.user
        return super().form_valid(form)
"""

# --- 7.6 Django ORM 模型 ---
DJANGO_MODELS = """
from django.db import models
from django.contrib.auth.models import User

class Category(models.Model):
    \"\"\"分类\"\"\"
    name = models.CharField(max_length=100, verbose_name='分类名')
    slug = models.SlugField(unique=True)

    class Meta:
        verbose_name = '分类'
        verbose_name_plural = '分类'
        ordering = ['-name']

    def __str__(self):
        return self.name

class Post(models.Model):
    \"\"\"文章\"\"\"
    STATUS_CHOICES = [
        ('draft', '草稿'),
        ('published', '已发布'),
    ]

    title = models.CharField(max_length=200, verbose_name='标题')
    content = models.TextField(verbose_name='内容')
    author = models.ForeignKey(User, on_delete=models.CASCADE, related_name='posts')
    category = models.ForeignKey(Category, on_delete=models.SET_NULL, null=True, blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='draft')
    tags = models.ManyToManyField('Tag', blank=True)
    views = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['status']),
            models.Index(fields=['-created_at']),
        ]

    def __str__(self):
        return self.title

class Tag(models.Model):
    \"\"\"标签\"\"\"
    name = models.CharField(max_length=50, unique=True)

    def __str__(self):
        return self.name
"""

# --- 7.7 Django ORM 查询 ---
DJANGO_ORM_QUERIES = """
# 基础查询
users = User.objects.all()                        # 查询全部
user = User.objects.get(pk=1)                     # 精确查询单条
users = User.objects.filter(is_active=True)       # 过滤查询
users = User.objects.exclude(age=0)               # 排除
user = User.objects.first()                       # 第一条
count = User.objects.count()                      # 计数
exists = User.objects.filter(email='test@x.com').exists()  # 是否存在

# 条件查询
posts = Post.objects.filter(title__contains='Python')      # 包含
posts = Post.objects.filter(title__startswith='Django')     # 开头
posts = Post.objects.filter(title__endswith='Guide')        # 结尾
posts = Post.objects.filter(created_at__year=2024)          # 年份
posts = Post.objects.filter(views__gte=1000)                # 大于等于
posts = Post.objects.filter(author__username='admin')       # 关联查询
posts = Post.objects.filter(tags__name='Python')            # 多对多查询

# 排序
posts = Post.objects.order_by('-created_at')     # 降序
posts = Post.objects.order_by('title', '-views')  # 多字段排序

# 限制
posts = Post.objects.all()[:5]                    # 前5条 (切片)
posts = Post.objects.all()[5:10]                  # 第5-9条

# 聚合
from django.db.models import Count, Sum, Avg, Max, Min, Q
stats = Post.objects.aggregate(
    total=Count('id'),
    total_views=Sum('views'),
    avg_views=Avg('views'),
    max_views=Max('views')
)

# 分组
from django.db.models import Count
category_stats = Post.objects.values('category__name').annotate(
    count=Count('id')
)

# Q 对象 - 复杂查询
from django.db.models import Q
posts = Post.objects.filter(
    Q(title__icontains='Python') | Q(content__icontains='Python'),
    status='published'
)

# F 对象 - 引用字段
from django.db.models import F
Post.objects.filter(pk=1).update(views=F('views') + 1)  # 自增

# 事务
from django.db import transaction
with transaction.atomic():
    user = User.objects.create(name='test')
    Post.objects.create(title='test', author=user)

# 原生 SQL
from django.db import connection
with connection.cursor() as cursor:
    cursor.execute("SELECT * FROM users WHERE age > %s", [18])
    rows = cursor.fetchall()
"""
# --- 7.8 Django 中间件 ---
DJANGO_MIDDLEWARE = """
# 自定义中间件
class RequestTimingMiddleware:
    \"\"\"记录请求耗时\"\"\"

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        # 请求前
        import time
        start = time.time()

        response = self.get_response(request)

        # 请求后
        elapsed = time.time() - start
        response['X-Response-Time'] = f'{elapsed:.3f}s'
        return response

    def process_view(self, request, view_func, view_args, view_kwargs):
        # 视图执行前
        pass

    def process_exception(self, request, exception):
        # 视图抛异常时
        from django.http import JsonResponse
        return JsonResponse({'error': str(exception)}, status=500)

# settings.py 中注册
MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
    'myapp.middleware.RequestTimingMiddleware',  # 自定义
]
"""

# --- 7.9 Django Admin 配置 ---
DJANGO_ADMIN = """
from django.contrib import admin
from .models import Category, Post, Tag

# 简单注册
admin.site.register(Tag)

# 自定义 Admin
@admin.register(Post)
class PostAdmin(admin.ModelAdmin):
    list_display = ('title', 'author', 'category', 'status', 'views', 'created_at')
    list_filter = ('status', 'category', 'created_at')
    search_fields = ('title', 'content')
    prepopulated_fields = {'slug': ('title',)}
    date_hierarchy = 'created_at'
    ordering = ['-created_at']
    raw_id_fields = ('author',)
    filter_horizontal = ('tags',)

    # 分页
    list_per_page = 25

    # 字段分组
    fieldsets = (
        ('基本信息', {
            'fields': ('title', 'author', 'category')
        }),
        ('内容', {
            'fields': ('content', 'tags')
        }),
        ('状态', {
            'fields': ('status', 'views'),
            'classes': ('collapse',)
        }),
    )

    actions = ['make_published']

    def make_published(self, request, queryset):
        updated = queryset.update(status='published')
        self.message_user(request, f'{updated} 篇文章已发布')
    make_published.short_description = '发布选中文章'

# 内联
class PostInline(admin.TabularInline):
    model = Post
    extra = 3

@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'slug')
    inlines = [PostInline]
"""

# --- 7.10 Django 模板 ---
DJANGO_TEMPLATE = """
{# templates/post_list.html #}
{% extends 'base.html' %}
{% load static %}

{% block title %}文章列表{% endblock %}

{% block content %}
<h1>文章列表</h1>

<form method="get" class="search-form">
    <input type="text" name="q" value="{{ request.GET.q }}" placeholder="搜索...">
    <button type="submit">搜索</button>
</form>

<ul class="post-list">
{% for post in posts %}
    <li>
        <a href="{% url 'post_detail' post.pk %}">{{ post.title }}</a>
        <span class="date">{{ post.created_at|date:"Y-m-d" }}</span>
        <span class="views">{{ post.views }} 次浏览</span>
        {% if post.author == request.user %}
            <a href="{% url 'post_edit' post.pk %}">编辑</a>
        {% endif %}
    </li>
{% empty %}
    <li class="empty">暂无文章</li>
{% endfor %}
</ul>

{# 分页 #}
<div class="pagination">
    {% if page_obj.has_previous %}
        <a href="?page={{ page_obj.previous_page_number }}">上一页</a>
    {% endif %}

    <span>第 {{ page_obj.number }} / {{ page_obj.paginator.num_pages }} 页</span>

    {% if page_obj.has_next %}
        <a href="?page={{ page_obj.next_page_number }}">下一页</a>
    {% endif %}
</div>

<img src="{% static 'images/logo.png' %}" alt="Logo">
{% endblock %}
"""

# --- 7.11 Django REST Framework ---
DRF_EXAMPLE = """
# 安装: pip install djangorestframework

# serializers.py
from rest_framework import serializers
from .models import Post

class PostSerializer(serializers.ModelSerializer):
    author_name = serializers.CharField(source='author.username', read_only=True)

    class Meta:
        model = Post
        fields = ['id', 'title', 'content', 'author', 'author_name',
                  'status', 'views', 'created_at']
        read_only_fields = ['author', 'views', 'created_at']

# views.py
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from .models import Post
from .serializers import PostSerializer

class PostViewSet(viewsets.ModelViewSet):
    \"\"\"文章视图集 - 自动提供 CRUD\"\"\"
    queryset = Post.objects.all()
    serializer_class = PostSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        # 按状态过滤
        queryset = super().get_queryset()
        status = self.request.query_params.get('status')
        if status:
            queryset = queryset.filter(status=status)
        return queryset

    def perform_create(self, serializer):
        serializer.save(author=self.request.user)

    # 自定义 action
    @action(detail=True, methods=['post'])
    def publish(self, request, pk=None):
        post = self.get_object()
        post.status = 'published'
        post.save()
        return Response({'status': 'published'})

    @action(detail=False, methods=['get'])
    def popular(self, request):
        posts = self.get_queryset().filter(views__gte=1000)
        serializer = self.get_serializer(posts, many=True)
        return Response(serializer.data)

# urls.py
from rest_framework.routers import DefaultRouter
router = DefaultRouter()
router.register('posts', PostViewSet)
urlpatterns = router.urls
"""

print("\n[Django] 示例代码定义完成（需要安装 Django）")

# ============================================================
# 八、Jinja2 - 模板引擎
# ============================================================

# --- 8.1 Jinja2 独立使用 ---
try:
    from jinja2 import Environment, FileSystemLoader, DictLoader
    from jinja2 import Template, select_autoescape
    HAS_JINJA = True
except ImportError:
    HAS_JINJA = False
# 如果 Flask 已安装，jinja2 一定可用
if HAS_FLASK:
    from jinja2 import Environment, FileSystemLoader, DictLoader
    from jinja2 import Template, select_autoescape
    HAS_JINJA = True
else:
    print("\n[提示] Jinja2 未安装，请运行: pip install jinja2")

if HAS_JINJA:
    # 从字符串创建模板
    template_str = "Hello, {{ name }}! You are {{ age }} years old."
    template = Template(template_str)
    result = template.render(name="张三", age=25)
    print(f"\n[Jinja2] {result}")

    # 从字典加载器创建
    templates_dict = {
        "layout.html": "<html><body>{% block content %}{% endblock %}</body></html>",
        "page.html": "{% extends 'layout.html' %}{% block content %}<h1>{{ title }}</h1>{% endblock %}"
    }
    env = Environment(loader=DictLoader(templates_dict))
    tmpl = env.get_template("page.html")
    print(f"[Jinja2] {tmpl.render(title='Hello Jinja2')}")

    # 从文件系统加载
    # env = Environment(
    # loader=FileSystemLoader("templates"),
    # autoescape=select_autoescape(["html", "xml"])
    # )
    # template = env.get_template("index.html")
    # result = template.render(title="首页", items=[...])

# --- 8.2 Jinja2 高级特性 ---
JINJA2_ADVANCED = """
{# 1. 自定义过滤器 #}
{% set reversed_name = name | reverse %}

{# 2. set 赋值 #}
{% set greeting = "Hello, " + name %}
{% set is_admin = user.role == 'admin' %}

{# 3. with 块级作用域 #}
{% with messages = get_flashed_messages() %}
{% if messages %}
<ul>
{% for msg in messages %}
<li>{{ msg }}</li>
{% endfor %}
</ul>
{% endif %}
{% endwith %}

{# 4. 全局变量/函数 #}
{# 在 Environment 中定义 #}
{# env.globals['now'] = datetime.now #}
{# {{ now() }} #}

{# 5. 自定义过滤器 #}
{# env.filters['datetime'] = lambda dt: dt.strftime('%Y-%m-%d %H:%M') #}
{# {{ user.created_at | datetime }} #}

{# 6. do 扩展（修改变量） #}
{# 需要 jinja2.ext.do 扩展 #}
{% set items = [] %}
{% for item in source %}
{% do items.append(item) %}
{% endfor %}

{# 7. 国际化 (i18n) #}
{# 需要 jinja2.ext.i18n 扩展 #}
{% trans %}Hello, World!{% endtrans %}
{% trans name=user.name %}Hello, {{ name }}!{% endtrans %}
"""

# --- 8.3 注册自定义过滤器 ---
if HAS_JINJA:
    def register_jinja_filters(env):
        """注册自定义 Jinja2 过滤器"""

        @env.filter
        def format_currency(value, symbol="\u00a5"):
            """格式化货币"""
            return "{}{:.2f}".format(symbol, value)

        @env.filter
        def truncate_chars(value, length=50, suffix="..."):
            """截断字符串到指定长度"""
            if len(value) <= length:
                return value
            return value[:length] + suffix

        @env.filter
        def format_date(value, fmt="%Y-%m-%d %H:%M"):
            """格式化日期"""
            from datetime import datetime
            if isinstance(value, datetime):
                return value.strftime(fmt)
            return str(value)

        return env

    # 注册全局函数
    def register_jinja_globals(env):
        """注册全局变量和函数"""

        def now_str(fmt="%Y-%m-%d %H:%M:%S"):
            """当前时间字符串"""
            from datetime import datetime
            return datetime.now().strftime(fmt)

        env.globals["now_str"] = now_str
        return env


# ============================================================
# 九、RESTful API 设计
# ============================================================

# --- 9.1 REST 原则 ---
"""
REST (Representational State Transfer) 架构风格

六大原则:
1. 客户端-服务器分离
2. 无状态 - 每个请求包含所有必要信息
3. 可缓存 - 响应应标识是否可缓存
4. 统一接口 - 资源 URI + HTTP 方法
5. 分层系统 - 客户端不知道是否直接连服务器
6. 按需代码 (可选) - 服务器可发送可执行代码

资源 URI 设计:
GET /api/v1/users 获取用户列表
GET /api/v1/users/:id 获取单个用户
POST /api/v1/users 创建用户
PUT /api/v1/users/:id 完整更新用户
PATCH /api/v1/users/:id 部分更新用户
DELETE /api/v1/users/:id 删除用户

嵌套资源:
GET /api/v1/users/:id/posts 用户的文章列表
POST /api/v1/users/:id/posts 为用户创建文章
GET /api/v1/users/:id/posts/:pid 用户的单篇文章
"""

# --- 9.2 REST API 统一响应格式 ---
class ApiResponse(object):
    """REST API 统一响应格式"""

    @staticmethod
    def success(data=None, message="success", code=200):
        """成功响应"""
        return {
            "ok": True,
            "code": 1,
            "data": data,
            "message": message,
            "errType": 0,
            "errCode": "",
            "errMsg": ""
        }

    @staticmethod
    def fail(message="failed", err_code="BUSINESS_ERROR", code=400):
        """业务错误响应"""
        return {
            "ok": False,
            "code": 0,
            "data": None,
            "message": message,
            "errType": 0,
            "errCode": err_code,
            "errMsg": message
        }

    @staticmethod
    def system_error(message="system error", err_code="SYSTEM_ERROR"):
        """系统错误响应"""
        return {
            "ok": False,
            "code": 0,
            "data": None,
            "message": message,
            "errType": 1,
            "errCode": err_code,
            "errMsg": message
        }

    @staticmethod
    def paginated(items, total, page, per_page):
        """分页响应"""
        import math
        return {
            "ok": True,
            "code": 1,
            "data": {
                "items": items,
                "total": total,
                "page": page,
                "per_page": per_page,
                "total_pages": math.ceil(total / per_page) if per_page > 0 else 0
            }
        }

# 使用示例
print("\n[REST API] 统一响应格式示例:")
print(ApiResponse.success({"id": 1, "name": "张三"}))
print(ApiResponse.fail("用户不存在", "USER_NOT_FOUND"))
print(ApiResponse.paginated([{"id": 1}, {"id": 2}], 100, 1, 10))

# --- 9.3 API 分页、过滤、排序 ---
class QueryParams(object):
    """API 查询参数解析器"""

    def __init__(self, request_args=None):
        """初始化查询参数

Args:
request_args: 字典形式的查询参数
"""
        self._args = request_args or {}

    @property
    def page(self):
        """页码（从 1 开始）"""
        try:
            page = int(self._args.get("page", "1"))
            return max(1, page)
        except (ValueError, TypeError):
            return 1

    @property
    def per_page(self):
        """每页数量"""
        try:
            per_page = int(self._args.get("per_page", self._args.get("size", "10")))
            return max(1, min(100, per_page)) # 限制最大 100
        except (ValueError, TypeError):
            return 10

    @property
    def sort(self):
        """排序字段"""
        return self._args.get("sort", "id")

    @property
    def order(self):
        """排序方向"""
        return self._args.get("order", "desc").lower()

    @property
    def search(self):
        """搜索关键词"""
        return self._args.get("q", self._args.get("search", "")).strip()

    @property
    def filters(self):
        """过滤参数（除分页排序搜索外的其他参数）"""
        exclude = {"page", "per_page", "size", "sort", "order", "q", "search"}
        return {k: v for k, v in self._args.items() if k not in exclude}

    @property
    def offset(self):
        """数据库偏移量"""
        return (self.page - 1) * self.per_page

    def to_dict(self):
        """转字典"""
        return {
            "page": self.page,
            "per_page": self.per_page,
            "sort": self.sort,
            "order": self.order,
            "search": self.search,
            "filters": self.filters,
            "offset": self.offset
        }

# 使用示例
params = QueryParams({"page": "2", "per_page": "5", "sort": "name", "order": "asc", "q": "张", "status": "active"})
print(f"\n[查询参数] {params.to_dict()}")

# --- 9.4 API 版本控制 ---
"""
API 版本控制策略:

1. URI 路径版本（最常用）:
/api/v1/users
/api/v2/users

2. 查询参数版本:
/api/users?version=1
/api/users?version=2

3. 请求头版本:
Accept: application/vnd.api+json;version=1

4. 自定义请求头:
X-API-Version: 1
"""

API_VERSIONING = """
# Flask 实现 URI 版本控制
from flask import Blueprint

v1_bp = Blueprint('api_v1', __name__, url_prefix='/api/v1')
v2_bp = Blueprint('api_v2', __name__, url_prefix='/api/v2')

@v1_bp.route('/users')
def v1_users():
# V1 版本返回简单数据
return jsonify({'data': [{'id': 1, 'name': '张三'}]})

@v2_bp.route('/users')
def v2_users():
# V2 版本返回更多字段
return jsonify({'data': [{'id': 1, 'name': '张三', 'email': 'zs@ex.com', 'age': 25}]})

app.register_blueprint(v1_bp)
app.register_blueprint(v2_bp)
"""
# --- 9.5 API 限流 ---
API_RATE_LIMIT = """
# Flask 限流实现
from collections import defaultdict
from time import time

class RateLimiter:
\"\"\"简单的令牌桶限流器\"\"\"

def __init__(self, max_requests=60, window_seconds=60):
self.max_requests = max_requests
self.window = window_seconds
self._requests = defaultdict(list) # {ip: [timestamps]}

def is_allowed(self, ip):
\"\"\"检查是否允许请求\"\"\"
now = time()
# 清除过期记录
self._requests[ip] = [ts for ts in self._requests[ip] if now - ts < self.window]

if len(self._requests[ip]) >= self.max_requests:
return False

self._requests[ip].append(now)
return True

limiter = RateLimiter(max_requests=100, window_seconds=60)

@app.before_request
def rate_limit():
ip = request.remote_addr
if not limiter.is_allowed(ip):
return jsonify({'error': '请求过于频繁', 'code': 429}), 429
"""


# ============================================================
# 十、WebSocket 实时通信
# ============================================================

# --- 10.1 WebSocket 原理 ---
"""
WebSocket 协议特点:
- 全双工通信（双向同时通信）
- 基于TCP的长连接
- 握手阶段使用 HTTP Upgrade
- 数据帧轻量，开销小
- 服务端可主动推送

适用场景:
- 实时聊天
- 股票/行情推送
- 在线协作
- 实时通知
- 多人游戏

与 HTTP 的区别:
HTTP: 客户端 → 请求 → 服务端 → 响应 （单向）
WS: 客户端 ↔ 消息 ↔ 服务端 （双向）
"""

# --- 10.2 Python WebSocket 库 ---
"""
常用 WebSocket 库:

1. websockets (asyncio 原生)
安装: pip install websockets

2. flask-socketio (Flask 集成)
安装: pip install flask-socketio

3. Django Channels (Django 集成)
安装: pip install channels

4. FastAPI WebSocket (内置)
FastAPI 自带 WebSocket 支持
"""

# --- 10.3 websockets 库示例 ---
try:
    import websockets
    HAS_WEBSOCKETS = True
except ImportError:
    HAS_WEBSOCKETS = False

WEBSOCKETS_SERVER = """
# 服务端 (asyncio)
import asyncio
import websockets

# 连接管理
connected_clients = set()

async def handler(websocket, path):
\"\"\"WebSocket 连接处理\"\"\"
# 注册客户端
connected_clients.add(websocket)
try:
# 接收消息循环
async for message in websocket:
print(f"收到: {message}")

# 广播给所有客户端
for client in connected_clients:
await client.send(f"广播: {message}")

# 或回复发送者
# await websocket.send(f"Echo: {message}")
except websockets.exceptions.ConnectionClosed:
pass
finally:
# 注销客户端
connected_clients.discard(websocket)

async def main():
# 启动 WebSocket 服务
async with websockets.serve(handler, "localhost", 8765):
print("WebSocket 服务启动在 ws://localhost:8765")
await asyncio.Future() # 永远运行

asyncio.run(main())
"""

WEBSOCKETS_CLIENT = """
# 客户端
import asyncio
import websockets

async def client():
uri = "ws://localhost:8765"
async with websockets.connect(uri) as ws:
# 发送消息
await ws.send("Hello, Server!")

# 接收消息
response = await ws.recv()
print(f"收到: {response}")

# 循环接收
while True:
message = await ws.recv()
print(f"消息: {message}")

asyncio.run(client())
"""

# --- 10.4 Flask-SocketIO 示例 ---
FLASK_SOCKETIO = """
# 安装: pip install flask-socketio
from flask_socketio import SocketIO, emit, join_room, leave_room

socketio = SocketIO(app, cors_allowed_origins="*")

@socketio.on('connect')
def handle_connect():
print(f"客户端已连接: {request.sid}")
emit('connected', {'message': '连接成功'})

@socketio.on('disconnect')
def handle_disconnect():
print(f"客户端已断开: {request.sid}")

@socketio.on('message')
def handle_message(data):
print(f"收到消息: {data}")
emit('response', {'echo': data}, broadcast=True)

@socketio.on('join')
def handle_join(data):
room = data['room']
join_room(room)
emit('joined', {'room': room}, room=room)

@socketio.on('leave')
def handle_leave(data):
room = data['room']
leave_room(room)
emit('left', {'room': room}, room=room)

# 服务端主动推送
def push_notification(user_id, message):
socketio.emit('notification', {
'message': message
}, room=f'user_{user_id}')

if __name__ == '____main__':
socketio.run(app, host='0.0.0.0', port=5000)
"""

# --- 10.5 FastAPI WebSocket ---
FASTAPI_WEBSOCKET = """
from fastapi import FastAPI, WebSocket, WebSocketDisconnect

app = FastAPI()

class ConnectionManager:
\"\"\"WebSocket 连接管理器\"\"\"
def __init__(self):
self.active_connections = []

async def connect(self, websocket: WebSocket):
await websocket.accept()
self.active_connections.append(websocket)

def disconnect(self, websocket: WebSocket):
self.active_connections.remove(websocket)

async def broadcast(self, message: str):
for conn in self.active_connections:
await conn.send_text(message)

manager = ConnectionManager()

@app.websocket("/ws/{client_id}")
async def websocket_endpoint(websocket: WebSocket, client_id: str):
await manager.connect(websocket)
try:
while True:
data = await websocket.receive_text()
await manager.broadcast(f"Client {client_id}: {data}")
except WebSocketDisconnect:
manager.disconnect(websocket)
await manager.broadcast(f"Client {client_id} left")
"""

# --- 10.6 SSE (Server-Sent Events) 替代方案 ---
SSE_FLASK = """
# SSE (Server-Sent Events) - 服务端推送
# 与 WebSocket 不同，SSE 是单向的（服务端→客户端）
# 基于 HTTP，更简单，支持自动重连

from flask import Response

def event_stream():
\"\"\"生成 SSE 事件流\"\"\"
import time
import json

while True:
data = {'time': time.time(), 'message': 'heartbeat'}
yield f"data: {json.dumps(data)}\n\n"
time.sleep(1)

@app.route('/stream')
def stream():
return Response(
event_stream(),
mimetype='text/event-stream',
headers={
'Cache-Control': 'no-cache',
'X-Accel-Buffering': 'no' # nginx 不缓冲
}
)

# 前端接收:
# const evt = new EventSource('/stream');
# evt.onmessage = (e) => console.log(JSON.parse(e.data));
"""

print("\n[Jinja2/REST/WebSocket] 示例代码定义完成")

# ============================================================
# 十一、Web 爬虫与数据采集
# ============================================================

# --- 11.1 爬虫概述 ---
"""
Web 爬虫流程:
1. 发送 HTTP 请求获取页面
2. 解析 HTML 提取数据
3. 处理数据并存储
4. 跟踪/入队新 URL

常用库:
- requests: 发送 HTTP 请求
- BeautifulSoup: HTML 解析
- lxml: 高性能 XML/HTML 解析
- scrapy: 企业级爬虫框架
- selenium: 动态页面抓取
- playwright: 现代浏览器自动化

注意事项:
- 遵守 robots.txt
- 控制请求频率（避免封 IP）
- 使用代理池
- 设置合理的 User-Agent
- 处理反爬机制（验证码、JS 加密等）
"""

# --- 11.2 requests + BeautifulSoup 基础爬虫 ---
try:
    from bs4 import BeautifulSoup
    HAS_BS4 = True
except ImportError:
    HAS_BS4 = False
    print("\n[提示] BeautifulSoup 未安装，请运行: pip install beautifulsoup4")

if HAS_BS4 and HAS_REQUESTS:
    # 基础爬虫函数
    def simple_crawl(url, headers=None):
        """简单爬虫: 获取页面并解析"""
        if not headers:
            headers = {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
            }

        try:
            response = requests.get(url, headers=headers, timeout=10)
            response.encoding = response.apparent_encoding
            soup = BeautifulSoup(response.text, "html.parser")
            return soup
        except Exception as e:
            print(f"[爬虫错误] {e}")
            return None

    # 解析示例
    HTML_SAMPLE = """
<html>
<head><title>示例页面</title></head>
<body>
<div class="container">
<h1 id="title">文章标题</h1>
<p class="content">这是文章内容...</p>
<ul class="list">
<li class="item">项目1</li>
<li class="item">项目2</li>
<li class="item">项目3</li>
</ul>
<a href="/page/1" class="link">链接1</a>
<a href="/page/2" class="link">链接2</a>
<table>
<tr><th>姓名</th><th>年龄</th></tr>
<tr><td>张三</td><td>25</td></tr>
<tr><td>李四</td><td>30</td></tr>
</table>
</div>
</body>
</html>
"""

    soup = BeautifulSoup(HTML_SAMPLE, "html.parser")

    # CSS 选择器
    print("\n[爬虫] BeautifulSoup 解析示例:")

    # 获取标题
    title = soup.find("h1", id="title")
    print(f" 标题: {title.text}")

    # 获取内容
    content = soup.find("p", class_="content")
    print(f" 内容: {content.text}")

    # 获取列表项
    items = soup.find_all("li", class_="item")
    for item in items:
        print(f" 列表项: {item.text}")

    # CSS 选择器方式
    list_items = soup.select(".list .item")
    print(f" CSS选择器: {len(list_items)} 个")

    # 获取所有链接
    links = soup.find_all("a", class_="link")
    for link in links:
        href = link.get("href")
        text = link.text
        print(f" 链接: {text} -> {href}")

    # 解析表格
    table = soup.find("table")
    rows = table.find_all("tr")
    for row in rows:
        cells = row.find_all(["th", "td"])
        print(f" 表格行: {[c.text for c in cells]}")
else:
    print("[提示] 需要安装 requests 和 beautifulsoup4 才能运行爬虫示例")

# --- 11.3 lxml XPath 解析 ---
LXML_EXAMPLE = """
# 安装: pip install lxml
from lxml import etree

# 解析 HTML
html = '<html><body><div class="item">Hello</div></body></html>'
tree = etree.HTML(html)

# XPath 查询
text = tree.xpath('//div[@class="item"]/text()')[0] # 'Hello'

# 常用 XPath:
# //div - 所有 div 元素
# //div[@class='x'] - class 为 x 的 div
# //div/text() - div 内的文本
# //a/@href - 所有 a 标签的 href 属性
# //div[1] - 第一个 div
# //div[last()] - 最后一个 div
# //div[contains(@class, 'item')] - class 包含 item
# //div[position() <= 3] - 前 3 个 div
"""

# --- 11.4 带分页的爬虫 ---
PAGINATION_CRAWLER = """
import time
import requests
from bs4 import BeautifulSoup

class NewsCrawler:
\"\"\"新闻爬虫 - 支持分页\"\"\"

def __init__(self, base_url, max_pages=10):
self.base_url = base_url
self.max_pages = max_pages
self.results = []
self.session = requests.Session()
self.session.headers.update({
'User-Agent': 'Mozilla/5.0 ...'
})

def crawl(self):
\"\"\"执行爬取\"\"\"
for page in range(1, self.max_pages + 1):
print(f"爬取第 {page} 页...")
url = f"{self.base_url}?page={page}"
soup = self._fetch(url)
if not soup:
break

items = self._parse(soup)
if not items:
print(f"第 {page} 页无数据，停止")
break

self.results.extend(items)
time.sleep(2) # 礼貌爬取，间隔 2 秒

return self.results

def _fetch(self, url):
\"\"\"获取页面\"\"\"
try:
resp = self.session.get(url, timeout=10)
return BeautifulSoup(resp.text, 'html.parser')
except Exception as e:
print(f"获取失败: {e}")
return None

def _parse(self, soup):
\"\"\"解析页面\"\"\"
items = []
for article in soup.select('.article-item'):
items.append({
'title': article.select_one('.title').text.strip(),
'link': article.select_one('.title')['href'],
'date': article.select_one('.date').text.strip(),
'summary': article.select_one('.summary').text.strip()
})
return items

def save_to_csv(self, filepath):
\"\"\"保存到 CSV\"\"\"
import csv
if not self.results:
return
keys = self.results[0].keys()
with open(filepath, 'w', newline='', encoding='utf-8') as f:
writer = csv.DictWriter(f, fieldnames=keys)
writer.writeheader()
writer.writerows(self.results)
"""

# --- 11.5 Selenium 动态页面抓取 ---
SELENIUM_EXAMPLE = """
# 安装: pip install selenium
# 还需要对应的浏览器驱动 (ChromeDriver / GeckoDriver)

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

# 启动浏览器
options = webdriver.ChromeOptions()
options.add_argument('--headless') # 无头模式
options.add_argument('--no-sandbox')
options.add_argument('--disable-dev-shm-usage')

driver = webdriver.Chrome(options=options)

try:
# 访问页面
driver.get('https://www.example.com')

# 等待元素加载
wait = WebDriverWait(driver, 10)
element = wait.until(
EC.presence_of_element_located((By.CLASS_NAME, 'content'))
)

# 查找元素
title = driver.find_element(By.TAG_NAME, 'h1').text
print(f"标题: {title}")

# 输入文本并提交
# search_box = driver.find_element(By.NAME, 'q')
# search_box.send_keys('Python')
# search_box.send_keys(Keys.RETURN)

# 点击按钮
# button = driver.find_element(By.CSS_SELECTOR, '.btn-submit')
# button.click()

# 获取页面源码
html = driver.page_source

# 截图
driver.save_screenshot('screenshot.png')

# 执行 JavaScript
# scroll_height = driver.execute_script('return document.body.scrollHeight')
# driver.execute_script('window.scrollTo(0, document.body.scrollHeight)')

finally:
driver.quit() # 必须关闭
"""
# ============================================================
# 十二、认证与授权
# ============================================================

# --- 12.1 认证方式概述 ---
"""
常用认证方式:

1. Session + Cookie（传统）
   - 用户登录后服务端创建 Session
   - Session ID 通过 Cookie 发送给客户端
   - 后续请求自动携带 Cookie
   - 服务端有状态

2. JWT (JSON Web Token)（现代）
   - 用户登录后服务端签发 Token
   - Token 包含用户信息（签名验证）
   - 客户端在 Authorization 头携带 Token
   - 服务端无状态

3. OAuth 2.0（第三方授权）
   - 授权码模式
   - 简化模式
   - 密码模式
   - 客户端凭证模式

4. API Key
   - 固定密钥访问
   - 简单但安全性较低
"""

# --- 12.2 JWT 实现 ---
try:
    import jwt
    HAS_JWT = True
except ImportError:
    HAS_JWT = False
    # 使用 PyJWT: pip install PyJWT

if HAS_JWT:
    SECRET_KEY = "my-secret-key-2026"

    def create_token(user_id, username, expires_in=3600):
        """创建 JWT Token

        Args:
            user_id: 用户 ID
            username: 用户名
            expires_in: 过期时间（秒）
        Returns:
            JWT Token 字符串
        """
        import time
        payload = {
            "user_id": user_id,
            "username": username,
            "iat": int(time.time()),           # 签发时间
            "exp": int(time.time()) + expires_in  # 过期时间
        }
        token = jwt.encode(payload, SECRET_KEY, algorithm="HS256")
        return token

    def verify_token(token):
        """验证 JWT Token

        Args:
            token: JWT Token 字符串
        Returns:
            payload 字典或 None
        """
        try:
            payload = jwt.decode(token, SECRET_KEY, algorithms=["HS256"])
            return payload
        except jwt.ExpiredSignatureError:
            print("[JWT] Token 已过期")
            return None
        except jwt.InvalidTokenError:
            print("[JWT] Token 无效")
            return None

    # 测试
    token = create_token(1, "zhangsan", expires_in=60)
    print(f"\n[JWT] Token: {token[:50]}...")
    payload = verify_token(token)
    print(f"[JWT] Payload: {payload}")
else:
    JWT_MANUAL = """
    # 不依赖 PyJWT 的简易 JWT 实现（使用 hmac + base64）
    import hmac
    import hashlib
    import base64
    import json
    import time

    def base64url_encode(data):
        \"\"\"Base64 URL 安全编码\"\"\"
        if isinstance(data, str):
            data = data.encode('utf-8')
        return base64.urlsafe_b64encode(data).rstrip(b'=').decode('utf-8')

    def base64url_decode(data):
        \"\"\"Base64 URL 安全解码\"\"\"
        if isinstance(data, str):
            data = data.encode('utf-8')
        padding = b'=' * (4 - len(data) % 4)
        return base64.urlsafe_b64decode(data + padding)

    def create_jwt(payload, secret):
        \"\"\"创建 JWT\"\"\"
        header = {"alg": "HS256", "typ": "JWT"}
        header_b64 = base64url_encode(json.dumps(header))
        payload_b64 = base64url_encode(json.dumps(payload))
        message = f"{header_b64}.{payload_b64}"

        signature = hmac.new(
            secret.encode('utf-8'),
            message.encode('utf-8'),
            hashlib.sha256
        ).digest()
        sig_b64 = base64url_encode(signature)

        return f"{header_b64}.{payload_b64}.{sig_b64}"

    def verify_jwt(token, secret):
        \"\"\"验证 JWT\"\"\"
        parts = token.split('.')
        if len(parts) != 3:
            return None

        header_b64, payload_b64, sig_b64 = parts
        message = f"{header_b64}.{payload_b64}"

        expected_sig = hmac.new(
            secret.encode('utf-8'),
            message.encode('utf-8'),
            hashlib.sha256
        ).digest()
        expected_sig_b64 = base64url_encode(expected_sig)

        if not hmac.compare_digest(sig_b64, expected_sig_b64):
            return None

        payload = json.loads(base64url_decode(payload_b64))

        # 检查过期
        if 'exp' in payload and payload['exp'] < time.time():
            return None

        return payload

    # 测试
    payload = {"user_id": 1, "username": "zhangsan", "exp": time.time() + 3600}
    token = create_jwt(payload, "secret-key")
    print(f"JWT: {token}")
    result = verify_jwt(token, "secret-key")
    print(f"Payload: {result}")
    """
    print("\n[提示] PyJWT 未安装，可使用手动实现（见代码注释）")

# --- 12.3 Flask 认证中间件 ---
FLASK_AUTH = """
from functools import wraps

# 装饰器: 验证 Token
def require_auth(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        auth_header = request.headers.get("Authorization", "")
        if not auth_header.startswith("Bearer "):
            return jsonify({"error": "未提供认证信息", "code": 401}), 401

        token = auth_header[7:]  # 去掉 "Bearer "
        payload = verify_token(token)
        if not payload:
            return jsonify({"error": "Token无效或已过期", "code": 401}), 401

        # 将用户信息存入 g 对象
        g.current_user = payload
        return f(*args, **kwargs)
    return decorated

# 装饰器: 验证权限
def require_permission(permission):
    def decorator(f):
        @wraps(f)
        @require_auth
        def decorated(*args, **kwargs):
            user = g.current_user
            permissions = user.get("permissions", [])
            if permission not in permissions:
                return jsonify({"error": "无权限", "code": 403}), 403
            return f(*args, **kwargs)
        return decorated
    return decorator

# 使用
@app.route("/api/admin/users")
@require_auth
def admin_users():
    user = g.current_user
    return jsonify({"user": user["username"]})

@app.route("/api/admin/delete/<int:user_id>")
@require_permission("delete_user")
def delete_user(user_id):
    return jsonify({"deleted": user_id})

# 登录路由
@app.route("/api/login", methods=["POST"])
def login():
    data = request.get_json()
    username = data.get("username")
    password = data.get("password")

    # 验证用户名密码
    if username == "admin" and password == "password123":
        token = create_token(user_id=1, username=username)
        return jsonify({
            "token": token,
            "token_type": "Bearer",
            "expires_in": 3600
        })
    return jsonify({"error": "用户名或密码错误"}), 401
"""

# --- 12.4 密码哈希 ---
PASSWORD_HASHING = """
import hashlib
import os
import hmac

# PBKDF2 密码哈希

def hash_password(password, salt=None, iterations=100000):
    \"\"\"哈希密码\"\"\"
    if salt is None:
        salt = os.urandom(32)  # 32字节随机盐

    key = hashlib.pbkdf2_hmac('sha256', password.encode('utf-8'), salt, iterations)

    # 存储: salt + key 的拼接
    return salt + key

def verify_password(password, stored_hash):
    \"\"\"验证密码\"\"\"
    salt = stored_hash[:32]
    key = stored_hash[32:]

    new_key = hashlib.pbkdf2_hmac('sha256', password.encode('utf-8'), salt, 100000)

    return hmac.compare_digest(key, new_key)  # 常数时间比较

# bcrypt 方式 (推荐):
# pip install bcrypt
# import bcrypt
# hashed = bcrypt.hashpw(password.encode(), bcrypt.gensalt())
# bcrypt.checkpw(password.encode(), hashed)

# 使用示例
password = "MyPassword123"
hashed = hash_password(password)
print(f"密码正确: {verify_password(password, hashed)}")
print(f"密码错误: {verify_password('wrong', hashed)}")
"""

# 运行密码哈希示例
import hashlib
import os
import hmac

def hash_password(password, salt=None, iterations=100000):
    if salt is None:
        salt = os.urandom(32)
    key = hashlib.pbkdf2_hmac('sha256', password.encode('utf-8'), salt, iterations)
    return salt + key

def verify_password(password, stored_hash):
    salt = stored_hash[:32]
    key = stored_hash[32:]
    new_key = hashlib.pbkdf2_hmac('sha256', password.encode('utf-8'), salt, 100000)
    return hmac.compare_digest(key, new_key)

print("\n[认证] 密码哈希示例:")
hashed = hash_password("MyPassword123")
print(f"  密码正确验证: {verify_password('MyPassword123', hashed)}")
print(f"  密码错误验证: {verify_password('wrong', hashed)}")

# --- 12.5 OAuth 2.0 客户端 ---
OAUTH2_EXAMPLE = """
# OAuth 2.0 授权码模式 (Authorization Code Flow)

# 1. 引导用户到授权页面
from urllib.parse import urlencode

auth_url = "https://oauth.example.com/authorize"
params = {
    'response_type': 'code',
    'client_id': 'YOUR_CLIENT_ID',
    'redirect_uri': 'http://localhost:5000/callback',
    'scope': 'read write',
    'state': 'random_state_string'  # 防 CSRF
}
auth_request = f"{auth_url}?{urlencode(params)}"
# 重定向用户到 auth_request

# 2. 处理回调
@app.route('/callback')
def oauth_callback():
    code = request.args.get('code')
    state = request.args.get('state')

    # 验证 state
    if state != session.get('oauth_state'):
        return 'Invalid state', 400

    # 3. 用 code 换取 access_token
    token_url = 'https://oauth.example.com/token'
    token_resp = requests.post(token_url, data={
        'grant_type': 'authorization_code',
        'code': code,
        'client_id': 'YOUR_CLIENT_ID',
        'client_secret': 'YOUR_CLIENT_SECRET',
        'redirect_uri': 'http://localhost:5000/callback'
    })

    token_data = token_resp.json()
    access_token = token_data.get('access_token')

    # 4. 使用 access_token 获取用户信息
    user_resp = requests.get('https://api.example.com/user', headers={
        'Authorization': f'Bearer {access_token}'
    })
    user_info = user_resp.json()

    # 5. 创建本地会话
    session['user'] = user_info
    return redirect(url_for('index'))
"""


# ============================================================
# 十三、文件上传与下载
# ============================================================

# --- 13.1 文件上传安全处理 ---
FILE_UPLOAD_SECURITY = """
import os
from werkzeug.utils import secure_filename

ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'pdf', 'doc', 'docx', 'xls', 'xlsx'}
MAX_FILE_SIZE = 10 * 1024 * 1024  # 10MB

UPLOAD_DIR = os.path.join(os.getcwd(), 'uploads')


def allowed_file(filename):
    \"\"\"检查文件扩展名是否允许\"\"\"
    return '.' in filename and \\
           filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


@app.route('/upload', methods=['POST'])
def upload():
    # 检查文件
    if 'file' not in request.files:
        return jsonify({'error': '未选择文件'}), 400

    file = request.files['file']
    if file.filename == '':
        return jsonify({'error': '文件名为空'}), 400

    # 检查扩展名
    if not allowed_file(file.filename):
        return jsonify({'error': '文件类型不允许'}), 400

    # 检查文件大小
    file.seek(0, 2)  # 移到文件末尾
    size = file.tell()
    file.seek(0)    # 重置到开头
    if size > MAX_FILE_SIZE:
        return jsonify({'error': f'文件超过 {MAX_FILE_SIZE // 1024 // 1024}MB'}), 400

    # 安全文件名
    filename = secure_filename(file.filename)

    # 防止重名: 添加时间戳
    import time
    timestamp = str(int(time.time()))
    filename = f"{timestamp}_{filename}"

    # 保存
    os.makedirs(UPLOAD_DIR, exist_ok=True)
    filepath = os.path.join(UPLOAD_DIR, filename)
    file.save(filepath)

    return jsonify({
        'message': '上传成功',
        'filename': filename,
        'size': size
    }), 201
"""

# --- 13.2 文件下载 ---
FILE_DOWNLOAD = """
from flask import send_file, send_from_directory, abort
import os

@app.route('/download/<filename>')
def download(filename):
    \"\"\"文件下载\"\"\"
    from werkzeug.utils import secure_filename
    filename = secure_filename(filename)
    filepath = os.path.join(UPLOAD_DIR, filename)

    if not os.path.exists(filepath):
        abort(404)

    # 方式1: send_file
    return send_file(
        filepath,
        as_attachment=True,
        download_name=filename
    )

# 方式2: send_from_directory (更简洁)
@app.route('/downloads/<filename>')
def downloads(filename):
    return send_from_directory(UPLOAD_DIR, filename, as_attachment=True)

# 大文件流式下载
from flask import Response

@app.route('/download/stream/<filename>')
def download_stream(filename):
    \"\"\"流式下载大文件\"\"\"
    filepath = os.path.join(UPLOAD_DIR, filename)
    if not os.path.exists(filepath):
        abort(404)

    def generate():
        with open(filepath, 'rb') as f:
            while True:
                chunk = f.read(8192)
                if not chunk:
                    break
                yield chunk

    return Response(
        generate(),
        mimetype='application/octet-stream',
        headers={'Content-Disposition': f'attachment; filename={filename}'}
    )
"""

# --- 13.3 文件上传到对象存储 ---
S3_UPLOAD = """
# AWS S3 / 阿里云 OSS / MinIO 等

# 安装: pip install boto3
import boto3

s3 = boto3.client(
    's3',
    endpoint_url='http://minio:9000',
    aws_access_key_id='minioadmin',
    aws_secret_access_key='minioadmin'
)

# 上传
s3.upload_file(
    'local_file.pdf',
    'my-bucket',
    'uploads/2024/file.pdf',
    ExtraArgs={'ContentType': 'application/pdf'}
)

# 生成预签名 URL (临时下载链接)
url = s3.generate_presigned_url(
    'get_object',
    Params={'Bucket': 'my-bucket', 'Key': 'uploads/2024/file.pdf'},
    ExpiresIn=3600
)
print(f"下载链接: {url}")
"""


# ============================================================
# 十四、Web 部署与运维
# ============================================================

# --- 14.1 WSGI 和 ASGI ---
"""
WSGI (Web Server Gateway Interface):
  - 同步接口规范
  - 适用于 Flask, Django 等同步框架
  - 服务器: Gunicorn, uWSGI

ASGI (Asynchronous Server Gateway Interface):
  - 异步接口规范
  - 适用于 FastAPI, Django Channels 等异步框架
  - 服务器: Uvicorn, Hypercorn, Daphne

选择建议:
  - Flask/Django (同步): Gunicorn + Nginx
  - FastAPI (异步): Uvicorn + Nginx
  - Django Channels: Daphne + Nginx
"""

# --- 14.2 Gunicorn 部署 Flask ---
GUNICORN_CONFIG = """
# 安装: pip install gunicorn

# 命令行启动
# gunicorn -w 4 -b 0.0.0.0:8000 app:app

# 参数说明:
# -w 4           4 个 worker 进程 (建议 CPU 核数 * 2 + 1)
# -b 0.0.0.0:8000 绑定地址
# --timeout 120  请求超时时间
# --access-logfile -      访问日志输出到 stdout
# --error-logfile -       错误日志输出到 stderr
# --daemon                守护进程模式
# --reload                代码热重载（仅开发环境）

# 配置文件方式: gunicorn.conf.py
import multiprocessing

bind = "0.0.0.0:8000"
workers = multiprocessing.cpu_count() * 2 + 1
worker_class = "sync"  # sync, gevent, uvicorn.workers.UvicornWorker
timeout = 120
keepalive = 2
max_requests = 1000     # 每个 worker 处理 1000 个请求后重启
max_requests_jitter = 50  # 随机抖动
preload_app = True      # 预加载应用

# 日志
accesslog = "-"
errorlog = "-"
loglevel = "info"

# SSL (通常由 Nginx 处理)
# keyfile = "server.key"
# certfile = "server.crt"
"""

# --- 14.3 Uvicorn 部署 FastAPI ---
UVICORN_CONFIG = """
# 安装: pip install uvicorn

# 命令行启动
# uvicorn main:app --host 0.0.0.0 --port 8000 --workers 4

# 参数说明:
# --host         绑定地址
# --port         端口
# --workers 4    worker 进程数
# --reload       热重载（仅开发环境）
# --loop auto    事件循环 (auto, uvloop, asyncio)
# --http auto    HTTP 实现 (auto, httptools, h11)
# --ws auto      WebSocket 实现
# --ssl-keyfile  SSL 密钥
# --ssl-certfile SSL 证书

# 使用 Gunicorn 管理 Uvicorn (生产环境推荐)
# pip install gunicorn uvicorn uvloop
# gunicorn main:app -w 4 -k uvicorn.workers.UvicornWorker -b 0.0.0.0:8000
"""

# --- 14.4 Nginx 反向代理配置 ---
NGINX_CONFIG = """
# /etc/nginx/conf.d/myapp.conf

upstream flask_backend {
    server 127.0.0.1:8000;
    # 多实例负载均衡
    # server 127.0.0.1:8001;
    # server 127.0.0.1:8002;
}

server {
    listen 80;
    server_name example.com www.example.com;

    # HTTP -> HTTPS 重定向
    return 301 https://$host$request_uri;
}

server {
    listen 443 ssl http2;
    server_name example.com www.example.com;

    # SSL 证书
    ssl_certificate     /etc/nginx/ssl/server.crt;
    ssl_certificate_key /etc/nginx/ssl/server.key;
    ssl_protocols       TLSv1.2 TLSv1.3;
    ssl_ciphers         HIGH:!aNULL:!MD5;

    # 静态文件
    location /static/ {
        alias /app/static/;
        expires 30d;
        add_header Cache-Control "public, immutable";
    }

    # 文件上传大小限制
    client_max_body_size 50M;

    # 反向代理到 Flask/Gunicorn
    location / {
        proxy_pass http://flask_backend;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;

        # WebSocket 支持
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";

        # 超时设置
        proxy_connect_timeout 60s;
        proxy_read_timeout 300s;
        proxy_send_timeout 300s;
    }

    # 健康检查
    location /health {
        access_log off;
        return 200 "OK\n";
        add_header Content-Type text/plain;
    }
}
"""

# --- 14.5 Docker 容器化部署 ---
DOCKERFILE_FLASK = """
# Dockerfile - Flask 应用
FROM python:3.8-slim

# 设置工作目录
WORKDIR /app

# 安装系统依赖
RUN apt-get update && apt-get install -y \\
    gcc \\
    default-libmysqlclient-dev \\
    && rm -rf /var/lib/apt/lists/*

# 复制依赖文件
COPY requirements.txt .

# 安装 Python 依赖
RUN pip install --no-cache-dir -r requirements.txt

# 复制项目代码
COPY . .

# 暴露端口
EXPOSE 8000

# 启动命令
CMD ["gunicorn", "-w", "4", "-b", "0.0.0.0:8000", "app:app"]
"""

DOCKER_COMPOSE = """
# docker-compose.yml
version: '3.8'

services:
  web:
    build: .
    ports:
      - "8000:8000"
    environment:
      - DATABASE_URL=mysql://user:pass@db:3306/myapp
      - SECRET_KEY=production-secret-key
    depends_on:
      - db
      - redis
    restart: always

  db:
    image: mysql:8.0
    environment:
      MYSQL_ROOT_PASSWORD: rootpass
      MYSQL_DATABASE: myapp
      MYSQL_USER: user
      MYSQL_PASSWORD: pass
    volumes:
      - db_data:/var/lib/mysql
    restart: always

  redis:
    image: redis:7-alpine
    restart: always

  nginx:
    image: nginx:alpine
    ports:
      - "80:80"
      - "443:443"
    volumes:
      - ./nginx.conf:/etc/nginx/conf.d/default.conf
      - ./ssl:/etc/nginx/ssl
    depends_on:
      - web
    restart: always

volumes:
  db_data:
"""

# --- 14.6 健康检查与监控 ---
HEALTH_CHECK = """
# Flask 健康检查端点
@app.route('/health')
def health_check():
    \"\"\"健康检查端点\"\"\"
    checks = {
        'status': 'ok',
        'timestamp': int(time.time())
    }

    # 检查数据库连接
    try:
        db = get_db()
        db.execute('SELECT 1')
        checks['database'] = 'ok'
    except Exception:
        checks['database'] = 'error'
        checks['status'] = 'degraded'

    # 检查 Redis
    try:
        # redis.ping()
        checks['redis'] = 'ok'
    except Exception:
        checks['redis'] = 'error'

    status_code = 200 if checks['status'] == 'ok' else 503
    return jsonify(checks), status_code

# Prometheus 指标 (需安装 prometheus-client)
"""

# --- 14.7 环境配置管理 ---
ENV_CONFIG = """
# 使用 python-dotenv 管理环境变量
# 安装: pip install python-dotenv

from dotenv import load_dotenv
import os

# 加载 .env 文件
load_dotenv()

# 读取配置
database_url = os.getenv('DATABASE_URL', 'sqlite:///app.db')
secret_key = os.getenv('SECRET_KEY', 'dev-secret')
debug = os.getenv('DEBUG', 'False').lower() == 'true'

# .env 文件示例:
# DATABASE_URL=mysql://user:pass@localhost:3306/myapp
# SECRET_KEY=your-secret-key-here
# DEBUG=True
# REDIS_URL=redis://localhost:6379/0

# 多环境配置
# .env          - 通用配置
# .env.dev       - 开发环境
# .env.prod      - 生产环境
# .env.test      - 测试环境

# 加载指定环境
env = os.getenv('FLASK_ENV', 'dev')
load_dotenv(f'.env.{env}')
load_dotenv('.env', override=False)
"""
# --- 14.8 CI/CD 持续集成/部署 ---
CICD_EXAMPLE = """
# .gitlab-ci.yml 示例
stages:
- test
- build
- deploy

test:
stage: test
image: python:3.8
script:
- pip install -r requirements.txt
- pip install pytest
- pytest --cov=app tests/
coverage: '/TOTAL.+\\s(\d+\\.\d+)\%/'

build:
stage: build
image: docker:latest
services:
- docker:dind
script:
- docker build -t myapp:$CI_COMMIT_SHA .
- docker tag myapp:$CI_COMMIT_SHA registry.example.com/myapp:latest
- docker push registry.example.com/myapp:latest
only:
- main

deploy:
stage: deploy
script:
- ssh deploy@server 'docker pull registry.example.com/myapp:latest'
- ssh deploy@server 'docker-compose up -d'
only:
- main
when: manual # 手动触发
"""

# --- 14.9 常用 Web 开发工具链 ---
"""
开发工具:
- pip / pipenv / poetry: 依赖管理
- virtualenv / venv: 虚拟环境
- black: 代码格式化
- flake8 / pylint: 代码检查
- mypy: 静态类型检查
- pytest: 测试框架
- pre-commit: Git 钩子管理
- sphinx: 文档生成
- mkdocs: 文档网站

调试工具:
- Flask Debug Toolbar: Flask 调试工具栏
- Django Debug Toolbar: Django 调试工具栏
- pdb / ipdb: 交互式调试器
- logging: 日志系统

性能分析:
- cProfile: Python 性能分析
- line_profiler: 逐行性能分析
- memory_profiler: 内存分析
- py-spy: 采样性能分析器

API 测试:
- curl: 命令行 HTTP 客户端
- httpie: 更友好的 HTTP 客户端
- Postman: GUI API 测试
- Swagger UI: API 文档与测试
"""


# ============================================================
# 总结
# ============================================================

print("\n" + "=" * 60)
print("Python Web 开发完整学习指南 - 全部内容执行完毕！")
print("=" * 60)
print("""
学习路线总结:

基础阶段:
HTTP协议 → urllib → requests → JSON/XML 数据处理

框架阶段:
Flask (轻量入门) → FastAPI (现代异步) → Django (全栈)

进阶阶段:
模板引擎 → RESTful API → WebSocket → 认证授权

实战阶段:
Web爬虫 → 文件上传下载 → 部署运维 → CI/CD

推荐学习顺序:
1. 理解 HTTP 请求/响应模型
2. 掌握 requests 库发送各种 HTTP 请求
3. 从 Flask 入手学习 Web 框架
4. 学习 Jinja2 模板渲染
5. 掌握 Flask 路由、蓝图、上下文
6. 集成数据库 (SQLAlchemy / 原生 SQL)
7. 设计 RESTful API
8. 学习 JWT 认证
9. 进阶 FastAPI (异步 + 自动文档)
10. 部署: Gunicorn + Nginx + Docker

详细语法示例: 见 2.py
学习路线总纲: 见 0.py
Web开发示例: 见 3.py (本文件)
""")

