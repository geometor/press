"""Typed loader and query engine for the GEOMETOR Press production & vendor manifest."""

from __future__ import annotations

from dataclasses import dataclass
import json
from pathlib import Path
from typing import Any

from .shelf import DEFAULT_RESOURCES_DIR


@dataclass(frozen=True)
class ProductionProfile:
    """Top-level metadata for the two-track sovereign production manifest."""

    date: str
    home_region: str
    summary: str


@dataclass(frozen=True)
class PrepressLaw:
    """Codified physical prepress rule for white-on-black, foil, or book production."""

    id: str
    title: str
    rule: str


@dataclass(frozen=True)
class PaperSpec:
    """Verified archival paper or cardstock specification."""

    id: str
    name: str
    weight: str
    ground: str
    use_case: str


@dataclass(frozen=True)
class VendorSpec:
    """Verified Track 1 POD, Track 2 Fine Print House, or fulfillment vendor."""

    id: str
    name: str
    location: str
    region: str
    division: str
    category: str
    track: str
    moq: str
    max_size: str
    capabilities: str
    white_on_black: bool
    metallic_foil: bool
    pricing_notes: str
    shopify_native: bool
    notes: str
    url: str


@dataclass(frozen=True)
class CalibrationKitSpec:
    """Specification for one of the four GEOMETOR print calibration kits."""

    id: str
    title: str
    division: str
    files: tuple[str, ...]
    measures: str
    target_shops: str


@dataclass(frozen=True)
class ProductionCatalog:
    """Immutable master catalog of print vendors, archival stocks, and calibration kits."""

    profile: ProductionProfile
    physics_laws: tuple[PrepressLaw, ...]
    papers: tuple[PaperSpec, ...]
    vendors: tuple[VendorSpec, ...]
    calibration_kits: tuple[CalibrationKitSpec, ...]

    def by_category(self, category: str) -> list[VendorSpec]:
        """Return vendors matching a product category (books, cards, posters, wall_graphics, fulfillment)."""
        return [v for v in self.vendors if v.category == category]

    def by_track(self, track: str) -> list[VendorSpec]:
        """Return vendors matching a production track (``pod`` or ``fine``)."""
        return [v for v in self.vendors if v.track == track]

    def by_division(self, division: str) -> list[VendorSpec]:
        """Return vendors assigned to ``books`` or ``special_projects``."""
        return [v for v in self.vendors if v.division == division]

    def by_region(self, region: str) -> list[VendorSpec]:
        """Return vendors matching a geographic region (e.g., ``oregon``, ``pnw``)."""
        return [v for v in self.vendors if v.region == region]

    def filter_vendors(
        self,
        *,
        category: str | None = None,
        track: str | None = None,
        division: str | None = None,
        region: str | None = None,
        white_on_black: bool = False,
        metallic_foil: bool = False,
        shopify_native: bool = False,
    ) -> list[VendorSpec]:
        """Filter vendors across any combination of criteria."""
        results = list(self.vendors)
        if category:
            results = [v for v in results if v.category == category]
        if track:
            results = [v for v in results if v.track == track]
        if division:
            results = [v for v in results if v.division == division]
        if region:
            results = [v for v in results if v.region == region]
        if white_on_black:
            results = [v for v in results if v.white_on_black]
        if metallic_foil:
            results = [v for v in results if v.metallic_foil]
        if shopify_native:
            results = [v for v in results if v.shopify_native]
        return results

    def summary_counts(self) -> dict[str, Any]:
        """Compute aggregate counts across divisions, categories, tracks, and capabilities."""
        category_counts: dict[str, int] = {}
        track_counts: dict[str, int] = {}
        region_counts: dict[str, int] = {}
        white_on_black_count = 0
        metallic_foil_count = 0
        shopify_count = 0

        for v in self.vendors:
            category_counts[v.category] = category_counts.get(v.category, 0) + 1
            track_counts[v.track] = track_counts.get(v.track, 0) + 1
            region_counts[v.region] = region_counts.get(v.region, 0) + 1
            if v.white_on_black:
                white_on_black_count += 1
            if v.metallic_foil:
                metallic_foil_count += 1
            if v.shopify_native:
                shopify_count += 1

        return {
            "vendors": len(self.vendors),
            "papers": len(self.papers),
            "physics_laws": len(self.physics_laws),
            "calibration_kits": len(self.calibration_kits),
            "white_on_black": white_on_black_count,
            "metallic_foil": metallic_foil_count,
            "shopify_native": shopify_count,
            "categories": category_counts,
            "tracks": track_counts,
            "regions": region_counts,
        }


def _read_raw_production(path: Path | None = None) -> dict[str, Any]:
    """Read raw production manifest dictionary from YAML (preferred) or JSON mirror."""
    if path is not None:
        if not path.is_file():
            msg = f"Production manifest not found: {path}"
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

    yaml_path = DEFAULT_RESOURCES_DIR / "production.yaml"
    json_path = DEFAULT_RESOURCES_DIR / "production.json"
    if yaml_path.is_file():
        try:
            import yaml

            return dict(yaml.safe_load(yaml_path.read_text(encoding="utf-8")))
        except ModuleNotFoundError:
            if json_path.is_file():
                return dict(json.loads(json_path.read_text(encoding="utf-8")))
    if json_path.is_file():
        return dict(json.loads(json_path.read_text(encoding="utf-8")))

    msg = f"No production manifest found in {DEFAULT_RESOURCES_DIR}"
    raise FileNotFoundError(msg)


def sync_production_json(
    yaml_path: Path | None = None,
    json_path: Path | None = None,
) -> Path:
    """Serialize ``resources/production.yaml`` into its synchronized JSON mirror."""
    src = yaml_path or (DEFAULT_RESOURCES_DIR / "production.yaml")
    dst = json_path or src.with_suffix(".json")
    raw = _read_raw_production(src)
    dst.write_text(
        json.dumps(raw, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    return dst


def load_production(path: Path | None = None) -> ProductionCatalog:
    """Load and validate the GEOMETOR Press production & vendor catalog."""
    raw = _read_raw_production(path)
    p_raw = raw["profile"]
    profile = ProductionProfile(
        date=str(p_raw["date"]),
        home_region=str(p_raw["home_region"]),
        summary=str(p_raw["summary"]),
    )

    laws = tuple(
        PrepressLaw(
            id=str(item["id"]),
            title=str(item["title"]),
            rule=str(item["rule"]),
        )
        for item in raw.get("physics_laws", [])
    )

    papers = tuple(
        PaperSpec(
            id=str(item["id"]),
            name=str(item["name"]),
            weight=str(item["weight"]),
            ground=str(item["ground"]),
            use_case=str(item["use_case"]),
        )
        for item in raw.get("papers", [])
    )

    vendors = tuple(
        VendorSpec(
            id=str(item["id"]),
            name=str(item["name"]),
            location=str(item["location"]),
            region=str(item["region"]),
            division=str(item["division"]),
            category=str(item["category"]),
            track=str(item["track"]),
            moq=str(item["moq"]),
            max_size=str(item["max_size"]),
            capabilities=str(item["capabilities"]),
            white_on_black=bool(item["white_on_black"]),
            metallic_foil=bool(item["metallic_foil"]),
            pricing_notes=str(item["pricing_notes"]),
            shopify_native=bool(item["shopify_native"]),
            notes=str(item["notes"]),
            url=str(item["url"]),
        )
        for item in raw.get("vendors", [])
    )

    kits = tuple(
        CalibrationKitSpec(
            id=str(item["id"]),
            title=str(item["title"]),
            division=str(item["division"]),
            files=tuple(str(f) for f in item.get("files", [])),
            measures=str(item["measures"]),
            target_shops=str(item["target_shops"]),
        )
        for item in raw.get("calibration_kits", [])
    )

    return ProductionCatalog(
        profile=profile,
        physics_laws=laws,
        papers=papers,
        vendors=vendors,
        calibration_kits=kits,
    )
