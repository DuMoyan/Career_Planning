# 部署说明

系统由 PostgreSQL、Redis、FastAPI 后端和 Nginx 前端四个服务组成。PostgreSQL 与上传文件使用命名卷；后端启动前执行 Alembic 迁移；Nginx 对 SSE 禁用缓冲并为 SPA 提供回退。

1. 安装 Docker Desktop，复制 `.env.example` 为 `.env` 并设置随机 `JWT_SECRET`。如需调用模型，再填写 `MODEL_BASE_URL`、`MODEL_API_KEY` 和 `MODEL_NAME`。
2. 执行 `docker compose build`、`docker compose up -d`、`docker compose ps`。
3. 执行 `docker compose exec backend python -m app.cli.seed`。该命令可重复执行，不会重复创建四个演示账号或角色字典。
4. 执行 `powershell -ExecutionPolicy Bypass -File scripts/smoke.ps1`。脚本验证新版健康检查、四角色登录、学生档案更新、导师分配、学生撤回和脱敏审计查询。

## 演示账号

| 角色 | 账号 | 密码 |
| --- | --- | --- |
| 学生 | `20260001` | `Demo!2026` |
| 职业导师/辅导员 | `T20260001` | `Demo!2026` |
| 就业中心管理员 | `E20260001` | `Demo!2026` |
| 系统管理员 | `admin` | `Demo!2026` |

所有新版接口使用 `/api` 前缀和统一 `Result<T>` 响应。部署完成后应立即替换演示密码和 `JWT_SECRET`，并通过 HTTPS 暴露服务。

生产模式使用 PostgreSQL 保存业务数据、Redis 承载缓存与后续队列，并将上传文件保存到 `uploads` 命名卷。生产环境需删除或停用演示账号、启用 HTTPS、对象存储、集中日志和密钥管理；FastAPI 进程内后台任务可按规模替换为独立任务队列。
