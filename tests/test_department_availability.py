import pytest
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def get(equipment_id, quantity, department=None):
    params = {"quantity": quantity}
    if department is not None:
        params["department"] = department
    return client.get(f"/equipment/{equipment_id}/availability", params=params)


@pytest.mark.parametrize(
    "department,equipment_id,quantity,expected",
    [
        ("it", 1, 3, True),
        ("general", 1, 3, False),
        ("general", 1, 2, True),
        ("it", 1, 4, False),
        ("general", 1, 4, False),
        (None, 1, 3, True),
        ("it", 2, 1, False),
        ("general", 2, 1, False),
    ],
)
def test_department_policy(department, equipment_id, quantity, expected):
    response = get(equipment_id, quantity, department)
    assert response.status_code == 200
    assert response.json()["can_allocate"] is expected


@pytest.mark.parametrize("department", ["admin", "IT", ""])
def test_unsupported_department_is_rejected(department):
    assert get(1, 1, department).status_code == 422


@pytest.mark.parametrize("quantity", [0, -1])
def test_invalid_quantity_is_rejected_for_each_department(quantity):
    for department in ("it", "general", None):
        assert get(1, quantity, department).status_code == 422


def test_unknown_equipment_is_404_with_department():
    assert get(99, 1, "general").status_code == 404


def test_query_does_not_change_stock():
    for _ in range(3):
        get(1, 3, "it")
    stock = {e["id"]: e["available_quantity"] for e in client.get("/equipment").json()}
    assert stock == {1: 3, 2: 0}
