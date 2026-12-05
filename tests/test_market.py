"""Unit tests for the :mod:`geometor.press.market` commercial availability audit."""

from __future__ import annotations

import json

from geometor.press import load_market, run_cli
from geometor.press.shelf import DEFAULT_RESOURCES_DIR


def test_load_market_yaml_and_json_parity() -> None:
    """Market audit loads cleanly from both YAML and JSON mirrors with full parity."""
    yaml_path = DEFAULT_RESOURCES_DIR / "market.yaml"
    json_path = DEFAULT_RESOURCES_DIR / "market.json"

    assert yaml_path.is_file()
    assert json_path.is_file()

    audit_yaml = load_market(yaml_path)
    audit_json = load_market(json_path)

    assert audit_yaml == audit_json
    assert audit_yaml.audit.baseline_year == 2026
    assert audit_yaml.audit.us_pd_cutoff_year == 1930
    assert set(audit_yaml.clusters.keys()) == {"A", "B", "C", "D", "E"}
    assert set(audit_yaml.waves.keys()) == {
        "wave_1_flagship",
        "wave_2_refurbish",
        "wave_3_differentiate",
        "wave_4_clearance_or_companion",
    }

    counts = audit_yaml.summary_counts()
    assert counts["entries"] == 56
    assert counts["repositories"] == 49
    assert counts["guardrails"] == 13
    assert len(audit_yaml.by_wave("wave_1_flagship")) == 18
    assert len(audit_yaml.by_copyright("public_domain_global")) == 42

    raw_json = json.loads(json_path.read_text(encoding="utf-8"))
    assert len(raw_json["entries"]) == counts["entries"]


def test_market_flagships_and_copyright_blockers() -> None:
    """Verify key Wave 1 opportunities and critical 2026 copyright guardrails."""
    audit = load_market()

    wave1_ids = {entry.id for entry in audit.by_wave("wave_1_flagship")}
    assert {
        "pacioli-divina-proportione",
        "hilbert-grundlagen",
        "mascheroni-compasso",
        "steiner-constructionen-1833",
        "ceva-de-lineis-rectis",
        "heron-works",
        "ptolemy-planisphaerium",
        "pappus-synagoge",
    }.issubset(wave1_ids)

    # Every Wave 1 flagship must be 100% globally public domain.
    for entry in audit.by_wave("wave_1_flagship"):
        assert entry.copyright_status == "public_domain_global"

    # Verify the three critical copyright blockers are explicitly flagged.
    hoenen = audit.by_repo("hoenen")[0]
    assert hoenen.copyright_status == "clearance_required"
    assert hoenen.wave == "wave_4_clearance_or_companion"
    assert "2049" in hoenen.copyright_notes

    altshiller = audit.by_repo("altshiller-court")[0]
    assert altshiller.copyright_status == "clearance_required"
    assert "2047" in altshiller.copyright_notes

    walter = audit.by_repo("walter-russell")[0]
    assert walter.copyright_status == "in_copyright_companion_only"

    brussell = audit.by_repo("bertrand-russell")[0]
    assert brussell.copyright_status == "public_domain_us_only"


def test_market_cli_commands(capsys: object) -> None:
    """Market CLI subcommands execute cleanly and render expected content."""
    assert run_cli(["market", "--summary"]) == 0
    assert run_cli(["market", "--wave", "wave_1_flagship"]) == 0
    assert run_cli(["market", "--cluster", "B", "--availability", "never_in_english"]) == 0
    assert run_cli(["market", "--copyright", "clearance_required"]) == 0

    captured = capsys.readouterr()  # type: ignore[attr-defined]
    assert "Commercial Market Availability Audit" in captured.out
    assert "pacioli" in captured.out
    assert "hoenen" in captured.out
