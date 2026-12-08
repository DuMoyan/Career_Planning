from dataclasses import asdict
from datetime import UTC, date, datetime

from app.core.errors import BizError, ForbiddenError
from app.repositories.operations_v1 import OutcomeData


class OperationsV1Service:
    def __init__(self, repository, planning, relations, events) -> None:
        self.repository = repository
        self.planning = planning
        self.relations = relations
        self.events = events

    async def create_outcome(
        self, student_id: int, payload: dict, role: str, trace_id: str
    ) -> dict:
        self._student(role)
        now = datetime.now(UTC).isoformat()
        item = await self.repository.save_outcome(
            OutcomeData(
                student_id=student_id,
                events=[{"stage": payload["current_stage"], "at": now, "note": "创建记录"}],
                **payload,
            )
        )
        await self._audit(
            student_id, role, "M8", "OUTCOME_CREATE", "outcome_track", item.track_id, trace_id
        )
        return asdict(item)

    async def list_outcomes(self, student_id: int, role: str) -> list[dict]:
        self._student(role)
        return [asdict(x) for x in await self.repository.list_outcomes(student_id)]

    async def advance_outcome(
        self, student_id: int, track_id: int, payload: dict, role: str, trace_id: str
    ) -> dict:
        self._student(role)
        item = await self.repository.get_outcome(student_id, track_id)
        if item is None:
            raise BizError("OUTCOME_NOT_FOUND", "去向记录不存在", 404)
        item.current_stage = payload["current_stage"]
        if payload.get("review") is not None:
            item.review = payload["review"]
        item.events = [
            *item.events,
            {
                "stage": item.current_stage,
                "at": datetime.now(UTC).isoformat(),
                "note": payload.get("note"),
            },
        ]
        saved = await self.repository.save_outcome(item)
        await self._audit(
            student_id, role, "M8", "OUTCOME_STAGE_CHANGE", "outcome_track", track_id, trace_id
        )
        return asdict(saved)

    async def mentor_students(self, mentor_id: int, role: str) -> list[dict]:
        self._mentor(role)
        today = date.today()
        relations = await self.relations.list_for(mentor_id, "mentor")
        return [
            {
                "student_id": x.student_id,
                "relation_id": x.relation_id,
                "access_scopes": x.access_scopes,
                "data_categories": x.data_categories,
                "valid_to": x.valid_to,
            }
            for x in relations
            if x.status == "ACTIVE"
            and x.consent_status == "ACTIVE"
            and x.valid_from <= today
            and (x.valid_to is None or x.valid_to >= today)
        ]

    async def mentor_detail(self, mentor_id: int, student_id: int, role: str) -> dict:
        self._mentor(role)
        await self._mentor_access(mentor_id, student_id)
        goals = await self.planning.list_goals(student_id)
        plans = await self.planning.list_plans(student_id)
        tasks = await self.planning.list_tasks(student_id)
        reports = await self.planning.list_reports(student_id)
        return {
            "student_id": student_id,
            "goals": [asdict(x) for x in goals],
            "plans": [asdict(x) for x in plans],
            "task_summary": {"total": len(tasks), "done": sum(x.status == "DONE" for x in tasks)},
            "weekly_reports": reports[:4],
        }

    async def add_comment(
        self, mentor_id: int, student_id: int, plan_id: int, content: str, role: str, trace_id: str
    ) -> dict:
        self._mentor(role)
        await self._mentor_access(mentor_id, student_id)
        if await self.planning.get_plan(student_id, plan_id) is None:
            raise BizError("PLAN_NOT_FOUND", "计划不存在", 404)
        event = await self.events.record(
            event_type="COLLAB",
            action_code="MENTOR_COMMENT",
            user_id=student_id,
            actor_id=mentor_id,
            actor_role=role,
            module_code="M9",
            biz_type="career_plan",
            biz_id=plan_id,
            content=content,
            trace_id=trace_id,
        )
        return self._event(event)

    async def appointment(
        self, mentor_id: int, student_id: int, payload: dict, role: str, trace_id: str
    ) -> dict:
        self._mentor(role)
        await self._mentor_access(mentor_id, student_id)
        event = await self.events.record(
            event_type="COLLAB",
            action_code="MENTOR_APPOINTMENT",
            user_id=student_id,
            actor_id=mentor_id,
            actor_role=role,
            module_code="M9",
            biz_type="mentor_appointment",
            title=payload["topic"],
            content=payload.get("note"),
            payload=payload,
            trace_id=trace_id,
        )
        return {**self._event(event), **payload}

    async def collaboration(self, user_id: int) -> list[dict]:
        return [
            self._event(x)
            for x in await self.events.list_recent(200)
            if x.user_id == user_id and x.event_type == "COLLAB"
        ]

    async def dashboard(self, role: str) -> dict:
        self._admin(role)
        return await self.repository.dashboard()

    async def export_students(self, role: str) -> list[dict]:
        self._admin(role)
        return await self.repository.export_students()

    async def _mentor_access(self, mentor_id: int, student_id: int) -> None:
        allowed = await self.relations.can_access(
            mentor_id, student_id, "PLAN_READ", "PLAN", date.today()
        )
        if not allowed:
            raise ForbiddenError("导师关系、授权范围或有效期不满足访问要求")

    async def _audit(
        self,
        actor: int,
        role: str,
        module: str,
        action: str,
        biz_type: str,
        biz_id: int,
        trace_id: str,
    ) -> None:
        await self.events.record(
            event_type="AUDIT",
            action_code=action,
            actor_id=actor,
            actor_role=role,
            module_code=module,
            biz_type=biz_type,
            biz_id=biz_id,
            trace_id=trace_id,
        )

    @staticmethod
    def _event(item) -> dict:
        return {
            "event_id": item.event_id,
            "action_code": item.action_code,
            "student_id": item.user_id,
            "actor_id": item.actor_id,
            "title": item.title,
            "content": item.content,
            "payload": item.payload,
            "created_at": item.created_at,
        }

    @staticmethod
    def _student(role: str) -> None:
        if role != "student":
            raise ForbiddenError("只有学生可以维护个人去向")

    @staticmethod
    def _mentor(role: str) -> None:
        if role not in {"mentor", "counselor"}:
            raise ForbiddenError("只有导师可以执行协同操作")

    @staticmethod
    def _admin(role: str) -> None:
        if role not in {"employment_admin", "system_admin", "admin"}:
            raise ForbiddenError("只有管理员可以访问管理中心")
