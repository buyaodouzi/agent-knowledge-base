"""SSRF 防护 + 生产密钥校验 单测（纯函数，无 DB/Qdrant/LLM 依赖）。"""
import ipaddress

import pytest
from fastapi import HTTPException

from app.api.v1.tools import _check_ip, _validate_url


# ---- SSRF 防护 ----
def test_validate_url_allows_public_ip():
    _validate_url("http://8.8.8.8/")  # 公网 IP，直接放行（不触发 DNS）


def test_validate_url_blocks_cloud_metadata():
    with pytest.raises(HTTPException):
        _validate_url("http://169.254.169.254/latest/meta-data/")


def test_validate_url_blocks_loopback_ip():
    with pytest.raises(HTTPException):
        _validate_url("http://127.0.0.1:8000/api")


def test_validate_url_blocks_private_ip():
    with pytest.raises(HTTPException):
        _validate_url("http://10.0.0.5/")


def test_validate_url_blocks_localhost_hostname():
    with pytest.raises(HTTPException):
        _validate_url("http://localhost/")


def test_validate_url_blocks_non_http_scheme():
    with pytest.raises(HTTPException):
        _validate_url("ftp://example.com/file")


def test_validate_url_blocks_missing_host():
    with pytest.raises(HTTPException):
        _validate_url("http:///no-host")


def test_check_ip_rejects_loopback_and_private():
    with pytest.raises(HTTPException):
        _check_ip(ipaddress.ip_address("127.0.0.1"))
    with pytest.raises(HTTPException):
        _check_ip(ipaddress.ip_address("10.0.0.1"))
    with pytest.raises(HTTPException):
        _check_ip(ipaddress.ip_address("169.254.169.254"))


# ---- 生产密钥校验（admin）----
def test_admin_prod_rejects_default_secret():
    from app.core.config import Settings

    with pytest.raises(ValueError):
        Settings(
            _env_file=None,
            app_env="prod",
            jwt_secret="change-me-in-production",
            service_api_key="",
            mysql_password="change_me",
        )


def test_admin_prod_accepts_strong_secret():
    from app.core.config import Settings

    s = Settings(
        _env_file=None,
        app_env="prod",
        jwt_secret="a-strong-secret-value",
        service_api_key="svc-internal-key",
        mysql_password="P@ssw0rd!",
    )
    assert s.is_dev is False
