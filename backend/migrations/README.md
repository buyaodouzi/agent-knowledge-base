<!-- backend/migrations/README.md —— 作用：说明数据库版本迁移目录（Alembic）的用途与命令 -->
# 数据库迁移目录（Alembic）

本目录存放数据库结构变更的版本化脚本。**禁止手改线上表结构**，一律通过迁移脚本演进。

## 初始化（仅一次）
```powershell
cd backend
alembic init migrations
```

## 常用命令
```powershell
alembic revision --autogenerate -m "创建文档与切片表"   # 依据 ORM 模型生成迁移脚本
alembic upgrade head                                    # 升级到最新版本
alembic downgrade -1                                    # 回退一个版本
alembic current                                         # 查看当前版本
```

## 约定
- 每次改 `app/models/` 后都要生成一次迁移脚本，并与代码同一提交。
- 迁移脚本需人工复核，尤其是删列、改类型、加唯一索引。