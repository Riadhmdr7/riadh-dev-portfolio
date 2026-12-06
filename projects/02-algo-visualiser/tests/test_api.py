"""Tests for the HTTP API, using FastAPI's in-process test client (no server needed)."""

import pytest
from algo_visualiser.api import MAX_GRID_SIDE, MAX_VALUES, app
from algo_visualiser.pathfinding import SEARCHES
from algo_visualiser.sorting import SORTERS, replay
from fastapi.testclient import TestClient

client = TestClient(app)

GRID = [
    [1, 1, 1],
    [0, 0, 1],
    [1, 1, 1],
]


def test_health():
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


# --- GET /api/algorithms -----------------------------------------------------


def test_every_algorithm_is_listed_with_its_complexity():
    response = client.get("/api/algorithms")
    assert response.status_code == 200
    listed = {item["id"]: item for item in response.json()}

    assert set(listed) == set(SORTERS) | set(SEARCHES)
    for item in listed.values():
        assert item["category"] in ("sorting", "pathfinding")
        assert item["name"] and item["summary"] and item["notes"]
        for field in ("best", "average", "worst", "space"):
            assert item[field].startswith("O(")


def test_listed_categories_match_the_endpoints():
    for item in client.get("/api/algorithms").json():
        expected = SORTERS if item["category"] == "sorting" else SEARCHES
        assert item["id"] in expected


# --- POST /api/sort/{algorithm} ----------------------------------------------


@pytest.mark.parametrize("name", SORTERS)
def test_sort(name):
    values = [5, 2, 4, 1, 3, 2]
    response = client.post(f"/api/sort/{name}", json={"values": values})
    assert response.status_code == 200
    body = response.json()

    assert body["algorithm"] == name
    assert body["input"] == values
    assert body["sorted"] == [1, 2, 2, 3, 4, 5]
    assert body["comparisons"] > 0
    assert replay(values, body["steps"]) == body["sorted"]


def test_sort_unknown_algorithm_is_404():
    response = client.post("/api/sort/bogo", json={"values": [2, 1]})
    assert response.status_code == 404
    assert "bogo" in response.json()["detail"]


@pytest.mark.parametrize(
    "payload",
    [
        {},
        {"values": []},
        {"values": list(range(MAX_VALUES + 1))},
        {"values": [1, "two", 3]},
        {"values": [1.5, 2]},
        {"values": [10**6]},
    ],
    ids=["missing", "empty", "too many", "not a number", "not whole", "too large"],
)
def test_sort_rejects_bad_input(payload):
    assert client.post("/api/sort/merge", json=payload).status_code == 422


def test_sort_accepts_the_maximum_size():
    values = list(range(MAX_VALUES, 0, -1))
    response = client.post("/api/sort/bubble", json={"values": values})
    assert response.status_code == 200
    assert response.json()["sorted"] == sorted(values)


# --- POST /api/path/{algorithm} ----------------------------------------------


@pytest.mark.parametrize("name", SEARCHES)
def test_path(name):
    response = client.post(
        f"/api/path/{name}", json={"grid": GRID, "start": [0, 0], "goal": [2, 0]}
    )
    assert response.status_code == 200
    body = response.json()

    # There is only one route: along the top, down the right side, back along the bottom.
    assert body["found"] is True
    assert body["path"] == [[0, 0], [0, 1], [0, 2], [1, 2], [2, 2], [2, 1], [2, 0]]
    assert body["cost"] == 6
    assert body["visited"] == 7
    assert body["steps"][0] == {"type": "visit", "cell": [0, 0]}


def test_path_with_no_route():
    grid = [[1, 0, 1]]
    response = client.post("/api/path/astar", json={"grid": grid, "start": [0, 0], "goal": [0, 2]})
    assert response.status_code == 200
    assert response.json()["found"] is False
    assert response.json()["path"] == []


def test_path_unknown_algorithm_is_404():
    payload = {"grid": GRID, "start": [0, 0], "goal": [2, 0]}
    response = client.post("/api/path/teleport", json=payload)
    assert response.status_code == 404
    assert "teleport" in response.json()["detail"]


@pytest.mark.parametrize(
    ("payload", "reason"),
    [
        ({"grid": GRID, "start": [1, 0], "goal": [2, 0]}, "on a wall"),
        ({"grid": GRID, "start": [0, 0], "goal": [5, 5]}, "outside the grid"),
        ({"grid": [[1, 1], [1]], "start": [0, 0], "goal": [0, 1]}, "same length"),
    ],
)
def test_path_explains_what_is_wrong_with_the_grid(payload, reason):
    response = client.post("/api/path/bfs", json=payload)
    assert response.status_code == 422
    assert reason in response.json()["detail"]


@pytest.mark.parametrize(
    "payload",
    [
        {"grid": [], "start": [0, 0], "goal": [0, 0]},
        {"grid": [[1, 10]], "start": [0, 0], "goal": [0, 0]},
        {"grid": [[1, -1]], "start": [0, 0], "goal": [0, 0]},
        {"grid": [[1] * (MAX_GRID_SIDE + 1)], "start": [0, 0], "goal": [0, 0]},
        {"grid": [[1]] * (MAX_GRID_SIDE + 1), "start": [0, 0], "goal": [0, 0]},
        {"grid": [[1, 1]], "start": [0], "goal": [0, 1]},
        {"grid": [[1, 1]], "goal": [0, 1]},
    ],
    ids=["empty", "cost too high", "negative", "too wide", "too tall", "bad start", "no start"],
)
def test_path_rejects_bad_input(payload):
    assert client.post("/api/path/dijkstra", json=payload).status_code == 422


# --- the frontend ------------------------------------------------------------


def test_frontend_is_served():
    response = client.get("/")
    assert response.status_code == 200
    assert "text/html" in response.headers["content-type"]
    assert "Algorithms Visualiser" in response.text


@pytest.mark.parametrize("asset", ["app.js", "style.css"])
def test_frontend_assets_are_served(asset):
    assert client.get(f"/{asset}").status_code == 200


def test_api_docs_are_available():
    assert client.get("/docs").status_code == 200
