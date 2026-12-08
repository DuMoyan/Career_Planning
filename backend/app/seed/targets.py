from datetime import UTC, date, datetime
from uuid import NAMESPACE_URL, uuid5

from app.domain.gap import TargetRequirement
from app.repositories.target_v1 import TargetV1Record
from app.repositories.targets import TargetRecord

DEMO_SKILLS = [
    {"code": "programming", "name": "编程开发", "parent_code": None, "prerequisites": []},
    {"code": "data_analysis", "name": "数据分析", "parent_code": None, "prerequisites": []},
    {"code": "communication", "name": "沟通协作", "parent_code": None, "prerequisites": []},
    {
        "code": "project_execution",
        "name": "项目执行",
        "parent_code": None,
        "prerequisites": [],
    },
]


def build_demo_targets() -> list[TargetRecord]:
    definitions = (
        (
            "software-engineer",
            "软件开发工程师",
            "技术",
            "设计、开发和维护软件系统",
            ("I", "R", "C"),
            ("成长成就", "自主性", "人际协作"),
            (("programming", 3, True), ("teamwork", 2, False)),
            date(2026, 11, 3),
        ),
        (
            "data-analyst",
            "数据分析师",
            "数据",
            "使用数据支持业务判断",
            ("I", "C", "E"),
            ("成长成就", "社会贡献", "稳定保障"),
            (("data_analysis", 3, True), ("communication", 2, False)),
            date(2026, 11, 3),
        ),
        (
            "product-manager",
            "产品经理",
            "产品",
            "识别需求并协同团队交付产品",
            ("E", "S", "I"),
            ("自主性", "人际协作", "成长成就"),
            (("product_requirements", 3, True), ("communication", 3, False)),
            date(2025, 12, 1),
        ),
        (
            "algorithm-engineer",
            "算法工程师",
            "技术",
            "研究和实现机器学习算法",
            ("I", "R", "C"),
            ("成长成就", "自主性", "经济回报"),
            (("programming", 4, True), ("research_analysis", 3, False)),
            date(2026, 11, 3),
        ),
    )
    records = []
    for (
        code,
        name,
        category,
        description,
        interests,
        values,
        requirements,
        verified_at,
    ) in definitions:
        target_id = uuid5(NAMESPACE_URL, f"career-planning/target/{code}")
        records.append(
            TargetRecord(
                id=target_id,
                code=code,
                name=name,
                category=category,
                description=description,
                source="教学演示岗位数据",
                verified_at=verified_at,
                interests=interests,
                values=values,
                requirements=tuple(
                    TargetRequirement(
                        id=uuid5(target_id, competency_code),
                        competency_code=competency_code,
                        required_level=level,
                        hard=hard,
                        source="教学演示岗位数据",
                        verified_at=verified_at.isoformat(),
                    )
                    for competency_code, level, hard in requirements
                ),
            )
        )
    return records


def build_v1_targets() -> list[TargetV1Record]:
    return [
        TargetV1Record(
            target_id=3000 + index,
            target_type="POSITION",
            target_code=item.code,
            target_name=item.name,
            category=item.category,
            requirements=[
                {
                    "code": requirement.competency_code,
                    "category": "HARD" if requirement.hard else "DEVELOPABLE",
                    "required_level": requirement.required_level,
                    "hard": requirement.hard,
                    "source": requirement.source,
                    "verified_at": requirement.verified_at,
                }
                for requirement in item.requirements
            ],
            source_name=item.source,
            source_date=item.verified_at,
            verified_at=datetime.combine(item.verified_at, datetime.min.time(), UTC),
            version_no="1.0",
            status="PUBLISHED",
        )
        for index, item in enumerate(build_demo_targets(), start=1)
    ]
