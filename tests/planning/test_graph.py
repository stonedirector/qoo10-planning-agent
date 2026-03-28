import pytest
from src.planning.graph import build_graph


def test_graph_builds_without_error():
    graph = build_graph()
    assert graph is not None


def test_graph_has_expected_nodes():
    graph = build_graph()
    node_names = set(graph.get_graph().nodes.keys())
    expected = {"hypothesis", "evidence", "context", "stress_test", "synthesis"}
    assert expected.issubset(node_names)
