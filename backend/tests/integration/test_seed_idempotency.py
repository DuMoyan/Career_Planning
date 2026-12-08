from app.cli.seed import InMemorySeedStore, seed_demo_data
from app.core.security import verify_password


def test_demo_seed_is_idempotent_and_complete() -> None:
    store = InMemorySeedStore()
    first = seed_demo_data(store)
    second = seed_demo_data(store)

    assert first == second == {"users": 4, "dictionaries": 4}
    assert len({user.identifier for user in store.users.values()}) == 4
    assert all(verify_password("Demo!2026", user.password_hash) for user in store.users.values())
    assert {user.identifier for user in store.users.values()} == {
        "20260001",
        "T20260001",
        "E20260001",
        "admin",
    }
    assert set(store.dictionaries) == {
        ("SYS_ROLE", "STUDENT"),
        ("SYS_ROLE", "MENTOR"),
        ("SYS_ROLE", "EMPLOYMENT_ADMIN"),
        ("SYS_ROLE", "SYSTEM_ADMIN"),
    }
