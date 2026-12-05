"""Unit tests for the two-track production catalog and 4-kit print calibration suite."""

from __future__ import annotations

import json
from pathlib import Path

from PIL import Image

from geometor.press import (
    build_all_calibration_kits,
    load_production,
    run_cli,
)
from geometor.press.shelf import DEFAULT_RESOURCES_DIR


def test_load_production_yaml_and_json_parity() -> None:
    """Production vendor catalog loads cleanly from JSON mirror and matches YAML."""
    yaml_path = DEFAULT_RESOURCES_DIR / "production.yaml"
    json_path = DEFAULT_RESOURCES_DIR / "production.json"

    assert yaml_path.is_file()
    assert json_path.is_file()

    cat_yaml = load_production(yaml_path)
    cat_json = load_production(json_path)
    assert cat_yaml == cat_json

    counts = cat_yaml.summary_counts()
    assert counts["vendors"] == 28
    assert counts["papers"] == 7
    assert counts["physics_laws"] == 6
    assert counts["calibration_kits"] == 4
    assert counts["tracks"]["pod"] == 11
    assert counts["tracks"]["fine"] == 17
    assert counts["regions"]["oregon"] == 6

    raw_json = json.loads(json_path.read_text(encoding="utf-8"))
    assert len(raw_json["vendors"]) == counts["vendors"]


def test_production_filters_and_cli(capsys: object) -> None:
    """Vendor queries and CLI subcommands execute cleanly."""
    cat = load_production()
    oregon_vendors = {v.id for v in cat.by_region("oregon")}
    assert {
        "portland-book-triad",
        "seizure-palace-pragmatic",
        "premier-press-pdx",
        "mc-laser-labs-pdx",
    }.issubset(oregon_vendors)

    shopify_foil = {
        v.id for v in cat.filter_vendors(metallic_foil=True, shopify_native=True)
    }
    assert {"bookvault-bespoke", "prodigi-art-foil"}.issubset(shopify_foil)

    assert run_cli(["vendors", "--summary"]) == 0
    assert run_cli(["vendors", "--category", "posters", "--foil"]) == 0
    assert run_cli(["vendors", "--region", "oregon", "--white-on-black"]) == 0

    captured = capsys.readouterr()  # type: ignore[attr-defined]
    assert "Two-Track Production & Vendor Catalog" in captured.out
    assert "prodigi-art-foil" in captured.out
    assert "seizure-palace-pragmatic" in captured.out


def test_build_all_four_calibration_kits(tmp_path: Path) -> None:
    """All 4 print calibration kits generate valid PDFs and a strict 3-channel Prodigi PNG."""
    files = build_all_calibration_kits(tmp_path, kit="all", prodigi_dpi=72)
    assert len(files) == 8

    expected_names = {
        "kit1_book_interior_6x9.pdf",
        "kit2_book_cover_6x9.pdf",
        "kit2_book_cover_foil_mask.pdf",
        "kit3_card_tarot_275x475.pdf",
        "kit3_card_a2_5x7.pdf",
        "kit3_card_foil_white_masks.pdf",
        "kit4_poster_18x24.pdf",
        "kit4_prodigi_art_foil_18x24.png",
    }
    assert {p.name for p in files} == expected_names

    for path in files:
        assert path.is_file()
        assert path.stat().st_size > 4_000
        if path.suffix == ".pdf":
            assert path.read_bytes()[:4] == b"%PDF"

    # Verify strict 3-channel Prodigi ART-FOIL pixel encoding on the PNG
    png_path = tmp_path / "kit4_prodigi_art_foil_18x24.png"
    with Image.open(png_path) as img:
        assert img.mode == "RGBA"
        assert img.size == (18 * 72, 24 * 72)
        unique_colors = set(img.get_flattened_data())
        allowed = {
            (0, 0, 0, 255),        # matte UV black
            (254, 254, 254, 255),  # opaque white underbase (#FEFEFE)
            (255, 255, 255, 0),    # exposed raw metallic foil (transparent)
        }
        assert unique_colors == allowed

    # Verify regenerating a kit with custom font/accent style overrides via CLI
    custom_dir = tmp_path / "custom_style"
    assert (
        run_cli(
            [
                "calibrate",
                "--kit",
                "kit2",
                "--output-dir",
                str(custom_dir),
                "--serif-font",
                '"DejaVu Serif", serif',
                "--gold-accent",
                "#d4af37",
            ]
        )
        == 0
    )
    assert (custom_dir / "kit2_book_cover_6x9.pdf").is_file()
    assert (custom_dir / "kit2_book_cover_foil_mask.pdf").is_file()
