from backend.allocation import Worker, solve, validate
from backend.drill import graph
from backend.roads import Travel


def test_insertion_before_wait_and_reasons():
    g = graph(False)
    workers = [Worker(0, 0, 0, capacity=2)]
    rows = {
        1: {"node": 2, "score": 90, "opens": 1000, "deadline": 1300},
        2: {"node": 1, "score": 20, "deadline": 300},
        3: {"node": 4, "score": 10, "deadline": 100},
        4: {"node": 5, "score": 10, "deadline": 7000, "consent": False},
    }
    result = solve(Travel(g), workers, rows, previous=[[1]])
    assert validate(g, workers, rows, result["routes"])
    assert [x["id"] for x in result["routes"][0]] == [2, 1]
    assert result["reasons"] == {
        3: "deadline or opening window",
        4: "eligibility or safety restriction",
    }
    assert result["diff"][0] == {"id": 1, "before": (0, 0), "after": (0, 1)}
