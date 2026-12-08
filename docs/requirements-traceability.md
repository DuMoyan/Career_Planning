# 需求追踪矩阵

| 能力 | API/页面 | 自动化证据 | 状态 |
|---|---|---|---|
| 认证、RBAC、审计 | `/auth`、角色路由 | `test_auth_api.py`、`LoginPage.spec.ts` | 已实现 |
| 档案、隐私授权、测评 | `/profiles`、`/consents`、`/assessments` | Task 3–4 后端与 Task 11 前端测试 | 已实现 |
| 能力证据、目标与 Gap | `/competencies`、`/targets` | Task 5–6、`competency.spec.ts`、`targets.spec.ts` | 已实现 |
| 规划生成与版本 | `/agent-runs`、`/plans` | `test_planning_growth_v1_api.py`、`planning.spec.ts` | 已实现并验证 |
| 任务、打卡、周报 | `/tasks`、`/weekly-reports` | `test_planning_growth_v1_api.py`、前端测试 | 已实现并验证 |
| 求职/升学去向跟踪 | `/outcomes`、`/outcomes/{id}/stage` | `test_operations_v1_api.py`、`outcomes.spec.ts` | 已实现并验证 |
| 导师协同 | `/mentor/students`、批注、约谈 | `test_operations_v1_api.py`、`mentor.spec.ts` | 已实现并验证 |
| 管理中心 | `/admin/dashboard`、脱敏导出、审计检索 | `test_operations_v1_api.py`、`admin.spec.ts` | 已实现并验证 |
| 四服务容器与冒烟 | `compose.yaml`、`scripts/smoke.ps1` | Docker 构建成功，四服务健康；容器入口真实 HTTP 冒烟 8/8 PASS | 已实现并验证 |
| 生产数据持久化 | SQLAlchemy 仓储、PostgreSQL、上传命名卷 | `test_persistent_runtime.py`；容器写入、重启、重读验证 | 已实现并验证 |
| 模型配置与异步恢复 | OpenAI 兼容适配器、后台运行、轮询/SSE | `test_openai_compatible_model.py`、`test_ai_run_api.py`、`planning.spec.ts` | 已实现并验证 |

外部集成延期范围：真实招聘平台同步、学校统一身份认证、生产模型供应商运维配置、分布式任务队列和移动端原生应用。
