from pathlib import Path

import yaml

CONFIG_DIR = Path(__file__).resolve().parents[1] / "config"


def test_features_config_has_no_leakage_overlap():
    cfg = yaml.safe_load((CONFIG_DIR / "features.yaml").read_text())
    allowlist = set(
        cfg["origination_allowlist"]["numeric"]
        + cfg["origination_allowlist"]["categorical"]
        + cfg["origination_allowlist"]["date_derived"]
    )
    blocklist = set(cfg["post_origination_blocklist"])
    benchmark = set(cfg["benchmark_columns"])
    redundant = set(cfg["redundant_origination_excluded"])

    assert allowlist.isdisjoint(blocklist), f"Leakage overlap: {allowlist & blocklist}"
    assert allowlist.isdisjoint(benchmark), f"Benchmark overlap: {allowlist & benchmark}"
    assert allowlist.isdisjoint(redundant), f"Redundant overlap: {allowlist & redundant}"


def test_business_assumptions_valid_ranges():
    cfg = yaml.safe_load((CONFIG_DIR / "business_assumptions.yaml").read_text())
    fin = cfg["finance"]
    sc = cfg["scorecard"]
    gates = cfg["validation_gates"]

    assert 0.0 < fin["default_cof_annual_rate"] < 0.25
    assert 0.0 <= fin["default_opex_rate"] < 0.10
    assert 0.0 < fin["amortizing_duration_factor"] <= 1.0
    assert sc["min_score"] < sc["base_score"] < sc["max_score"]
    assert 0.0 < sc["iv_min_threshold"] < sc["iv_suspicious_threshold"]
    assert 0.0 < gates["min_gini"] < 1.0
    assert 0.0 < gates["min_ks"] < 1.0
    assert 0.0 < gates["max_psi_stable"] < gates["max_psi_warning"]
