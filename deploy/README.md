<!-- deploy/README.md —— 作用：说明本目录各部署与启动文件的用途 -->
# deploy 目录说明

| 文件 | 作用 |
| --- | --- |
| `docker-compose.yml` | 本地开发只起 MySQL 8 容器（含 utf8mb4 与健康检查） |
| `start-dev.ps1` | 一键启动 MySQL + 后端 + 前端三个进程 |
| `dev-server.ps1` | 前端 dev server 管理：独立窗口/后台启动、按端口停止、状态查询 |
| `nginx.conf` | 反向代理示例：静态资源 + /api 转发 + 关闭流式缓冲 |

## 常用命令
```powershell
docker compose -f deploy/docker-compose.yml up -d      # 启动 MySQL
docker compose -f deploy/docker-compose.yml logs -f    # 查看日志
docker compose -f deploy/docker-compose.yml down       # 停止（保留数据卷）
docker compose -f deploy/docker-compose.yml down -v    # 停止并删除数据卷（清库）
pwsh -File deploy/start-dev.ps1                        # 一键启动全部
```