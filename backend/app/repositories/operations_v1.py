from dataclasses import asdict, dataclass, field
from datetime import UTC, date, datetime

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.v1.growth import GrowthTask, OutcomeTrack
from app.models.v1.identity import StudentProfile, SysUser
from app.models.v1.planning import CareerGoal, CareerPlan


@dataclass(slots=True)
class OutcomeData:
    track_id: int = 0
    student_id: int = 0
    track_type: str = "JOB"
    org_name: str = ""
    role_name: str = ""
    target_id: int | None = None
    channel: str | None = None
    started_at: date | None = None
    deadline: date | None = None
    current_stage: str = "PREPARING"
    result_status: str | None = None
    materials: list[dict] = field(default_factory=list)
    events: list[dict] = field(default_factory=list)
    review: dict = field(default_factory=dict)
    notes: str | None = None
    visibility: str = "PRIVATE"


class InMemoryOperationsV1Repository:
    def __init__(self) -> None:
        self.outcomes: dict[int, OutcomeData] = {}

    async def save_outcome(self, item: OutcomeData) -> OutcomeData:
        item.track_id = item.track_id or len(self.outcomes) + 1
        self.outcomes[item.track_id] = item
        return item

    async def get_outcome(self, student_id: int, track_id: int) -> OutcomeData | None:
        item = self.outcomes.get(track_id)
        return item if item and item.student_id == student_id else None

    async def list_outcomes(self, student_id: int) -> list[OutcomeData]:
        return [x for x in self.outcomes.values() if x.student_id == student_id]

    async def dashboard(self) -> dict:
        return {
            "users": 4,
            "students": 1,
            "active_goals": 0,
            "active_plans": 0,
            "open_tasks": 0,
            "outcomes": len(self.outcomes),
        }

    async def export_students(self) -> list[dict]:
        return [
            {
                "student_id": 1001,
                "student_no": "****0001",
                "real_name": "演示学生",
                "college_code": "CS",
                "major_code": "SE",
            }
        ]


class SqlAlchemyOperationsV1Repository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def save_outcome(self, item: OutcomeData) -> OutcomeData:
        model = await self.session.get(OutcomeTrack, item.track_id) if item.track_id else None
        if model is None:
            model = OutcomeTrack()
            self.session.add(model)
        for key, value in asdict(item).items():
            if key != "track_id":
                setattr(model, key, value)
        model.stage_updated_at = datetime.now(UTC)
        await self.session.flush()
        return _outcome(model)

    async def get_outcome(self, student_id: int, track_id: int) -> OutcomeData | None:
        model = await self.session.get(OutcomeTrack, track_id)
        return (
            _outcome(model)
            if model and model.student_id == student_id and model.deleted_at is None
            else None
        )

    async def list_outcomes(self, student_id: int) -> list[OutcomeData]:
        rows = (
            await self.session.scalars(
                select(OutcomeTrack)
                .where(OutcomeTrack.student_id == student_id, OutcomeTrack.deleted_at.is_(None))
                .order_by(OutcomeTrack.updated_at.desc())
            )
        ).all()
        return [_outcome(x) for x in rows]

    async def dashboard(self) -> dict:
        async def count(model, *conditions):
            return int(
                await self.session.scalar(
                    select(func.count()).select_from(model).where(*conditions)
                )
                or 0
            )

        return {
            "users": await count(SysUser, SysUser.deleted_at.is_(None)),
            "students": await count(StudentProfile),
            "active_goals": await count(
                CareerGoal, CareerGoal.goal_status == "ACTIVE", CareerGoal.deleted_at.is_(None)
            ),
            "active_plans": await count(CareerPlan, CareerPlan.plan_status == "ACTIVE"),
            "open_tasks": await count(
                GrowthTask, GrowthTask.status.in_(["TODO", "DOING", "DELAYED"])
            ),
            "outcomes": await count(OutcomeTrack, OutcomeTrack.deleted_at.is_(None)),
        }

    async def export_students(self) -> list[dict]:
        rows = (
            await self.session.execute(
                select(StudentProfile, SysUser).join(
                    SysUser, SysUser.user_id == StudentProfile.student_id
                )
            )
        ).all()
        return [
            {
                "student_id": profile.student_id,
                "student_no": f"****{profile.student_no[-4:]}",
                "real_name": user.real_name[:1] + "**",
                "college_code": profile.college_code,
                "major_code": profile.major_code,
            }
            for profile, user in rows
        ]


def _outcome(model: OutcomeTrack) -> OutcomeData:
    return OutcomeData(**{key: getattr(model, key) for key in OutcomeData.__dataclass_fields__})
