from types import SimpleNamespace

from app.backend.services.graph import create_graph


def test_create_graph_connects_start_to_first_analyst_when_input_node_feeds_it():
    nodes = [
        SimpleNamespace(id="stock-analyzer-node_ampg1l", type="stock-analyzer-node"),
        SimpleNamespace(id="portfolio_manager_mj2zte", type="portfolio-manager-node"),
        SimpleNamespace(id="aswath_damodaran_rjh781", type="agent-node"),
    ]
    edges = [
        SimpleNamespace(source="stock-analyzer-node_ampg1l", target="aswath_damodaran_rjh781", id="e1"),
        SimpleNamespace(source="aswath_damodaran_rjh781", target="portfolio_manager_mj2zte", id="e2"),
    ]

    graph = create_graph(nodes, edges)

    assert ("start_node", "aswath_damodaran_rjh781") in graph.edges
    assert ("stock-analyzer-node_ampg1l", "aswath_damodaran_rjh781") not in graph.edges


def test_create_graph_ignores_canvas_self_loops_when_finding_start_nodes():
    nodes = [
        SimpleNamespace(id="stock-analyzer-node_ampg1l", type="stock-analyzer-node"),
        SimpleNamespace(id="portfolio_manager_mj2zte", type="portfolio-manager-node"),
        SimpleNamespace(id="aswath_damodaran_rjh781", type="agent-node"),
    ]
    edges = [
        SimpleNamespace(source="stock-analyzer-node_ampg1l", target="aswath_damodaran_rjh781", id="e1"),
        SimpleNamespace(source="aswath_damodaran_rjh781", target="aswath_damodaran_rjh781", id="e2"),
        SimpleNamespace(source="aswath_damodaran_rjh781", target="portfolio_manager_mj2zte", id="e3"),
    ]

    graph = create_graph(nodes, edges)

    assert ("start_node", "aswath_damodaran_rjh781") in graph.edges
    assert ("aswath_damodaran_rjh781", "aswath_damodaran_rjh781") not in graph.edges
