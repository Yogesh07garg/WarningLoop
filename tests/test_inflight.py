import pytest
from fastapi import HTTPException

from backend.drill import assigned, seed, team, valid
from backend.main import Action, act


@pytest.mark.parametrize("number", [17, 42, 91, 102, 103, 104, 105, 106, 107])
def test_release_one_worker(number):
    state = seed(number, 500)

    def apply(action, role="coordinator", **kw):
        act(state, role, action, Action(**kw))

    apply("backup")
    apply("plan")
    apply("approve", reviewed=True)
    first, second = [assigned(state, k)[0]["id"] for k in range(2)]
    apply("Reached", "volunteer", target=first)
    apply("start", "backup", target=second)
    next_id = assigned(state, 0)[0]["id"]
    apply("start", "volunteer", target=next_id)
    apply("move", "volunteer", target=next_id)
    assert valid(state) and state["transit"] and assigned(state, 0)[0]["path"][0] == -1
    assert state["elapsed"] > 0 and team(state)[1]["started"] == second
    with pytest.raises(HTTPException):
        apply("standdown", target=0, reviewed=True)
    apply("standdown", target=0, reviewed=True, category="origin")
    assert valid(state) and not state["approved"] and not assigned(state, 0)
    assert (
        assigned(state, 1)[0]["id"] == second and state["backup"]["started"] == second
    )
    assert first not in {leg["id"] for leg in state["route"]}
    assert next_id in {leg["id"] for leg in state["route"]} | set(
        state["summary"]["unassigned"]
    )
    with pytest.raises(HTTPException):
        apply("Reached", "volunteer", target=next_id)
    apply("help", "household", category="Blankets")
    assert valid(state) and assigned(state, 1)[0]["id"] == second
    assert 0 in {leg["id"] for leg in state["route"]} | set(
        state["summary"]["urgent_unassigned"]
    )
