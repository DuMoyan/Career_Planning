from dataclasses import asdict
from datetime import UTC, date, datetime, timedelta
from uuid import uuid4

from app.core.errors import BizError
from app.repositories.planning_v1 import GoalData, PlanData, RunData, TaskData
from app.repositories.target_v1 import TargetV1Repository
from app.services.events import EventService


class PlanningV1Service:
    def __init__(self, repository, targets: TargetV1Repository, events: EventService) -> None:
        self.repository = repository
        self.targets = targets
        self.events = events

    async def create_goal(self, student_id: int, payload: dict, role: str, trace_id: str) -> dict:
        target = await self.targets.get(payload["target_id"])
        if target is None or target.status != "PUBLISHED":
            raise BizError("TARGET_NOT_FOUND", "目标不存在或未发布", 404)
        goal = await self.repository.save_goal(
            GoalData(
                student_id=student_id,
                goal_type=target.target_type,
                target_id=target.target_id,
                target_title=target.target_name,
                is_primary=payload.get("is_primary", True),
                priority_weight=payload.get("priority_weight", 1),
                target_date=payload.get("target_date"),
                weekly_hours=payload.get("weekly_hours", 5),
                constraints=payload.get("constraints"),
            )
        )
        await self._event(
            student_id, role, "M5", "GOAL_CREATE", "career_goal", goal.goal_id, trace_id
        )
        return asdict(goal)

    async def list_goals(self, student_id: int) -> list[dict]:
        return [asdict(x) for x in await self.repository.list_goals(student_id)]

    async def generate(self, student_id: int, goal_id: int, role: str, trace_id: str) -> dict:
        goal = await self.repository.get_goal(student_id, goal_id)
        if goal is None or goal.goal_status != "ACTIVE":
            raise BizError("GOAL_NOT_FOUND", "有效目标不存在", 404)
        now = datetime.now(UTC)
        goal_snapshot = asdict(goal)
        goal_snapshot["weekly_hours"] = float(goal.weekly_hours)
        goal_snapshot["priority_weight"] = float(goal.priority_weight)
        if goal.target_date:
            goal_snapshot["target_date"] = goal.target_date.isoformat()
        run = await self.repository.save_run(
            RunData(
                run_uuid=str(uuid4()),
                student_id=student_id,
                goal_id=goal_id,
                input_snapshot={"goal": goal_snapshot},
                validation_result={"valid": True, "mode": "RULES"},
                started_at=now,
                finished_at=now,
            )
        )
        existing = await self.repository.list_plans(student_id)
        version = f"{sum(x.goal_id == goal_id for x in existing) + 1}.0"
        milestones = self._milestones(goal)
        plan = await self.repository.save_plan(
            PlanData(
                student_id=student_id,
                goal_id=goal_id,
                version_no=version,
                agent_run_id=run.run_id,
                plan_content={
                    "title": f"{goal.target_title}成长规划",
                    "summary": "按目标倒排，以学习、实践、复盘形成可执行闭环。",
                    "weekly_hours": float(goal.weekly_hours),
                },
                milestone_count=len(milestones),
                milestones=milestones,
            )
        )
        await self._event(
            student_id, role, "M5", "PLAN_GENERATE", "career_plan", plan.plan_id, trace_id
        )
        return {**asdict(run), "plan_id": plan.plan_id, "plan": asdict(plan)}

    async def get_run(self, student_id: int, run_uuid: str) -> dict:
        run = await self.repository.get_run(student_id, run_uuid)
        if run is None:
            raise BizError("RUN_NOT_FOUND", "规划运行不存在", 404)
        plans = await self.repository.list_plans(student_id)
        plan = next((x for x in plans if x.agent_run_id == run.run_id), None)
        return {**asdict(run), "plan_id": plan.plan_id if plan else None}

    async def list_plans(self, student_id: int) -> list[dict]:
        return [asdict(x) for x in await self.repository.list_plans(student_id)]

    async def get_plan(self, student_id: int, plan_id: int) -> dict:
        plan = await self._plan(student_id, plan_id)
        return asdict(plan)

    async def activate(self, student_id: int, plan_id: int, role: str, trace_id: str) -> dict:
        plan = await self._plan(student_id, plan_id)
        if plan.plan_status == "ACTIVE":
            tasks = [
                x for x in await self.repository.list_tasks(student_id) if x.plan_id == plan_id
            ]
            return {**asdict(plan), "task_count": len(tasks)}
        if plan.plan_status != "DRAFT":
            raise BizError("PLAN_STATE_CONFLICT", "只有草案可以激活", 409)
        tasks = self._tasks(plan)
        activated = await self.repository.activate(plan, tasks)
        await self._event(student_id, role, "M5", "PLAN_ACTIVATE", "career_plan", plan_id, trace_id)
        return {**asdict(activated), "task_count": len(tasks)}

    async def list_tasks(self, student_id: int, status: str | None = None) -> list[dict]:
        tasks = await self.repository.list_tasks(student_id)
        return [asdict(x) for x in tasks if not status or x.status == status]

    async def update_task(
        self, student_id: int, task_id: int, status: str, role: str, trace_id: str
    ) -> dict:
        task = await self._task(student_id, task_id)
        allowed = {
            "TODO": {"DOING", "DONE", "DELAYED"},
            "DOING": {"TODO", "DONE", "DELAYED"},
            "DELAYED": {"DOING", "DONE"},
            "DONE": set(),
        }
        if status != task.status and status not in allowed.get(task.status, set()):
            raise BizError("TASK_STATE_CONFLICT", "任务状态流转不合法", 409)
        task.status = status
        saved = await self.repository.save_task(task)
        await self._event(student_id, role, "M6", "TASK_UPDATE", "growth_task", task_id, trace_id)
        return asdict(saved)

    async def checkin(
        self,
        student_id: int,
        task_id: int,
        payload: dict,
        key: str | None,
        role: str,
        trace_id: str,
    ) -> dict:
        task = await self._task(student_id, task_id)
        item = await self.repository.add_checkin(task, payload, key)
        await self._event(
            student_id, role, "M6", "TASK_CHECKIN", "task_checkin", item["checkin_id"], trace_id
        )
        return item

    async def list_checkins(self, student_id: int, task_id: int) -> list[dict]:
        await self._task(student_id, task_id)
        return await self.repository.list_checkins(student_id, task_id)

    async def generate_report(
        self, student_id: int, week_start: date, role: str, trace_id: str
    ) -> dict:
        start = week_start - timedelta(days=week_start.weekday())
        report = await self.repository.save_report(student_id, start, start + timedelta(days=6))
        await self._event(
            student_id,
            role,
            "M7",
            "WEEKLY_REPORT_GENERATE",
            "growth_weekly_report",
            report["report_id"],
            trace_id,
        )
        return report

    async def list_reports(self, student_id: int) -> list[dict]:
        return await self.repository.list_reports(student_id)

    async def list_alerts(self, student_id: int) -> list[dict]:
        return await self.repository.list_alerts(student_id)

    async def _plan(self, student_id: int, plan_id: int):
        plan = await self.repository.get_plan(student_id, plan_id)
        if plan is None:
            raise BizError("PLAN_NOT_FOUND", "规划不存在", 404)
        return plan

    async def _task(self, student_id: int, task_id: int):
        task = await self.repository.get_task(student_id, task_id)
        if task is None:
            raise BizError("TASK_NOT_FOUND", "任务不存在", 404)
        return task

    @staticmethod
    def _milestones(goal: GoalData) -> list[dict]:
        end = goal.target_date or date.today() + timedelta(days=180)
        span = max((end - date.today()).days, 21)
        names = ("夯实核心能力", "完成项目实践", "整理成果并模拟应聘")
        return [
            {
                "no": i,
                "title": name,
                "due_date": (date.today() + timedelta(days=span * i // 3)).isoformat(),
            }
            for i, name in enumerate(names, 1)
        ]

    @staticmethod
    def _tasks(plan: PlanData) -> list[TaskData]:
        hours = max(float(plan.plan_content.get("weekly_hours", 5)) / 3, 0.5)
        titles = ("学习目标岗位核心知识", "完成一个可展示的实践成果", "复盘进展并更新求职材料")
        return [
            TaskData(
                student_id=plan.student_id,
                plan_id=plan.plan_id,
                week_no=i,
                task_title=title,
                task_detail=title,
                priority="P0" if i == 1 else "P1",
                estimated_hours=round(hours, 1),
                due_date=date.today() + timedelta(days=7 * i),
                acceptance_criteria="提交可核验的学习或实践记录",
                sort_no=i,
                milestone_no=i,
            )
            for i, title in enumerate(titles, 1)
        ]

    async def _event(
        self,
        student_id: int,
        role: str,
        module: str,
        action: str,
        biz_type: str,
        biz_id: int,
        trace_id: str,
    ) -> None:
        await self.events.record(
            event_type="AUDIT",
            actor_id=student_id,
            actor_role=role,
            module_code=module,
            action_code=action,
            biz_type=biz_type,
            biz_id=biz_id,
            trace_id=trace_id,
        )
