# AI智能体大学生职业生涯规划系统

当前已完成新版 16 表数据基础和 M1 权限闭环：统一 API 契约、四角色认证、刷新令牌轮换、学生档案与隐私偏好、导师关系授权及脱敏审计查询。M2–M10 正按模块连续迁移。

## 本地验证

```powershell
cd backend; .\.venv\Scripts\python.exe -m pytest -q -p no:cacheprovider
cd ..\frontend; pnpm test --run; pnpm build
```

## 容器启动

复制 `.env.example` 为 `.env` 并更换密钥，然后运行 `docker compose up --build -d`，访问 http://localhost:8080 。新版接口入口为 `/api`，响应结构为 `Result<T>{code,message,data,trace_id}`。

演示账号如下，统一密码为 `Demo!2026`（不得用于生产）：

| 角色 | 账号 |
| --- | --- |
| 学生 | `20260001` |
| 职业导师/辅导员 | `T20260001` |
| 就业中心管理员 | `E20260001` |
| 系统管理员 | `admin` |

详见 [部署说明](docs/deployment.md)、[演示脚本](docs/demo-script.md)和[需求追踪](docs/requirements-traceability.md)。

## 当前阶段说明

- PostgreSQL 已严格重建为新版 16 张核心业务表，开发数据不兼容旧 MVP 数据。
- `/api/v1` 仅作为尚未迁移模块的临时兼容入口；新版前端会话和 M1 页面只使用 `/api`。
- 高校统一认证、短信、邮件和商业对象存储通过后续适配器接入，当前开发环境不依赖这些外部服务。
