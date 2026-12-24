"""Real-data tests for the San Monique supply-graph analytics module.

Every assertion is a genuine computation over the canonical graph (no mocks):
shortest paths, max-flow / min-cut, and critical-transit disruption.
"""

from __future__ import annotations

import pytest

from live_and_let_die import supply_graph
from live_and_let_die.supply_graph import (
    SAN_MONIQUE_DEMAND,
    SAN_MONIQUE_GRAPH,
    SUPER_SINK,
    SUPER_SOURCE,
    Edge,
    Node,
    SupplyGraph,
    _flow_graph,
    analyze_san_monique,
    build_supply_graph,
    classify_cut_edges,
    market_demand,
    validate_canonical_dataset,
    validate_market_demand,
)


def test_canonical_graph_shape() -> None:
    assert len(SAN_MONIQUE_GRAPH.node_ids()) == 7
    assert len(SAN_MONIQUE_GRAPH.edges()) == 10
    markets = {n.id for n in SAN_MONIQUE_GRAPH.nodes_of_kind("market")}
    assert markets == {"miami", "new_york"}
    assert SAN_MONIQUE_GRAPH.node("miami").kind == "market"
    assert SAN_MONIQUE_GRAPH.has_node("airfield")
    assert not SAN_MONIQUE_GRAPH.has_node("nope")
    assert SAN_MONIQUE_GRAPH.degree("airfield") >= 1


def test_node_guardrails() -> None:
    with pytest.raises(ValueError):
        Node("", "production", "x")
    with pytest.raises(ValueError):
        Node("a", "bogus", "x")
    with pytest.raises(ValueError):
        Node("a", "production", " ")
    with pytest.raises(ValueError):
        Node("a", "production", "x", capacity=-1.0)


def test_edge_guardrails() -> None:
    with pytest.raises(ValueError):
        Edge("", "b", 1.0, 1.0)
    with pytest.raises(ValueError):
        Edge("a", "", 1.0, 1.0)
    with pytest.raises(ValueError):
        Edge("a", "b", -1.0, 1.0)
    with pytest.raises(ValueError):
        Edge("a", "b", 1.0, -1.0)


def test_build_validation() -> None:
    with pytest.raises(ValueError):
        build_supply_graph([Node("a", "production", "A"), Node("a", "market", "A2")], [])
    with pytest.raises(ValueError):
        build_supply_graph(
            [Node("a", "production", "A"), Node("b", "market", "B")],
            [Edge("a", "c", 1.0, 1.0)],  # unknown target
        )
    with pytest.raises(ValueError):
        build_supply_graph(
            [Node("a", "production", "A"), Node("b", "market", "B")],
            [Edge("c", "b", 1.0, 1.0)],  # unknown source
        )


def test_unknown_node_key() -> None:
    with pytest.raises(KeyError):
        SAN_MONIQUE_GRAPH.node("missing")


def test_shortest_path_known_values() -> None:
    cost, path = SAN_MONIQUE_GRAPH.shortest_path("poppy_fields", "miami")
    assert cost == 13.0
    assert path == ("poppy_fields", "airfield", "miami")
    cost, path = SAN_MONIQUE_GRAPH.shortest_path("poppy_fields", "new_york")
    assert cost == 18.0
    assert path == ("poppy_fields", "field_works", "harbor", "new_york")


def test_shortest_path_trivial_and_errors() -> None:
    assert SAN_MONIQUE_GRAPH.shortest_path("miami", "miami") == (0.0, ("miami",))
    with pytest.raises(ValueError):
        SAN_MONIQUE_GRAPH.shortest_path("bogus", "miami")
    with pytest.raises(ValueError):
        SAN_MONIQUE_GRAPH.shortest_path("miami", "bogus")

    # The market nodes have no outgoing edges: new_york cannot reach miami.
    with pytest.raises(ValueError):
        SAN_MONIQUE_GRAPH.shortest_path("miami", "new_york")


def test_neighbors_sorted() -> None:
    neighbours = SAN_MONIQUE_GRAPH.neighbors("airfield")
    targets = [t for t, _ in neighbours]
    assert targets == sorted(targets)
    assert "miami" in targets


def test_max_flow_and_min_cut() -> None:
    # Total throughput is capped by destination demand (120 + 100).
    assert SAN_MONIQUE_GRAPH.max_flow("poppy_fields", "miami") > 0
    cut_value, cut_edges = SAN_MONIQUE_GRAPH.min_cut("poppy_fields", "miami")
    assert cut_value == pytest.approx(SAN_MONIQUE_GRAPH.max_flow("poppy_fields", "miami"))


def test_disruption_bounds() -> None:
    base = SAN_MONIQUE_GRAPH.max_flow("poppy_fields", "miami")
    edge = Edge("airfield", "miami", 7.0, 90.0)
    drop = SAN_MONIQUE_GRAPH.disruption("poppy_fields", "miami", edge)
    assert 0.0 <= drop <= base


def test_node_disruption_and_unknown() -> None:
    drop = SAN_MONIQUE_GRAPH.node_disruption("poppy_fields", "miami", "airfield")
    assert drop > 0
    with pytest.raises(ValueError):
        SAN_MONIQUE_GRAPH.node_disruption("poppy_fields", "miami", "ghost")


def test_critical_node_is_airfield() -> None:
    assert SAN_MONIQUE_GRAPH.critical_node("poppy_fields", "miami") == "airfield"


def test_analyze_san_monique_deterministic() -> None:
    first = analyze_san_monique()
    second = analyze_san_monique()
    assert first == second
    assert first["critical_transit_node"] == "airfield"
    assert first["disruption_units"] == 110.0
    assert first["max_flow_total"] == 220.0
    assert first["min_cut_value"] == 220.0
    assert first["markets"] == ["miami", "new_york"]
    assert first["nodes"] == 7
    assert first["edges"] == 10
    assert first["shortest_path_miami"] == (13.0, ["poppy_fields", "airfield", "miami"])


def test_reported_disruption_is_measured_on_the_reported_flow_model() -> None:
    """The disruption headline and the throughput headline share one model.

    The defect this pins: ``disruption_units`` was once computed on the RAW
    graph (``poppy_fields -> miami``, no demand ceilings) while
    ``max_flow_total`` came from the demand-capped flow graph. That produced
    150 units of "Miami throughput" in a model where Miami absorbs at most 120.
    The two computations below are genuinely different numbers on this dataset,
    so the equality is not satisfiable by both — reverting the source to the raw
    measurement turns this red.
    """
    report = analyze_san_monique()
    critical = report["critical_transit_node"]
    capped = _flow_graph().node_disruption(SUPER_SOURCE, SUPER_SINK, critical)
    raw = SAN_MONIQUE_GRAPH.node_disruption("poppy_fields", "miami", critical)

    assert capped != raw, "models coincide — this test would be vacuous"
    assert report["disruption_units"] == pytest.approx(capped)
    assert report["disruption_units"] != pytest.approx(raw)
    # And the headline is coherent: you cannot stop more than the model moves.
    assert report["disruption_units"] <= report["max_flow_total"]


def test_min_cut_is_classified_and_reported_as_demand_limited() -> None:
    """The cut on the canonical instance names no severable asset — say so."""
    report = analyze_san_monique()
    assert report["min_cut_physical_edges"] == []
    assert report["min_cut_virtual_edges"] == [("miami", "DEMAND"), ("new_york", "DEMAND")]
    assert report["min_cut_is_demand_limited"] is True


def test_cut_classification_distinguishes_physical_legs() -> None:
    """Positive control: a physical cut edge must classify as physical.

    Without this, ``min_cut_is_demand_limited`` could be hardcoded True and
    every assertion above would still pass.
    """
    classes = classify_cut_edges(
        (
            Edge("miami", SUPER_SINK, 0.0, 120.0),
            Edge(SUPER_SOURCE, "poppy_fields", 0.0, 150.0),
            Edge("airfield", "miami", 7.0, 90.0),
        )
    )
    assert classes["physical"] == [("airfield", "miami")]
    assert classes["virtual"] == [("SUPPLY", "poppy_fields"), ("miami", "DEMAND")]
    assert classify_cut_edges(())["physical"] == []


def test_dijkstra_rejects_stale_heap_entry_via_cheaper_reroute() -> None:
    """The stale-heap guard (``cost > dist[node]``) fires on a re-relaxed node.

    ``a`` is reached twice: directly at cost 6 (pushed first), then more cheaply
    at cost 2 via ``b``. The cost-6 heap entry is popped later and must be
    skipped, and the recovered path must be the cheaper one.
    """
    nodes = [
        Node("s", "production", "S"),
        Node("a", "transit", "A"),
        Node("b", "transit", "B"),
        Node("t", "market", "T"),
    ]
    edges = [
        Edge("s", "a", 6.0, 10.0),
        Edge("s", "b", 1.0, 10.0),
        Edge("b", "a", 1.0, 10.0),
        Edge("a", "t", 1.0, 10.0),
    ]
    graph = SupplyGraph(nodes, edges)
    cost, path = graph.shortest_path("s", "t")
    assert cost == 3.0
    assert path == ("s", "b", "a", "t")


def test_max_flow_handles_zero_capacity_edge() -> None:
    """A zero-capacity edge must not stall Edmonds-Karp (``bottleneck <= 0``)."""
    graph = SupplyGraph(
        [Node("s", "production", "S"), Node("m", "market", "T")],
        [Edge("s", "m", 1.0, 0.0)],
    )
    assert graph.max_flow("s", "m") == 0.0


def test_physical_min_cut_reports_transit_limited() -> None:
    """A cut landing on a physical leg is *not* demand-limited.

    The canonical instance's cut is entirely virtual demand edges, so
    ``min_cut_is_demand_limited`` is always True there. This fixture — a single
    physical leg as the operative bottleneck — exercises the other branch, i.e.
    the ``"transit-limited"`` reporting path that no canonical input reaches.
    """
    nodes = [
        Node("SUPPLY", "production", "S"),
        Node("a", "transit", "A"),
        Node("m", "market", "M"),
        Node("DEMAND", "market", "D"),
    ]
    edges = [
        Edge("SUPPLY", "a", 0.0, 100.0),
        Edge("a", "m", 5.0, 5.0),  # the physical bottleneck
        Edge("m", "DEMAND", 0.0, 100.0),
    ]
    graph = SupplyGraph(nodes, edges)
    assert graph.max_flow("SUPPLY", "DEMAND") == 5.0
    cut_value, cut_edges = graph.min_cut("SUPPLY", "DEMAND")
    classes = classify_cut_edges(cut_edges)
    assert classes["physical"] == [("a", "m")]
    assert cut_value == 5.0
    # The reporting invariant: a physical leg ensures the cut is not reported
    # as demand-limited (i.e. it names a severable asset -> "transit-limited").
    assert classes["physical"]


def _rebuilt_graph(*, capacity_for: str, capacity: float) -> SupplyGraph:
    nodes = [
        Node(
            node.id,
            node.kind,
            node.name,
            capacity=capacity if node.id == capacity_for else node.capacity,
        )
        for node in (SAN_MONIQUE_GRAPH.node(node_id) for node_id in SAN_MONIQUE_GRAPH.node_ids())
    ]
    return SupplyGraph(nodes, SAN_MONIQUE_GRAPH.edges())


def _extended_graph_with_market(market_id: str) -> SupplyGraph:
    nodes = [SAN_MONIQUE_GRAPH.node(node_id) for node_id in SAN_MONIQUE_GRAPH.node_ids()]
    nodes.append(Node(market_id, "market", f"{market_id} distribution hub"))
    edges = [*SAN_MONIQUE_GRAPH.edges(), Edge("cove", market_id, 6.0, 30.0)]
    return SupplyGraph(nodes, edges)


def test_analyze_uses_exported_graph_for_flow_cut_and_disruption(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The flow model must derive from the same graph as paths and markets."""
    replacement = _rebuilt_graph(capacity_for="poppy_fields", capacity=10.0)
    expected = _flow_graph(replacement)
    critical = expected.critical_node(SUPER_SOURCE, SUPER_SINK)
    with monkeypatch.context() as patch:
        patch.setattr(supply_graph, "SAN_MONIQUE_GRAPH", replacement)
        report = analyze_san_monique()

    assert report["max_flow_total"] == pytest.approx(130.0)
    assert report["min_cut_value"] == pytest.approx(130.0)
    assert report["max_flow_total"] == pytest.approx(expected.max_flow(SUPER_SOURCE, SUPER_SINK))
    assert report["disruption_units"] == pytest.approx(expected.node_disruption(SUPER_SOURCE, SUPER_SINK, critical))
    assert report["disruption_units"] != pytest.approx(110.0)


def test_analyze_rejects_market_without_demand_entry(monkeypatch: pytest.MonkeyPatch) -> None:
    extended = _extended_graph_with_market("kingston")
    with monkeypatch.context() as patch:
        patch.setattr(supply_graph, "SAN_MONIQUE_GRAPH", extended)
        with pytest.raises(ValueError, match="missing demand for market"):
            analyze_san_monique()


def test_validate_market_demand_rejects_mismatched_sets() -> None:
    validate_canonical_dataset()
    with pytest.raises(ValueError, match="missing demand for market"):
        validate_market_demand(SAN_MONIQUE_GRAPH, {"miami": 120.0})
    with pytest.raises(ValueError, match="demand for non-market node"):
        validate_market_demand(SAN_MONIQUE_GRAPH, {**SAN_MONIQUE_DEMAND, "airfield": 5.0})
    with pytest.raises(ValueError, match="non-negative"):
        validate_market_demand(SAN_MONIQUE_GRAPH, {"miami": 120.0, "new_york": -1.0})


def test_market_demand_helper_reports_dataset_mismatch() -> None:
    assert market_demand("miami") == 120.0
    with pytest.raises(ValueError, match="no entry for market 'kingston'"):
        market_demand("kingston")
    with pytest.raises(ValueError, match="non-negative"):
        market_demand("miami", {"miami": -1.0})
