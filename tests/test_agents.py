from cu_du_mcp import agents


def test_planning_agent_generates_nfreconfig():
    topo = {
        "source_cluster": "cluster-a",
        "target_cluster": "cluster-b",
        "current_ips": {"eth0": "192.0.2.1"}
    }
    nfreconfig = agents.planning_agent(topo)
    assert isinstance(nfreconfig, dict)
    assert nfreconfig.get("kind") == "NFReconfig"


def test_discovery_agent_stub_importable():
    topo = agents.discovery_agent("cluster-a", "cluster-b")
    assert "source_cluster" in topo
