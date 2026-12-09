# backend/tests/conftest.py
# pytest 配置：确保 backend 目录在 sys.path 上，`app` 包可被 import（与 CI 运行方式解耦）。
import os
import sys

_BACKEND = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _BACKEND not in sys.path:
    sys.path.insert(0, _BACKEND)
