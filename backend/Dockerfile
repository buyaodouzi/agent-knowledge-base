# ---- 后端镜像：FastAPI + Uvicorn（管理后台）----
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

# 先安装依赖（利用镜像层缓存，走清华源加速）
COPY requirements.txt ./
RUN pip install --no-cache-dir --default-timeout=120 -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple

# 再拷贝应用代码
COPY app/ app/

EXPOSE 8000

# 启动前初始化数据库（幂等：只建不存在的表），再启动服务
CMD ["sh", "-c", "python -m app.db.init_db && uvicorn app.main:app --host 0.0.0.0 --port 8000"]
