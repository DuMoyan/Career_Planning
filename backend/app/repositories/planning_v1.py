from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import UTC, date, datetime

from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.v1.growth import GrowthTask, GrowthWeeklyReport, SysEvent, TaskCheckin
from app.models.v1.planning import AgentRun, CareerGoal, CareerPlan


@dataclass(slots=True)
class GoalData:
    goal_id: int = 0
    student_id: int = 0
    goal_type: str = "POSITION"
    target_id: int | None = None
    target_title: str = ""
    is_primary: bool = True
    priority_weight: float = 1.0
    target_date: date | None = None
    weekly_hours: float = 5
    constraints: dict | None = None
    goal_status: str = "ACTIVE"


@dataclass(slots=True)
class RunData:
    run_id: int = 0
    run_uuid: str = ""
    student_id: int = 0
    goal_id: int = 0
    run_type: str = "PLAN"
    run_status: str = "COMPLETED"
    current_step: str = "FINISHED"
    generation_mode: str = "RULES"
    input_snapshot: dict = field(default_factory=dict)
    validation_result: dict = field(default_factory=dict)
    started_at: datetime | None = None
    finished_at: datetime | None = None


@dataclass(slots=True)
class PlanData:
    plan_id: int = 0
    student_id: int = 0
    goal_id: int = 0
    version_no: str = "1.0"
    agent_run_id: int | None = None
    plan_content: dict = field(default_factory=dict)
    feasibility_score: float = 80
    plan_status: str = "DRAFT"
    is_current: bool = False
    milestone_count: int = 0
    milestones: list[dict] = field(default_factory=list)


@dataclass(slots=True)
class TaskData:
    task_id: int = 0
    student_id: int = 0
    plan_id: int = 0
    week_no: int = 1
    task_title: str = ""
    task_detail: str = ""
    priority: str = "P1"
    estimated_hours: float = 1
    due_date: date | None = None
    acceptance_criteria: str = ""
    status: str = "TODO"
    source_type: str = "AGENT"
    checkin_count: int = 0
    sort_no: int = 0
    milestone_no: int | None = None


class InMemoryPlanningV1Repository:
    def __init__(self) -> None:
        self.goals: dict[int, GoalData] = {}
        self.runs: dict[int, RunData] = {}
        self.plans: dict[int, PlanData] = {}
        self.tasks: dict[int, TaskData] = {}
        self.checkins: dict[int, dict] = {}
        self.reports: dict[int, dict] = {}
        self.alerts: dict[int, dict] = {}
        self.ids = {
            "goal": 1,
            "run": 1,
            "plan": 1,
            "task": 1,
            "checkin": 1,
            "report": 1,
            "alert": 1,
        }

    def _id(self, kind: str) -> int:
        value = self.ids[kind]
        self.ids[kind] += 1
        return value

    async def save_goal(self, item: GoalData) -> GoalData:
        if item.is_primary:
            for old in self.goals.values():
                if old.student_id == item.student_id:
                    old.is_primary = False
        if not item.goal_id:
            item.goal_id = self._id("goal")
        self.goals[item.goal_id] = item
        return item

    async def list_goals(self, student_id: int) -> list[GoalData]:
        return [x for x in self.goals.values() if x.student_id == student_id]

    async def get_goal(self, student_id: int, goal_id: int) -> GoalData | None:
        item = self.goals.get(goal_id)
        return item if item and item.student_id == student_id else None

    async def save_run(self, item: RunData) -> RunData:
        item.run_id = item.run_id or self._id("run")
        self.runs[item.run_id] = item
        return item

    async def get_run(self, student_id: int, run_uuid: str) -> RunData | None:
        return next(
            (
                x
                for x in self.runs.values()
                if x.student_id == student_id and x.run_uuid == run_uuid
            ),
            None,
        )

    async def save_plan(self, item: PlanData) -> PlanData:
        item.plan_id = item.plan_id or self._id("plan")
        self.plans[item.plan_id] = item
        return item

    async def get_plan(self, student_id: int, plan_id: int) -> PlanData | None:
        item = self.plans.get(plan_id)
        return item if item and item.student_id == student_id else None

    async def list_plans(self, student_id: int) -> list[PlanData]:
        return [x for x in self.plans.values() if x.student_id == student_id]

    async def activate(self, plan: PlanData, tasks: list[TaskData]) -> PlanData:
        for old in self.plans.values():
            if old.student_id == plan.student_id and old.goal_id == plan.goal_id:
                old.is_current = False
                if old.plan_id != plan.plan_id and old.plan_status == "ACTIVE":
                    old.plan_status = "ARCHIVED"
        plan.plan_status, plan.is_current = "ACTIVE", True
        for task in tasks:
            task.task_id = self._id("task")
            self.tasks[task.task_id] = task
        return plan

    async def list_tasks(self, student_id: int) -> list[TaskData]:
        return [x for x in self.tasks.values() if x.student_id == student_id]

    async def get_task(self, student_id: int, task_id: int) -> TaskData | None:
        item = self.tasks.get(task_id)
        return item if item and item.student_id == student_id else None

    async def save_task(self, item: TaskData) -> TaskData:
        self.tasks[item.task_id] = item
        return item

    async def add_checkin(self, task: TaskData, payload: dict, key: str | None) -> dict:
        if key:
            found = next((x for x in self.checkins.values() if x["idempotency_key"] == key), None)
            if found:
                return found
        checkin = {
            "checkin_id": self._id("checkin"),
            "task_id": task.task_id,
            "student_id": task.student_id,
            **payload,
            "idempotency_key": key,
            "checkin_date": date.today(),
            "created_at": datetime.now(UTC),
        }
        self.checkins[checkin["checkin_id"]] = checkin
        task.checkin_count += 1
        return checkin

    async def list_checkins(self, student_id: int, task_id: int) -> list[dict]:
        return [
            x
            for x in self.checkins.values()
            if x["student_id"] == student_id and x["task_id"] == task_id
        ]

    async def save_report(self, student_id: int, start: date, end: date) -> dict:
        found = next(
            (
                x
                for x in self.reports.values()
                if x["student_id"] == student_id and x["week_start"] == start
            ),
            None,
        )
        if found:
            return found
        tasks = await self.list_tasks(student_id)
        completed = sum(x.status == "DONE" for x in tasks)
        actual = sum(
            float(x["actual_hours"])
            for x in self.checkins.values()
            if x["student_id"] == student_id and start <= x["checkin_date"] <= end
        )
        report = {
            "report_id": self._id("report"),
            "student_id": student_id,
            "week_start": start,
            "week_end": end,
            "task_count": len(tasks),
            "completed_count": completed,
            "completion_rate": round(completed * 100 / len(tasks), 2) if tasks else 0,
            "estimated_hours": sum(float(x.estimated_hours) for x in tasks),
            "actual_hours": actual,
            "advice": "保持当前节奏" if completed else "先完成一项最高优先级任务",
            "action": "CONTINUE" if completed else "ADJUST",
            "version_no": 1,
        }
        self.reports[report["report_id"]] = report
        if tasks and not completed:
            alert = {
                "event_id": self._id("alert"),
                "event_type": "ALERT",
                "title": "本周任务尚未完成",
                "content": report["advice"],
                "severity": "MEDIUM",
                "status": "OPEN",
                "created_at": datetime.now(UTC),
            }
            self.alerts[alert["event_id"]] = alert
        return report

    async def list_reports(self, student_id: int) -> list[dict]:
        return [x for x in self.reports.values() if x["student_id"] == student_id]

    async def list_alerts(self, student_id: int) -> list[dict]:
        return list(self.alerts.values())


class SqlAlchemyPlanningV1Repository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def save_goal(self, item: GoalData) -> GoalData:
        if item.is_primary:
            await self.session.execute(
                update(CareerGoal)
                .where(CareerGoal.student_id == item.student_id, CareerGoal.deleted_at.is_(None))
                .values(is_primary=False)
            )
        model = CareerGoal(**{k: v for k, v in asdict(item).items() if k != "goal_id"})
        self.session.add(model)
        await self.session.flush()
        return _goal(model)

    async def list_goals(self, student_id: int) -> list[GoalData]:
        rows = (
            await self.session.scalars(
                select(CareerGoal)
                .where(CareerGoal.student_id == student_id, CareerGoal.deleted_at.is_(None))
                .order_by(CareerGoal.created_at.desc())
            )
        ).all()
        return [_goal(x) for x in rows]

    async def get_goal(self, student_id: int, goal_id: int) -> GoalData | None:
        model = await self.session.get(CareerGoal, goal_id)
        return (
            _goal(model)
            if model and model.student_id == student_id and model.deleted_at is None
            else None
        )

    async def save_run(self, item: RunData) -> RunData:
        model = AgentRun(**{k: v for k, v in asdict(item).items() if k != "run_id"})
        self.session.add(model)
        await self.session.flush()
        return _run(model)

    async def get_run(self, student_id: int, run_uuid: str) -> RunData | None:
        model = await self.session.scalar(
            select(AgentRun).where(AgentRun.student_id == student_id, AgentRun.run_uuid == run_uuid)
        )
        return _run(model) if model else None

    async def save_plan(self, item: PlanData) -> PlanData:
        model = CareerPlan(**{k: v for k, v in asdict(item).items() if k != "plan_id"})
        self.session.add(model)
        await self.session.flush()
        return _plan(model)

    async def get_plan(self, student_id: int, plan_id: int) -> PlanData | None:
        model = await self.session.get(CareerPlan, plan_id)
        return _plan(model) if model and model.student_id == student_id else None

    async def list_plans(self, student_id: int) -> list[PlanData]:
        rows = (
            await self.session.scalars(
                select(CareerPlan)
                .where(CareerPlan.student_id == student_id)
                .order_by(CareerPlan.created_at.desc())
            )
        ).all()
        return [_plan(x) for x in rows]

    async def activate(self, plan: PlanData, tasks: list[TaskData]) -> PlanData:
        model = await self.session.get(CareerPlan, plan.plan_id)
        if model.plan_status == "ACTIVE":
            return _plan(model)
        await self.session.execute(
            update(CareerPlan)
            .where(
                CareerPlan.student_id == plan.student_id,
                CareerPlan.goal_id == plan.goal_id,
                CareerPlan.plan_id != plan.plan_id,
                CareerPlan.plan_status == "ACTIVE",
            )
            .values(plan_status="ARCHIVED", is_current=False)
        )
        model.plan_status, model.is_current, model.activated_at = "ACTIVE", True, datetime.now(UTC)
        for task in tasks:
            self.session.add(
                GrowthTask(**{k: v for k, v in asdict(task).items() if k != "task_id"})
            )
        await self.session.flush()
        return _plan(model)

    async def list_tasks(self, student_id: int) -> list[TaskData]:
        rows = (
            await self.session.scalars(
                select(GrowthTask)
                .where(GrowthTask.student_id == student_id)
                .order_by(GrowthTask.status, GrowthTask.due_date)
            )
        ).all()
        return [_task(x) for x in rows]

    async def get_task(self, student_id: int, task_id: int) -> TaskData | None:
        model = await self.session.get(GrowthTask, task_id)
        return _task(model) if model and model.student_id == student_id else None

    async def save_task(self, item: TaskData) -> TaskData:
        model = await self.session.get(GrowthTask, item.task_id)
        model.status = item.status
        model.delay_reason = getattr(item, "delay_reason", None)
        model.completed_at = datetime.now(UTC) if item.status == "DONE" else None
        await self.session.flush()
        return _task(model)

    async def add_checkin(self, task: TaskData, payload: dict, key: str | None) -> dict:
        if key:
            found = await self.session.scalar(
                select(TaskCheckin).where(TaskCheckin.idempotency_key == key)
            )
            if found:
                return _checkin(found)
        sequence = (
            await self.session.scalar(
                select(func.count(TaskCheckin.checkin_id)).where(
                    TaskCheckin.task_id == task.task_id, TaskCheckin.checkin_date == date.today()
                )
            )
            or 0
        ) + 1
        model = TaskCheckin(
            task_id=task.task_id,
            student_id=task.student_id,
            content=payload["content"],
            actual_hours=payload["actual_hours"],
            checkin_type=payload.get("checkin_type", "NORMAL"),
            makeup_reason=payload.get("makeup_reason"),
            proof=payload.get("proof"),
            idempotency_key=key,
            checkin_date=date.today(),
            checkin_seq=sequence,
        )
        self.session.add(model)
        task_model = await self.session.get(GrowthTask, task.task_id)
        task_model.checkin_count += 1
        await self.session.flush()
        return _checkin(model)

    async def list_checkins(self, student_id: int, task_id: int) -> list[dict]:
        rows = (
            await self.session.scalars(
                select(TaskCheckin)
                .where(TaskCheckin.student_id == student_id, TaskCheckin.task_id == task_id)
                .order_by(TaskCheckin.created_at.desc())
            )
        ).all()
        return [_checkin(x) for x in rows]

    async def save_report(self, student_id: int, start: date, end: date) -> dict:
        existing = await self.session.scalar(
            select(GrowthWeeklyReport)
            .where(
                GrowthWeeklyReport.student_id == student_id, GrowthWeeklyReport.week_start == start
            )
            .order_by(GrowthWeeklyReport.version_no.desc())
        )
        if existing:
            return _report(existing)
        tasks = await self.list_tasks(student_id)
        completed = sum(x.status == "DONE" for x in tasks)
        actual = await self.session.scalar(
            select(func.coalesce(func.sum(TaskCheckin.actual_hours), 0)).where(
                TaskCheckin.student_id == student_id, TaskCheckin.checkin_date.between(start, end)
            )
        )
        rate = round(completed * 100 / len(tasks), 2) if tasks else 0
        model = GrowthWeeklyReport(
            student_id=student_id,
            week_start=start,
            week_end=end,
            task_count=len(tasks),
            completed_count=completed,
            completion_rate=rate,
            estimated_hours=sum(float(x.estimated_hours) for x in tasks),
            actual_hours=actual,
            advice="保持当前节奏" if completed else "先完成一项最高优先级任务",
            action="CONTINUE" if completed else "ADJUST",
            generated_at=datetime.now(UTC),
            source_snapshot={"task_ids": [x.task_id for x in tasks]},
        )
        self.session.add(model)
        if tasks and not completed:
            self.session.add(
                SysEvent(
                    event_type="ALERT",
                    user_id=student_id,
                    module_code="M7",
                    action_code="WEEKLY_LOW_PROGRESS",
                    biz_type="growth_weekly_report",
                    title="本周任务尚未完成",
                    content=model.advice,
                    severity="MEDIUM",
                    dedup_key=f"weekly:{student_id}:{start.isoformat()}",
                )
            )
        await self.session.flush()
        return _report(model)

    async def list_reports(self, student_id: int) -> list[dict]:
        rows = (
            await self.session.scalars(
                select(GrowthWeeklyReport)
                .where(GrowthWeeklyReport.student_id == student_id)
                .order_by(GrowthWeeklyReport.week_start.desc())
            )
        ).all()
        return [_report(x) for x in rows]

    async def list_alerts(self, student_id: int) -> list[dict]:
        rows = (
            await self.session.scalars(
                select(SysEvent)
                .where(SysEvent.user_id == student_id, SysEvent.event_type == "ALERT")
                .order_by(SysEvent.created_at.desc())
            )
        ).all()
        return [
            {
                "event_id": x.event_id,
                "event_type": x.event_type,
                "title": x.title,
                "content": x.content,
                "severity": x.severity,
                "status": x.status,
                "created_at": x.created_at,
            }
            for x in rows
        ]


def _goal(x):
    return GoalData(**{k: getattr(x, k) for k in GoalData.__dataclass_fields__})


def _run(x):
    return RunData(**{k: getattr(x, k) for k in RunData.__dataclass_fields__})


def _plan(x):
    return PlanData(**{k: getattr(x, k) for k in PlanData.__dataclass_fields__})


def _task(x):
    return TaskData(**{k: getattr(x, k) for k in TaskData.__dataclass_fields__})


def _checkin(x):
    return {
        "checkin_id": x.checkin_id,
        "task_id": x.task_id,
        "student_id": x.student_id,
        "content": x.content,
        "actual_hours": float(x.actual_hours),
        "checkin_type": x.checkin_type,
        "makeup_reason": x.makeup_reason,
        "proof": x.proof,
        "idempotency_key": x.idempotency_key,
        "checkin_date": x.checkin_date,
        "created_at": x.created_at,
    }


def _report(x):
    return {
        "report_id": x.report_id,
        "student_id": x.student_id,
        "week_start": x.week_start,
        "week_end": x.week_end,
        "task_count": x.task_count,
        "completed_count": x.completed_count,
        "completion_rate": float(x.completion_rate),
        "estimated_hours": float(x.estimated_hours),
        "actual_hours": float(x.actual_hours or 0),
        "advice": x.advice,
        "action": x.action,
        "version_no": x.version_no,
    }
