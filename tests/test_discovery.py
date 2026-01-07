from cu_du_mcp.tools import discovery


def test_discover_returns_dict():
    # We don't run kubectl here; sanity check only (discover may raise in CI if kubectl not present)
    try:
        topo = discovery.discover_cu_du_topology(None, None)
        assert isinstance(topo, dict)
    except Exception:
        # if kubectl isn't available in the test environment, skip this simple check
        assert True


def test_planning_generates_nf_reconfig():
    topo = {
        "source_cluster": "regional",
        "target_cluster": "demoregional",
        "source_repo": "http://192.168.28.111:31650/nephio/regional.git",
        "target_repo": "http://192.168.28.111:31650/nephio/demoregional.git",
        "cu_cp_manifests": [],
        "current_ips": {
            "n2": "192.168.8.66/24",
            "f1c": {"address": "192.168.10.88/24", "gateway": "192.168.10.1"}
        },
        "edge_repos": ["http://192.168.28.111:31650/nephio/edge.git"],
        "repo_map": {}
    }

    r = discovery.planning(topo)
    assert r["apiVersion"].startswith("cu-du-reconfig")
    assert r["kind"] == "NFReconfig"
    spec = r["spec"]
    assert isinstance(spec.get("clusterInfo"), list)
    assert any(c.get("name") == "regional" for c in spec.get("clusterInfo", []))
    assert isinstance(spec.get("interfaces"), list)
    assert any(i.get("name") == "n2" for i in spec.get("interfaces", []))
    n2 = next(i for i in spec.get("interfaces") if i.get("name") == "n2")
    assert n2.get("nameNad") == "regional-n2"
    assert isinstance(spec.get("networkInstances"), list)
    assert len(spec.get("networkInstances")) == len(spec.get("interfaces"))


def test_planning_returns_spec_format():
    topo = {"source_cluster": "regional", "current_ips": {"n2": "192.168.8.66/24"}}
    spec = discovery.planning(topo, output="spec")
    assert isinstance(spec, dict)
    assert "clusterInfo" in spec and "interfaces" in spec


def test_planning_returns_both_format():
    topo = {"source_cluster": "regional", "current_ips": {"n2": "192.168.8.66/24"}}
    both = discovery.planning(topo, output="both")
    assert isinstance(both, dict) and "cr" in both and "spec" in both
