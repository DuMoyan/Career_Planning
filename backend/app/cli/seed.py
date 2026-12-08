import asyncio
from dataclasses import dataclass

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.core.database import create_engine, create_session_factory
from app.core.security import hash_password
from app.domain.access import Role
from app.models.v1.identity import SysDict, SysUser
from app.repositories.profiles import V1SqlAlchemyProfileRepository, V1StudentProfileRecord
from app.repositories.users import UserRecord, V1SqlAlchemyUserRepository
from app.seed.assessments import build_v1_scale_specs

DEMO_PASSWORD = "Demo!2026"


@dataclass(frozen=True, slots=True)
class DemoUserSpec:
    user_id: int
    identifier: str
    role: Role
    real_name: str
    employee_no: str | None = None
    recovery_value: str = ""


DEMO_USERS = (
    DemoUserSpec(1001, "20260001", Role.student, "演示学生", recovery_value="2004-01-01"),
    DemoUserSpec(
        1002, "T20260001", Role.mentor, "演示导师", "T20260001", "MENTOR-2026"
    ),
    DemoUserSpec(
        1003,
        "E20260001",
        Role.employment_admin,
        "就业中心管理员",
        "E20260001",
        "EMPLOY-2026",
    ),
    DemoUserSpec(1004, "admin", Role.system_admin, "系统管理员", "admin", "ADMIN-RESET"),
)

ROLE_DICTIONARIES = (
    ("STUDENT", "学生"),
    ("MENTOR", "职业导师/辅导员"),
    ("EMPLOYMENT_ADMIN", "就业中心管理员"),
    ("SYSTEM_ADMIN", "系统管理员"),
)


@dataclass(frozen=True, slots=True)
class SeedUser:
    id: int
    identifier: str
    password_hash: str
    role: Role


class InMemorySeedStore:
    def __init__(self) -> None:
        self.users: dict[str, SeedUser] = {}
        self.dictionaries: dict[tuple[str, str], str] = {}


def seed_demo_data(store: InMemorySeedStore) -> dict[str, int]:
    for spec in DEMO_USERS:
        if spec.identifier not in store.users:
            store.users[spec.identifier] = SeedUser(
                spec.user_id,
                spec.identifier,
                hash_password(DEMO_PASSWORD),
                spec.role,
            )
    for item_code, item_name in ROLE_DICTIONARIES:
        store.dictionaries[("SYS_ROLE", item_code)] = item_name
    return {"users": len(store.users), "dictionaries": len(store.dictionaries)}


async def seed_v1_database(session: AsyncSession) -> dict[str, int]:
    users = V1SqlAlchemyUserRepository(session)
    for spec in DEMO_USERS:
        existing = await users.get_by_identifier(spec.identifier)
        if existing is None:
            await users.save(
                UserRecord(
                    id=spec.user_id,
                    identifier=spec.identifier,
                    password_hash=hash_password(DEMO_PASSWORD),
                    role=spec.role,
                    real_name=spec.real_name,
                    employee_no=spec.employee_no,
                    recovery_hash=hash_password(spec.recovery_value),
                )
            )
        elif not existing.recovery_hash:
            existing.recovery_hash = hash_password(spec.recovery_value)
            await users.save(existing)

    for sort_no, (item_code, item_name) in enumerate(ROLE_DICTIONARIES, start=1):
        existing = await session.scalar(
            select(SysDict).where(
                SysDict.dict_type == "SYS_ROLE",
                SysDict.item_code == item_code,
                SysDict.version_no == "1.0",
            )
        )
        if existing is None:
            session.add(
                SysDict(
                    dict_type="SYS_ROLE",
                    item_code=item_code,
                    item_name=item_name,
                    sort_no=sort_no,
                    source_ref="内置开发种子",
                    version_no="1.0",
                    is_current=True,
                )
            )
    for sort_no, scale in enumerate(build_v1_scale_specs(), start=1):
        existing = await session.scalar(
            select(SysDict).where(
                SysDict.dict_type == "SCALE",
                SysDict.item_code == scale.code,
                SysDict.version_no == scale.version,
            )
        )
        if existing is None:
            session.add(
                SysDict(
                    dict_type="SCALE",
                    item_code=scale.code,
                    item_name=scale.name,
                    sort_no=sort_no,
                    extra={
                        "kind": scale.kind,
                        "questions": list(scale.questions),
                        "scoring_rule": scale.scoring_rule,
                    },
                    source_ref="内置开发量表",
                    version_no=scale.version,
                    is_current=True,
                )
            )
    await session.commit()

    profiles = V1SqlAlchemyProfileRepository(session)
    if await profiles.get(1001) is None:
        await profiles.save(
            V1StudentProfileRecord(
                student_id=1001,
                student_no="20260001",
                cohort_year=2026,
                college_code="CS",
                major_code="SE",
                grade_level="大二",
            )
        )
    await session.commit()
    return {
        "users": int(await session.scalar(select(func.count()).select_from(SysUser)) or 0),
        "dictionaries": int(
            await session.scalar(
                select(func.count()).select_from(SysDict).where(SysDict.dict_type == "SYS_ROLE")
            )
            or 0
        ),
    }
async def _run() -> dict[str, int]:
    settings = Settings()
    engine = create_engine(settings.database_url)
    session_factory = create_session_factory(engine)
    try:
        async with session_factory() as session:
            return await seed_v1_database(session)
    finally:
        await engine.dispose()


def main() -> None:
    counts = asyncio.run(_run())
    print("演示数据准备完成：" + "，".join(f"{key}={value}" for key, value in counts.items()))


if __name__ == "__main__":
    main()
