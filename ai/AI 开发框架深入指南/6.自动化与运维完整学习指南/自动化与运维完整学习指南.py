# -*- coding: utf-8 -*-
"""
自动化与运维完整学习指南
从办公自动化到 Docker 部署的系统示例和详细说明

对应总纲(0.py) 第十五章: 自动化与运维 + 二十(A4~A5)

目录:
一、自动化办公（Excel/Word/PDF）
二、定时任务与调度
三、系统运维（subprocess/os/监控）
四、日志系统
五、文件监控与批量处理
六、Docker 容器化
七、Nginx 反向代理
八、CI/CD 持续集成
九、最佳实践

兼容性说明:
- 目标 Python 版本: 3.6.8
- 第三方库以模拟/教学示例为主
- 实际使用: pip install openpyxl python-docx schedule
"""

# ============================================================
# 一、自动化办公（Excel/Word/PDF）
# ============================================================

print("=" * 60)
print("一、自动化办公")
print("=" * 60)

# --- 1.1 Excel 操作 ---
"""
Excel 自动化: 用 Python 读写 Excel 文件

常用库:
openpyxl: 读写 .xlsx（推荐）
xlrd/xlwt: 读写旧版 .xls
pandas: 数据分析 + Excel 读写
xlsxwriter: 高性能写入

安装: pip install openpyxl
"""

# --- 1.2 CSV 操作（内置 csv 模块）---
import csv
import os

# 写入 CSV
print("\n--- CSV 操作 ---")
data = [
    ["姓名", "年龄", "城市", "薪资"],
    ["张三", 25, "北京", 15000],
    ["李四", 30, "上海", 20000],
    ["王五", 28, "广州", 18000],
    ["赵六", 35, "深圳", 25000],
]

csv_path = "employees.csv"
with open(csv_path, "w", newline="", encoding="utf-8-sig") as f:
    writer = csv.writer(f)
    writer.writerows(data)
    print("CSV 已写入:", csv_path)

# 读取 CSV
with open(csv_path, "r", encoding="utf-8-sig") as f:
    reader = csv.DictReader(f)
    rows = list(reader)

print("读取结果:")
for row in rows:
    print(" {} - {}岁 - {} - {}元".format(
        row["姓名"], row["年龄"], row["城市"], row["薪资"]))

# --- 1.3 Excel 操作模拟 ---
"""
# 实际使用 openpyxl 的代码:

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border

# 创建工作簿
wb = Workbook()
ws = wb.active
ws.title = "员工信息"

# 写入数据
headers = ["姓名", "年龄", "城市", "薪资"]
ws.append(headers)

# 设置表头样式
for cell in ws[1]:
cell.font = Font(bold=True, color="FFFFFF")
cell.fill = PatternFill("solid", fgColor="4472C4")
cell.alignment = Alignment(horizontal="center")

data = [
["张三", 25, "北京", 15000],
["李四", 30, "上海", 20000],
]
for row in data:
ws.append(row)

# 设置列宽
ws.column_dimensions['A'].width = 12
ws.column_dimensions['B'].width = 8
ws.column_dimensions['C'].width = 15
ws.column_dimensions['D'].width = 12

# 添加公式
ws.append(["平均", "", "", "=AVERAGE(D2:D5)"])

# 保存
wb.save("employees.xlsx")

# 读取 Excel
wb = load_workbook("employees.xlsx")
ws = wb.active
for row in ws.iter_rows(values_only=True):
print(row)
"""
print("\n--- Excel 操作示例（代码注释模式）---")
print("实际使用 openpyxl 读写 .xlsx 文件")

# --- 1.4 Word 操作模拟 ---
"""
# 实际使用 python-docx 的代码:

from docx import Document
from docx.shared import Pt, Inches, RGBColor

# 创建文档
doc = Document()

# 添加标题
doc.add_heading('项目报告', level=0)

# 添加段落
doc.add_paragraph('这是一段普通文本。')

# 添加带样式段落
p = doc.add_paragraph()
p.add_run('红色加粗').bold = True
p.add_run('正常文本')

# 添加表格
table = doc.add_table(rows=3, cols=3)
for i, row in enumerate(table.rows):
for j, cell in enumerate(row.cells):
cell.text = f'R{i}C{j}'

# 添加图片
doc.add_picture('chart.png', width=Inches(4))

# 保存
doc.save('report.docx')
"""
print("\n--- Word 操作示例（代码注释模式）---")
print("实际使用 python-docx 生成 .docx 文件")

# --- 1.5 PDF 操作模拟 ---
"""
# 实际使用 PyPDF2 / reportlab 的代码:

# 读取 PDF
from PyPDF2 import PdfReader
reader = PdfReader('document.pdf')
for page in reader.pages:
text = page.extract_text()
print(text)

# 生成 PDF
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

c = canvas.Canvas('output.pdf', pagesize=A4)
c.drawString(100, 750, "Hello PDF!")
c.save()
"""
print("\n--- PDF 操作示例（代码注释模式）---")

# --- 1.6 批量文件处理 ---
class BatchFileProcessor(object):
    """批量文件处理器"""

    @staticmethod
    def rename_files(directory, prefix="file_", pattern=None):
        """批量重命名文件"""
        import re
        renamed = []
        for filename in os.listdir(directory):
            if pattern and not re.match(pattern, filename):
                continue
            old_path = os.path.join(directory, filename)
            if not os.path.isfile(old_path):
                continue
            ext = os.path.splitext(filename)[1]
            # 生成新文件名
            timestamp = str(int(os.path.getmtime(old_path)))
            new_name = "{}_{}{}".format(prefix, timestamp, ext)
            new_path = os.path.join(directory, new_name)
            renamed.append((filename, new_name))
        return renamed

    @staticmethod
    def find_files(directory, extensions=None):
        """查找文件"""
        results = []
        for root, dirs, files in os.walk(directory):
            for f in files:
                if extensions:
                    ext = os.path.splitext(f)[1].lower()
                    if ext not in extensions:
                        continue
                results.append(os.path.join(root, f))
        return results

    @staticmethod
    def get_file_info(filepath):
        """获取文件信息"""
        if not os.path.exists(filepath):
            return None
        stat = os.stat(filepath)
        return {
            'name': os.path.basename(filepath),
            'size': stat.st_size,
            'size_mb': round(stat.st_size / 1024 / 1024, 2),
            'modified': stat.st_mtime,
            'is_dir': os.path.isdir(filepath),
            'ext': os.path.splitext(filepath)[1],
        }

# 文件信息演示
print("\n--- 文件信息 ---")
info = BatchFileProcessor.get_file_info(csv_path)
if info:
    print(" 文件: {} ({} bytes)".format(info['name'], info['size']))

# 清理
os.remove(csv_path) if os.path.exists(csv_path) else None


# ============================================================
# 二、定时任务与调度
# ============================================================

print("\n" + "=" * 60)
print("二、定时任务与调度")
print("=" * 60)

# --- 2.1 定时任务概念 ---
"""
定时任务: 按指定时间或间隔自动执行

Python 方案:
schedule: 轻量级，API 简单
APScheduler: 功能强大，支持持久化
Celery Beat: 分布式任务调度
crontab(Linux):系统级定时任务

安装: pip install schedule apscheduler
"""

# --- 2.2 schedule 库模拟 ---
"""
# 实际使用 schedule 的代码:

import schedule
import time

def job():
print("执行定时任务...")

# 每隔 10 分钟执行
schedule.every(10).minutes.do(job)

# 每小时执行
schedule.every().hour.do(job)

# 每天特定时间执行
schedule.every().day.at("10:30").do(job)

# 每周一执行
schedule.every().monday.do(job)

# 每周三 13:15 执行
schedule.every().wednesday.at("13:15").do(job)

# 运行调度循环
while True:
schedule.run_pending()
time.sleep(1)
"""
print("\n--- schedule 定时任务（代码注释模式）---")

# --- 2.3 简易任务调度器 ---
import time
import threading

class TaskScheduler(object):
    """简易任务调度器"""

    def __init__(self):
        self._tasks = []

    def every(self, interval, unit, func, *args, **kwargs):
        """添加定时任务"""
        # 转换为秒
        multipliers = {
            'seconds': 1, 'second': 1,
            'minutes': 60, 'minute': 60,
            'hours': 3600, 'hour': 3600,
            'days': 86400, 'day': 86400,
        }
        seconds = interval * multipliers.get(unit, 1)
        self._tasks.append({
            'interval': seconds,
            'func': func,
            'args': args,
            'kwargs': kwargs,
            'next_run': time.time() + seconds,
            'name': func.__name__ if hasattr(func, '__name__') else str(func),
        })
        return self

    def at_time(self, hour, minute, func, *args, **kwargs):
        """每天指定时间执行"""
        self._tasks.append({
            'at_hour': hour,
            'at_minute': minute,
            'func': func,
            'args': args,
            'kwargs': kwargs,
            'next_run': None, # 需要计算
            'name': func.__name__ if hasattr(func, '__name__') else str(func),
        })
        return self

    def run_once(self):
        """执行一次到期任务"""
        now = time.time()
        executed = []
        for task in self._tasks:
            if 'interval' in task and task['next_run'] <= now:
                task['func'](*task['args'], **task['kwargs'])
                task['next_run'] = now + task['interval']
                executed.append(task['name'])
            elif 'at_hour' in task:
                # 检查是否到了指定时间
                t = time.localtime()
                if t.tm_hour == task['at_hour'] and t.tm_min == task['at_minute']:
                    task['func'](*task['args'], **task['kwargs'])
                    executed.append(task['name'])
        return executed

    def list_tasks(self):
        """列出所有任务"""
        return [(t.get('name'), t.get('interval', '{}:{}'.format(t.get('at_hour'), t.get('at_minute'))))
            for t in self._tasks]

# 使用调度器
print("\n--- 任务调度器 ---")

task_count = [0] # 用列表实现可变闭包

def daily_backup():
    task_count[0] += 1
    print(" [执行] 数据备份任务 #{}".format(task_count[0]))

def sync_data():
    print(" [执行] 数据同步任务")

def send_report():
    print(" [执行] 发送日报")

scheduler = TaskScheduler()
scheduler.every(1, 'second', daily_backup)
scheduler.every(2, 'seconds', sync_data)
scheduler.at_time(9, 0, send_report)

print("已注册任务:")
for name, interval in scheduler.list_tasks():
    print(" {} -> {}".format(name, interval))

# 运行3秒
print("\n运行3轮:")
for _ in range(3):
    time.sleep(1)
    executed = scheduler.run_once()
    if executed:
        print(" 本轮执行: {}".format(', '.join(executed)))

# --- 2.4 crontab 配置 ---
print("\n--- Linux crontab 配置 ---")
CRONTAB_EXAMPLES = """
# crontab 格式: 分 时 日 月 周 命令

# 每天凌晨2点执行备份
0 2 * * * /usr/bin/python3 /path/to/backup.py

# 每30分钟执行同步
*/30 * * * * /usr/bin/python3 /path/to/sync.py

# 每周一早上9点
0 9 * * 1 /usr/bin/python3 /path/to/weekly_report.py

# 每月1号
0 0 1 * * /usr/bin/python3 /path/to/monthly.py

# 工作日(周一~周五)下午6点
0 18 * * 1-5 /usr/bin/python3 /path/to/eod_report.py
"""
print(CRONTAB_EXAMPLES)


# ============================================================
# 三、系统运维（subprocess/os/监控）
# ============================================================

print("\n" + "=" * 60)
print("三、系统运维")
print("=" * 60)

# --- 3.1 subprocess 子进程 ---
"""
subprocess: 执行系统命令

常用方法:
subprocess.run(): 执行命令并等待完成（推荐）
subprocess.Popen(): 执行命令，不等待
subprocess.call(): 执行并返回状态码
subprocess.check_output(): 执行并获取输出
"""

import subprocess

# 执行命令
print("\n--- subprocess ---")
result = subprocess.run(
    ["echo", "Hello from subprocess"],
    stdout=subprocess.PIPE, stderr=subprocess.PIPE, universal_newlines=True
)
print("命令输出:", result.stdout.strip())
print("返回码:", result.returncode)

# 获取 Python 版本
result = subprocess.run(["python3", "--version"], stdout=subprocess.PIPE, stderr=subprocess.PIPE, universal_newlines=True)
print("Python 版本:", result.stdout.strip())

# 执行 shell 命令
result = subprocess.run("echo $HOME", shell=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, universal_newlines=True)
print("HOME 目录:", result.stdout.strip())

# --- 3.2 os 模块系统操作 ---
print("\n--- os 模块 ---")

# 环境变量
print("HOME:", os.environ.get("HOME", "未设置"))
print("PATH 存在:", "PATH" in os.environ)

# 路径操作
print("\n路径操作:")
print(" 当前目录:", os.getcwd())
print(" 分隔符:", os.sep)
print(" 拼接路径:", os.path.join("/home", "user", "data"))
print(" 分割路径:", os.path.split("/home/user/data/file.txt"))
print(" 扩展名:", os.path.splitext("file.txt"))

# 目录操作
print("\n目录操作:")
test_dir = "test_subdir"
if not os.path.exists(test_dir):
    os.makedirs(test_dir)
    print(" 创建目录:", test_dir)

print(" 存在:", os.path.exists(test_dir))
print(" 是目录:", os.path.isdir(test_dir))

# 列出目录内容
print(" 目录内容:", os.listdir(".")[:5])

# 清理
os.rmdir(test_dir) if os.path.exists(test_dir) else None

# --- 3.3 系统监控 ---
class SystemMonitor(object):
    """简易系统监控"""

    @staticmethod
    def get_cpu_info():
        """获取 CPU 信息"""
        try:
            with open("/proc/cpuinfo", "r") as f:
                lines = f.readlines()
                model_name = ""
                cpu_count = 0
                for line in lines:
                    if "model name" in line and not model_name:
                        model_name = line.split(":")[1].strip()
                    if "processor" in line.lower():
                        cpu_count += 1
            return {"model": model_name, "cores": cpu_count}
        except Exception:
            return {"model": "unknown", "cores": 0}

    @staticmethod
    def get_memory_info():
        """获取内存信息"""
        try:
            with open("/proc/meminfo", "r") as f:
                lines = f.readlines()
                info = {}
                for line in lines:
                    parts = line.split(":")
                    if len(parts) == 2:
                        key = parts[0].strip()
                        val = parts[1].strip().split()[0]
                        info[key] = int(val)
                total = info.get("MemTotal", 0) // 1024
                free = info.get("MemFree", 0) // 1024
                available = info.get("MemAvailable", 0) // 1024
                return {
                    "total_mb": total,
                    "free_mb": free,
                    "available_mb": available,
                    "used_pct": round((1 - available / total) * 100, 1) if total else 0
                }
        except Exception:
            return {"total_mb": 0, "free_mb": 0, "available_mb": 0, "used_pct": 0}

    @staticmethod
    def get_disk_info(path="/"):
        """获取磁盘信息"""
        try:
            stat = os.statvfs(path)
            total = stat.f_blocks * stat.f_frsize // 1024 // 1024
            free = stat.f_bavail * stat.f_frsize // 1024 // 1024
            return {
                "total_mb": total,
                "free_mb": free,
                "used_pct": round((1 - free / total) * 100, 1) if total else 0
            }
        except Exception:
            return {"total_mb": 0, "free_mb": 0, "used_pct": 0}

    @staticmethod
    def run_command(cmd):
        """执行系统命令并返回输出"""
        result = subprocess.run(cmd, shell=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, universal_newlines=True)
        return result.stdout.strip()

print("\n--- 系统监控 ---")
cpu = SystemMonitor.get_cpu_info()
print("CPU: {} ({}核)".format(cpu['model'][:40], cpu['cores']))

mem = SystemMonitor.get_memory_info()
print("内存: 总{}MB, 可用{}MB, 使用率{}%".format(
    mem['total_mb'], mem['available_mb'], mem['used_pct']))

disk = SystemMonitor.get_disk_info("/")
print("磁盘: 总{}MB, 可用{}MB, 使用率{}%".format(
    disk['total_mb'], disk['free_mb'], disk['used_pct']))


# ============================================================
# 四、日志系统
# ============================================================

print("\n" + "=" * 60)
print("四、日志系统")
print("=" * 60)

# --- 4.1 logging 模块 ---
import logging

# 基础配置
logging.basicConfig(
    level=logging.DEBUG,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S"
)

logger = logging.getLogger("my_app")

# 日志级别
print("\n--- 日志级别 ---")
logger.debug("调试信息: 变量 x=42")
logger.info("一般信息: 服务已启动")
logger.warning("警告: 内存使用率超过80%")
logger.error("错误: 数据库连接失败")
# logger.critical("严重: 系统崩溃")

# --- 4.2 文件日志 ---
"""
# 文件 + 控制台双输出日志配置:

import logging
from logging.handlers import RotatingFileHandler, TimedRotatingFileHandler

# 创建 logger
logger = logging.getLogger("my_app")
logger.setLevel(logging.DEBUG)

# 控制台 handler
console_handler = logging.StreamHandler()
console_handler.setLevel(logging.INFO)

# 文件 handler（按大小轮转）
file_handler = RotatingFileHandler(
'app.log', maxBytes=10*1024*1024, backupCount=5
)
file_handler.setLevel(logging.DEBUG)

# 文件 handler（按时间轮转）
time_handler = TimedRotatingFileHandler(
'app.log', when='midnight', interval=1, backupCount=30
)

# 格式
formatter = logging.Formatter(
'%(asctime)s [%(levelname)s] %(filename)s:%(lineno)d - %(message)s'
)
console_handler.setFormatter(formatter)
file_handler.setFormatter(formatter)

logger.addHandler(console_handler)
logger.addHandler(file_handler)

logger.info("服务已启动")
"""

# --- 4.3 结构化日志 ---
class StructuredLogger(object):
    """结构化日志（JSON 格式）"""

    def __init__(self, name):
        self.logger = logging.getLogger(name)
        self.name = name

    def log(self, level, message, **kwargs):
        """记录结构化日志"""
        import json
        entry = {
            "timestamp": time.strftime("%Y-%m-%dT%H:%M:%S"),
            "level": level,
            "logger": self.name,
            "message": message,
        }
        entry.update(kwargs)
        print("[LOG] " + json.dumps(entry, ensure_ascii=False))

    def info(self, message, **kwargs):
        self.log("INFO", message, **kwargs)

    def error(self, message, **kwargs):
        self.log("ERROR", message, **kwargs)

    def warning(self, message, **kwargs):
        self.log("WARN", message, **kwargs)

# 使用结构化日志
print("\n--- 结构化日志 ---")
slog = StructuredLogger("api_server")
slog.info("用户登录", user_id=123, ip="192.168.1.1", method="password")
slog.error("API 调用失败", endpoint="/api/users", status=500, duration_ms=350)
slog.warning("请求超时", endpoint="/api/search", timeout=30)


# ============================================================
# 五、文件监控与批量处理
# ============================================================

print("\n" + "=" * 60)
print("五、文件监控与批量处理")
print("=" * 60)

# --- 5.1 目录监控 ---
class DirectoryWatcher(object):
    """目录变更监控"""

    def __init__(self, path):
        self.path = path
        self._snapshot = {}

    def _take_snapshot(self):
        """获取当前快照"""
        snapshot = {}
        try:
            for entry in os.listdir(self.path):
                full_path = os.path.join(self.path, entry)
                if os.path.isfile(full_path):
                    stat = os.stat(full_path)
                    snapshot[entry] = {
                        'size': stat.st_size,
                        'mtime': stat.st_mtime
                    }
        except Exception:
            pass
        return snapshot

    def check_changes(self):
        """检查变更"""
        current = self._take_snapshot()

        # 首次扫描
        if not self._snapshot:
            self._snapshot = current
            return {"added": list(current.keys()), "removed": [], "modified": []}

        added = []
        removed = []
        modified = []

        # 新增文件
        for name, info in current.items():
            if name not in self._snapshot:
                added.append(name)
            elif (current[name]['size'] != self._snapshot[name]['size'] or
                current[name]['mtime'] != self._snapshot[name]['mtime']):
                modified.append(name)

        # 删除文件
        for name in self._snapshot:
            if name not in current:
                removed.append(name)

        self._snapshot = current
        return {"added": added, "removed": removed, "modified": modified}

# 使用目录监控
print("\n--- 目录监控 ---")
watch_dir = "watch_test"
if not os.path.exists(watch_dir):
    os.makedirs(watch_dir)

watcher = DirectoryWatcher(watch_dir)

# 初始扫描
changes = watcher.check_changes()
print("初始扫描: 新增{}个文件".format(len(changes['added'])))

# 添加文件
with open(os.path.join(watch_dir, "a.txt"), "w") as f:
    f.write("hello")
    time.sleep(0.1)
    changes = watcher.check_changes()
    print("添加 a.txt 后: {}".format(changes))

# 修改文件
with open(os.path.join(watch_dir, "a.txt"), "a") as f:
    f.write(" world")
    time.sleep(0.1)
    changes = watcher.check_changes()
    print("修改 a.txt 后: {}".format(changes))

# 删除文件
os.remove(os.path.join(watch_dir, "a.txt"))
time.sleep(0.1)
changes = watcher.check_changes()
print("删除 a.txt 后: {}".format(changes))

# 清理
os.rmdir(watch_dir) if os.path.exists(watch_dir) else None

# --- 5.2 批量数据处理 ---
print("\n--- 批量数据处理 ---")

class BatchProcessor(object):
    """批量数据处理框架"""

    def __init__(self, batch_size=100):
        self.batch_size = batch_size

    def process_batch(self, items, process_func):
        """分批处理"""
        total = len(items)
        for i in range(0, total, self.batch_size):
            batch = items[i:i + self.batch_size]
            results = [process_func(item) for item in batch]
            print(" 批次 {}: 处理 {} 条, 成功 {} 条".format(
                i // self.batch_size + 1, len(batch), sum(1 for r in results if r)))

    def parallel_process(self, items, process_func, workers=4):
        """并行处理（使用线程池）"""
        from concurrent.futures import ThreadPoolExecutor
        with ThreadPoolExecutor(max_workers=workers) as executor:
            results = list(executor.map(process_func, items))
            return results

# 使用批量处理
data_items = list(range(1, 251)) # 250条数据

def process_item(item):
    """模拟处理函数"""
    return item % 3 != 0 # 1/3的数据"失败"

processor = BatchProcessor(batch_size=50)
print("批量处理 250 条数据:")
processor.process_batch(data_items, process_item)


# ============================================================
# 六、Docker 容器化
# ============================================================

print("\n" + "=" * 60)
print("六、Docker 容器化")
print("=" * 60)

# --- 6.1 Docker 概念 ---
"""
Docker: 容器化部署工具

核心概念:
Image (镜像): 只读模板，包含应用+环境
Container (容器): 镜像的运行实例
Dockerfile: 镜像构建脚本
Registry: 镜像仓库（Docker Hub / 私有仓库）
Volume: 数据卷（持久化存储）
Network: 容器网络

常用命令:
docker build -t myapp . # 构建镜像
docker run -p 8080:80 myapp # 运行容器
docker ps # 查看运行容器
docker images # 查看镜像
docker stop <container> # 停止容器
docker rm <container> # 删除容器
docker exec -it <container> bash # 进入容器
docker logs <container> # 查看日志
docker-compose up -d # 启动多服务
"""

# --- 6.2 Dockerfile 示例 ---
DOCKERFILE_PYTHON = """
# Python 应用 Dockerfile
FROM python:3.9-slim

# 设置工作目录
WORKDIR /app

# 安装系统依赖
RUN apt-get update && apt-get install -y \\
gcc \\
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
CMD ["python", "-m", "uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
"""
print("\n--- Python Dockerfile ---")
print(DOCKERFILE_PYTHON[:80] + "...")

# --- 6.3 docker-compose 示例 ---
DOCKER_COMPOSE = """
# docker-compose.yml
version: '3.8'

services:
app:
build: .
ports:
- "8000:8000"
environment:
- DATABASE_URL=postgresql://user:pass@db:5432/mydb
- REDIS_URL=redis://redis:6379/0
depends_on:
- db
- redis
restart: always

db:
image: postgres:15
environment:
POSTGRES_USER: user
POSTGRES_PASSWORD: pass
POSTGRES_DB: mydb
volumes:
- db_data:/var/lib/postgresql/data
ports:
- "5432:5432"

redis:
image: redis:7-alpine
ports:
- "6379:6379"
volumes:
- redis_data:/data

nginx:
image: nginx:alpine
ports:
- "80:80"
volumes:
- ./nginx.conf:/etc/nginx/conf.d/default.conf
depends_on:
- app

volumes:
db_data:
redis_data:
"""
print("\n--- docker-compose ---")
print(DOCKER_COMPOSE[:80] + "...")

# --- 6.4 多阶段构建 ---
MULTISTAGE_DOCKER = """
# 多阶段构建（减小镜像大小）

# 阶段1: 构建
FROM python:3.9 AS builder
WORKDIR /app
COPY requirements.txt .
RUN pip install --user --no-cache-dir -r requirements.txt
COPY . .
RUN python -m compileall .

# 阶段2: 运行（更小的基础镜像）
FROM python:3.9-slim
WORKDIR /app
COPY --from=builder /root/.local /root/.local
COPY --from=builder /app .
ENV PATH=/root/.local/bin:$PATH
EXPOSE 8000
CMD ["python", "-m", "uvicorn", "main:app", "--host", "0.0.0.0"]
"""
print("\n--- 多阶段构建 ---")
print(MULTISTAGE_DOCKER[:80] + "...")


# ============================================================
# 七、Nginx 反向代理
# ============================================================

print("\n" + "=" * 60)
print("七、Nginx 反向代理")
print("=" * 60)

NGINX_CONFIG = """
# nginx.conf - 反向代理配置

# 负载均衡
upstream backend {
server 127.0.0.1:8000 weight=3;
server 127.0.0.1:8001 weight=2;
server 127.0.0.1:8002 weight=1;
# 健康检查
health_check interval=10s fails=3 passes=2;
}

server {
listen 80;
server_name api.example.com;

# 日志
access_log /var/log/nginx/access.log;
error_log /var/log/nginx/error.log;

# API 反向代理
location /api/ {
proxy_pass http://backend;
proxy_set_header Host $host;
proxy_set_header X-Real-IP $remote_addr;
proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
proxy_set_header X-Forwarded-Proto $scheme;

# WebSocket 支持
proxy_http_version 1.1;
proxy_set_header Upgrade $http_upgrade;
proxy_set_header Connection "upgrade";

# 超时设置
proxy_connect_timeout 5s;
proxy_send_timeout 30s;
proxy_read_timeout 60s;
}

# 静态文件
location /static/ {
root /var/www/;
expires 30d;
add_header Cache-Control "public, immutable";
}

# 文件上传大小限制
client_max_body_size 50M;

# SSL 配置
# listen 443 ssl;
# ssl_certificate /etc/nginx/ssl/cert.pem;
# ssl_certificate_key /etc/nginx/ssl/key.pem;
# ssl_protocols TLSv1.2 TLSv1.3;
}
"""
print("\n--- Nginx 配置 ---")
print(NGINX_CONFIG[:80] + "...")


# ============================================================
# 八、CI/CD 持续集成
# ============================================================

print("\n" + "=" * 60)
print("八、CI/CD 持续集成")
print("=" * 60)

GITLAB_CI = """
# .gitlab-ci.yml

stages:
- test
- build
- deploy

# 测试阶段
test:
stage: test
image: python:3.9
script:
- pip install -r requirements.txt
- pip install pytest
- pytest --cov=app --cov-report=xml
- flake8 app/
artifacts:
reports:
coverage_report:
coverage_format: cobertura
path: coverage.xml
only:
- main
- merge_requests

# 构建阶段
build:
stage: build
image: docker:20
services:
- docker:20-dind
script:
- docker build -t myapp:$CI_COMMIT_SHORT_SHA .
- docker tag myapp:$CI_COMMIT_SHORT_SHA registry.example.com/myapp:$CI_COMMIT_SHORT_SHA
- docker push registry.example.com/myapp:$CI_COMMIT_SHORT_SHA
only:
- main
dependencies:
- test

# 部署阶段
deploy:
stage: deploy
image: bitnami/kubectl:latest
script:
- kubectl set image deployment/myapp myapp=registry.example.com/myapp:$CI_COMMIT_SHORT_SHA
- kubectl rollout status deployment/myapp
only:
- main
when: manual
"""
print("\n--- GitLab CI 配置 ---")
print(GITLAB_CI[:80] + "...")


# ============================================================
# 九、最佳实践
# ============================================================

print("\n" + "=" * 60)
print("九、最佳实践")
print("=" * 60)

BEST_PRACTICES = """
1. 日志规范
- 结构化日志（JSON 格式）
- 分级记录（DEBUG/INFO/WARN/ERROR）
- 日志轮转（按大小/按时间）
- 敏感信息脱敏

2. 错误处理
- 外部操作必须 try-except
- 异常不吞没，至少记录日志
- 错误后恢复初始状态
- 使用上下文管理器释放资源

3. 定时任务
- 幂等设计（重复执行不报错）
- 错误重试机制
- 超时保护
- 任务锁（防止并发执行）

4. 文件处理
- 使用 with 语句管理文件句柄
- 大文件分块读取
- 临时文件用完即删
- 文件路径用 os.path.join 拼接

5. Docker 最佳实践
- 使用 .dockerignore 减小镜像
- 多阶段构建减小体积
- 不以 root 运行应用
- 使用 health check
- 环境变量传递配置

6. 监控告警
- CPU/内存/磁盘阈值告警
- 应用日志异常检测
- 服务健康检查
- 告警去重（避免告警风暴）

7. 安全
- 不在代码中硬编码密钥
- 使用环境变量/密钥管理
- 文件权限最小化
- 依赖定期更新
"""
print(BEST_PRACTICES)


# ============================================================
# 总结
# ============================================================

print("=" * 60)
print("自动化与运维完整学习指南 - 全部内容执行完毕！")
print("=" * 60)

"""
自动化运维学习路线推荐:

入门阶段:
1. 文件操作: CSV/Excel 读写
2. subprocess: 执行系统命令
3. logging: 日志记录
4. schedule: 定时任务

进阶阶段:
5. 批量处理: 大文件分块、多线程
6. 文件监控: 目录变更检测
7. Docker: 容器化部署
8. Nginx: 反向代理配置

高级阶段:
9. CI/CD: 自动化构建部署
10. K8s: 容器编排
11. 监控: Prometheus + Grafana
12. 日志收集: ELK Stack

实践项目建议:
1. 自动备份脚本: 定时备份数据库到对象存储
2. Excel 批处理器: 多个 Excel 合并/拆分
3. 服务监控: 定时检查 API 可用性并告警
4. Docker 部署: 编写 Dockerfile + docker-compose
"""
