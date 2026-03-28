from src.planning.state import create_initial_state


def test_create_initial_state():
    state = create_initial_state("new_idea", "인플루언서 플랫폼 만들자")
    assert state["input_type"] == "new_idea"
    assert state["raw_input"] == "인플루언서 플랫폼 만들자"
    assert state["hypothesis"] is None
    assert state["hypothesis_version"] == 0
    assert state["iteration_count"] == 0
