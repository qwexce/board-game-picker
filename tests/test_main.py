import pytest
from fastapi.testclient import TestClient
from app.main import app, reset_db

client = TestClient(app)


@pytest.fixture(autouse=True)
def clear_state():
    reset_db()
    yield


def test_health_check():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_create_game():
    payload = {
        "title": "Мафия",
        "genre": "вечериночная",
        "min_players": 6,
        "max_players": 15,
        "duration_minutes": 30,
        "difficulty": "лёгкая",
    }
    response = client.post("/games", json=payload)
    assert response.status_code == 201
    data = response.json()
    assert data["id"] == 5
    assert data["title"] == "Мафия"


def test_get_all_games():
    response = client.get("/games")
    assert response.status_code == 200
    assert len(response.json()) == 4


def test_recommend_games():
    response = client.get("/games/recommend", params={"players": 5, "genre": "вечериночная"})
    assert response.status_code == 200
    games = response.json()
    assert len(games) == 2
    assert all(g["min_players"] <= 5 <= g["max_players"] for g in games)


def test_random_game():
    response = client.get("/games/random", params={"players": 3, "genre": "стратегия"})
    assert response.status_code == 200
    assert response.json()["title"] == "Каркассон"


def test_delete_game():
    del_response = client.delete("/games/1")
    assert del_response.status_code == 204
    get_response = client.get("/games/1")
    assert get_response.status_code == 404


def test_validation_and_not_found():
    not_found = client.get("/games/999")
    assert not_found.status_code == 404

    invalid = client.post(
        "/games",
        json={
            "title": "Ошибка",
            "genre": "тест",
            "min_players": 6,
            "max_players": 2,
            "duration_minutes": 20,
            "difficulty": "лёгкая",
        },
    )
    assert invalid.status_code == 422
