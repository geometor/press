"""Typed loader and query engine for the GEOMETOR Press commercial market audit."""

from __future__ import annotations

from dataclasses import dataclass
import json
from pathlib import Path
from typing import Any

from .shelf import DEFAULT_RESOURCES_DIR


@dataclass(frozen=True)
class MarketAuditProfile:
    """Top-level metadata describing the commercial market audit snapshot."""

    date: str
    baseline_year: int
    us_pd_cutoff_year: int
    scope: str
    summary: str


@dataclass(frozen=True)
class WaveSpec:
    """Go-to-market release wave metadata."""

    key: str
    title: str
    subtitle: str


@dataclass(frozen=True)
class ClusterSpec:
    """Thematic research cluster definition."""

    key: str
    title: str
    series: str


@dataclass(frozen=True)
class MarketEntry:
    """Commercial availability, pricing, and copyright audit record for a gathered work."""

    id: str
    org: str
    repo: str
    slug: str
    author: str
    title: str
    year: str
    cluster: str
    series: str
    wave: str
    availability_tier: str
    bilingual_in_print: bool
    bilingual_notes: str
    active_editions: str
    pod_or_used_market: str
    copyright_status: str
    copyright_notes: str
    do_not_reuse: tuple[str, ...]
    market_gap: str
    live_readiness: str


@dataclass(frozen=True)
class CopyrightGuardrail:
    """Safe public-domain source paired against copyrighted translations to avoid."""

    work: str
    safe_pd_source: str
    avoid_copyrighted: str


@dataclass(frozen=True)
class MarketAudit:
    """Immutable market availability and copyright audit across gathered books."""

    audit: MarketAuditProfile
    waves: dict[str, WaveSpec]
    clusters: dict[str, ClusterSpec]
    entries: tuple[MarketEntry, ...]
    copyright_guardrails: tuple[CopyrightGuardrail, ...]

    def by_wave(self, wave: str) -> list[MarketEntry]:
        """Return market entries assigned to a specific go-to-market wave."""
        return [entry for entry in self.entries if entry.wave == wave]

    def by_cluster(self, cluster: str) -> list[MarketEntry]:
        """Return market entries belonging to a specific research cluster (A-E)."""
        code = cluster.upper()
        return [entry for entry in self.entries if entry.cluster.upper() == code]

    def by_availability(self, tier: str) -> list[MarketEntry]:
        """Return market entries matching a specific availability tier."""
        return [entry for entry in self.entries if entry.availability_tier == tier]

    def by_copyright(self, status: str) -> list[MarketEntry]:
        """Return market entries matching a specific 2026 copyright status."""
        return [entry for entry in self.entries if entry.copyright_status == status]

    def by_repo(self, repo_name: str) -> list[MarketEntry]:
        """Return all market entries associated with a repository slug."""
        return [entry for entry in self.entries if entry.repo == repo_name]

    def summary_counts(self) -> dict[str, Any]:
        """Compute aggregate counts across waves, clusters, availability, and rights."""
        wave_counts: dict[str, int] = {}
        cluster_counts: dict[str, int] = {}
        availability_counts: dict[str, int] = {}
        copyright_counts: dict[str, int] = {}
        repos: set[str] = set()
        bilingual_count = 0

        for entry in self.entries:
            repos.add(f"{entry.org}/{entry.repo}")
            wave_counts[entry.wave] = wave_counts.get(entry.wave, 0) + 1
            cluster_counts[entry.cluster] = cluster_counts.get(entry.cluster, 0) + 1
            availability_counts[entry.availability_tier] = (
                availability_counts.get(entry.availability_tier, 0) + 1
            )
            copyright_counts[entry.copyright_status] = (
                copyright_counts.get(entry.copyright_status, 0) + 1
            )
            if entry.bilingual_in_print:
                bilingual_count += 1

        return {
            "entries": len(self.entries),
            "repositories": len(repos),
            "bilingual_in_print": bilingual_count,
            "guardrails": len(self.copyright_guardrails),
            "waves": wave_counts,
            "clusters": cluster_counts,
            "availability": availability_counts,
            "copyright": copyright_counts,
        }


def _read_raw_market(path: Path | None = None) -> dict[str, Any]:
    """Read raw market audit dictionary from YAML (preferred) or JSON mirror."""
    if path is not None:
        if not path.is_file():
            msg = f"Market audit manifest not found: {path}"
            raise FileNotFoundError(msg)
        if path.suffix.lower() == ".json":
            return dict(json.loads(path.read_text(encoding="utf-8")))
        try:
            import yaml  # type: ignore[import-untyped]

            return dict(yaml.safe_load(path.read_text(encoding="utf-8")))
        except ModuleNotFoundError:
            json_fallback = path.with_suffix(".json")
            if json_fallback.is_file():
                return dict(json.loads(json_fallback.read_text(encoding="utf-8")))
            raise

    yaml_path = DEFAULT_RESOURCES_DIR / "market.yaml"
    json_path = DEFAULT_RESOURCES_DIR / "market.json"
    if yaml_path.is_file():
        try:
            import yaml

            return dict(yaml.safe_load(yaml_path.read_text(encoding="utf-8")))
        except ModuleNotFoundError:
            if json_path.is_file():
                return dict(json.loads(json_path.read_text(encoding="utf-8")))
    if json_path.is_file():
        return dict(json.loads(json_path.read_text(encoding="utf-8")))

    msg = f"No market audit manifest found in {DEFAULT_RESOURCES_DIR}"
    raise FileNotFoundError(msg)


def sync_market_json(
    yaml_path: Path | None = None,
    json_path: Path | None = None,
) -> Path:
    """Serialize ``resources/market.yaml`` into its synchronized JSON mirror."""
    src = yaml_path or (DEFAULT_RESOURCES_DIR / "market.yaml")
    dst = json_path or src.with_suffix(".json")
    raw = _read_raw_market(src)
    dst.write_text(
        json.dumps(raw, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    return dst


def load_market(path: Path | None = None) -> MarketAudit:
    """Load and validate the GEOMETOR Press commercial market availability audit.

    Args:
        path: Optional explicit path to ``market.yaml`` or ``market.json``.

    Returns:
        Typed :class:`MarketAudit` instance.
    """
    raw = _read_raw_market(path)
    meta = raw["audit"]
    audit_profile = MarketAuditProfile(
        date=str(meta["date"]),
        baseline_year=int(meta["baseline_year"]),
        us_pd_cutoff_year=int(meta["us_pd_cutoff_year"]),
        scope=str(meta["scope"]),
        summary=str(meta["summary"]),
    )

    waves_map: dict[str, WaveSpec] = {}
    for key, w_raw in raw.get("waves", {}).items():
        waves_map[str(key)] = WaveSpec(
            key=str(key),
            title=str(w_raw["title"]),
            subtitle=str(w_raw["subtitle"]),
        )

    clusters_map: dict[str, ClusterSpec] = {}
    for key, c_raw in raw.get("clusters", {}).items():
        clusters_map[str(key)] = ClusterSpec(
            key=str(key),
            title=str(c_raw["title"]),
            series=str(c_raw["series"]),
        )

    entries: list[MarketEntry] = []
    for item in raw.get("entries", []):
        entries.append(
            MarketEntry(
                id=str(item["id"]),
                org=str(item["org"]),
                repo=str(item["repo"]),
                slug=str(item["slug"]),
                author=str(item["author"]),
                title=str(item["title"]),
                year=str(item["year"]),
                cluster=str(item["cluster"]),
                series=str(item["series"]),
                wave=str(item["wave"]),
                availability_tier=str(item["availability_tier"]),
                bilingual_in_print=bool(item["bilingual_in_print"]),
                bilingual_notes=str(item["bilingual_notes"]),
                active_editions=str(item["active_editions"]),
                pod_or_used_market=str(item["pod_or_used_market"]),
                copyright_status=str(item["copyright_status"]),
                copyright_notes=str(item["copyright_notes"]),
                do_not_reuse=tuple(str(x) for x in item.get("do_not_reuse", [])),
                market_gap=str(item["market_gap"]),
                live_readiness=str(item["live_readiness"]),
            )
        )

    guardrails = tuple(
        CopyrightGuardrail(
            work=str(g["work"]),
            safe_pd_source=str(g["safe_pd_source"]),
            avoid_copyrighted=str(g["avoid_copyrighted"]),
        )
        for g in raw.get("copyright_guardrails", [])
    )

    return MarketAudit(
        audit=audit_profile,
        waves=waves_map,
        clusters=clusters_map,
        entries=tuple(entries),
        copyright_guardrails=guardrails,
    )
