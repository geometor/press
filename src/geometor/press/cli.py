"""Command-line interface for inspecting the GEOMETOR Press shelf and census."""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Sequence

from .calibration import (
    DEFAULT_CALIBRATION_DIR,
    DEFAULT_CALIBRATION_STYLE,
    CalibrationStyle,
    build_all_calibration_kits,
)
from .census import DEFAULT_CENSUS_JSON, scan_workspace, write_census_json
from .market import MarketAudit, load_market
from .production import ProductionCatalog, load_production
from .shelf import ShelfCatalog, load_shelf


def _print_summary(catalog: ShelfCatalog) -> None:
    counts = catalog.summary_counts()
    print(f"{catalog.imprint.name} — {catalog.imprint.tagline}")
    print(f"Engine: {catalog.imprint.engine} | Portal: {catalog.imprint.portal}")
    print("-" * 76)
    print(
        f"Repositories: {counts['repositories']} | "
        f"Book Works: {counts['works']} | "
        f"RST Docs: {counts['docsrc_rst']:,} | "
        f"Folios: {counts['folios']:,} | "
        f"SVGs: {counts['svgs']:,}"
    )
    print("\nReadiness Stages:")
    for stage, num in counts["stages"].items():
        print(f"  - {stage:22s}: {num:2d} repos")
    print("\nSpine Series:")
    for key, num in counts["series"].items():
        spec = catalog.series.get(key)
        label = f"{spec.title} ({spec.accent})" if spec else key
        print(f"  - {key:16s}: {num:2d} repos  [{label}]")
    print("\nDerived Tactile & Digital Products:")
    for kind, num in counts["derived_products"].items():
        print(f"  - {kind:18s}: {num:2d} product lines")


def _print_shelf(
    catalog: ShelfCatalog,
    stage: str | None = None,
    series: str | None = None,
) -> None:
    entries = list(catalog.entries)
    if stage:
        entries = [e for e in entries if e.stage == stage]
    if series:
        entries = [e for e in entries if e.series == series]

    header = f"{'REPO':18s} | {'SERIES':12s} | {'STAGE':20s} | {'WORKS':5s} | {'TITLE'}"
    print(header)
    print("-" * len(header))
    for entry in entries:
        first_title = entry.works[0].title if entry.works else "(Infrastructure / App)"
        print(
            f"{entry.repo:18s} | {entry.series:12s} | {entry.stage:20s} | "
            f"{len(entry.works):5d} | {first_title[:56]}"
        )


def _print_products(catalog: ShelfCatalog, kind: str | None = None) -> None:
    items = catalog.all_derived_products(kind=kind)
    header = f"{'KIND':16s} | {'REPO':16s} | {'PRODUCT TITLE'}"
    print(header)
    print("-" * len(header))
    for entry, prod in items:
        print(f"{prod.kind:16s} | {entry.repo:16s} | {prod.title}")


def _print_market_summary(audit: MarketAudit) -> None:
    counts = audit.summary_counts()
    print(f"GEOMETOR Press — Commercial Market Availability Audit ({audit.audit.date})")
    print(f"Scope: {audit.audit.scope}")
    print("-" * 78)
    print(
        f"Audited Entries: {counts['entries']} | "
        f"Repositories: {counts['repositories']} | "
        f"Bilingual In Print: {counts['bilingual_in_print']} | "
        f"Guardrails: {counts['guardrails']}"
    )
    print("\nGo-to-Market Waves:")
    for key, spec in audit.waves.items():
        num = counts["waves"].get(key, 0)
        print(f"  - {key:30s}: {num:2d} works  [{spec.title}]")
    print("\nAvailability Tiers:")
    for tier, num in sorted(counts["availability"].items()):
        print(f"  - {tier:26s}: {num:2d} works")
    print("\nCopyright Status (2026):")
    for status, num in sorted(counts["copyright"].items()):
        print(f"  - {status:30s}: {num:2d} works")


def _print_market_entries(
    audit: MarketAudit,
    wave: str | None = None,
    cluster: str | None = None,
    availability: str | None = None,
    copyright_status: str | None = None,
) -> None:
    entries = list(audit.entries)
    if wave:
        entries = [e for e in entries if e.wave == wave]
    if cluster:
        code = cluster.upper()
        entries = [e for e in entries if e.cluster.upper() == code]
    if availability:
        entries = [e for e in entries if e.availability_tier == availability]
    if copyright_status:
        entries = [e for e in entries if e.copyright_status == copyright_status]

    header = (
        f"{'REPO':18s} | {'CL':2s} | {'WAVE':18s} | "
        f"{'AVAILABILITY':22s} | {'RIGHTS':22s} | {'TITLE'}"
    )
    print(header)
    print("-" * len(header))
    for entry in entries:
        print(
            f"{entry.repo:18s} | {entry.cluster:2s} | {entry.wave[:18]:18s} | "
            f"{entry.availability_tier:22s} | {entry.copyright_status[:22]:22s} | "
            f"{entry.title[:46]}"
        )


def _print_production_summary(catalog: ProductionCatalog) -> None:
    counts = catalog.summary_counts()
    print(f"GEOMETOR Press — Two-Track Production & Vendor Catalog ({catalog.profile.date})")
    print(f"Home Region: {catalog.profile.home_region}")
    print("-" * 78)
    print(
        f"Vendors: {counts['vendors']} | "
        f"Papers: {counts['papers']} | "
        f"Prepress Laws: {counts['physics_laws']} | "
        f"Calibration Kits: {counts['calibration_kits']}"
    )
    print(
        f"White-on-Black: {counts['white_on_black']} | "
        f"Metallic Foil: {counts['metallic_foil']} | "
        f"Shopify Native: {counts['shopify_native']}"
    )
    print("\nBy Track:")
    for track, num in sorted(counts["tracks"].items()):
        print(f"  - {track:12s}: {num:2d} vendors")
    print("\nBy Category:")
    for cat, num in sorted(counts["categories"].items()):
        print(f"  - {cat:16s}: {num:2d} vendors")


def _print_vendors(
    catalog: ProductionCatalog,
    *,
    category: str | None = None,
    track: str | None = None,
    region: str | None = None,
    white_on_black: bool = False,
    metallic_foil: bool = False,
    shopify_native: bool = False,
) -> None:
    items = catalog.filter_vendors(
        category=category,
        track=track,
        region=region,
        white_on_black=white_on_black,
        metallic_foil=metallic_foil,
        shopify_native=shopify_native,
    )
    header = f"{'ID':26s} | {'CAT':13s} | {'TRK':4s} | {'MOQ':14s} | {'W/B':3s} | {'FOIL':4s} | {'NAME'}"
    print(header)
    print("-" * len(header))
    for v in items:
        wb = "yes" if v.white_on_black else "-"
        fl = "yes" if v.metallic_foil else "-"
        print(
            f"{v.id[:26]:26s} | {v.category:13s} | {v.track:4s} | "
            f"{v.moq[:14]:14s} | {wb:3s} | {fl:4s} | {v.name[:44]}"
        )


def build_parser() -> argparse.ArgumentParser:
    """Construct the argument parser for ``geometor-press``."""
    parser = argparse.ArgumentParser(
        prog="press",
        description="GEOMETOR Press — Shelf Manifest, Product Matrix & Workspace Census CLI.",
    )
    sub = parser.add_subparsers(dest="command")

    sub.add_parser("summary", help="Display imprint, stage, series, and product totals.")

    shelf_p = sub.add_parser("shelf", help="List cataloged repositories and book works.")
    shelf_p.add_argument("--stage", default=None, help="Filter by readiness stage.")
    shelf_p.add_argument("--series", default=None, help="Filter by spine series key.")

    prod_p = sub.add_parser(
        "products",
        help="List derived card decks, greeting cards, posters, and apps.",
    )
    prod_p.add_argument(
        "--kind",
        default=None,
        choices=["cards_collector", "cards_greeting", "poster", "app"],
        help="Filter by product kind.",
    )

    market_p = sub.add_parser(
        "market",
        help="Inspect the 2026 commercial book-market availability and rights audit.",
    )
    market_p.add_argument(
        "--summary",
        action="store_true",
        help="Display aggregate counts across waves, availability tiers, and rights.",
    )
    market_p.add_argument(
        "--wave",
        default=None,
        help="Filter by go-to-market wave key (e.g., wave_1_flagship).",
    )
    market_p.add_argument(
        "--cluster",
        default=None,
        choices=["A", "B", "C", "D", "E", "a", "b", "c", "d", "e"],
        help="Filter by research cluster (A-E).",
    )
    market_p.add_argument(
        "--availability",
        default=None,
        help="Filter by availability tier (e.g., never_in_english, pod_scan_only).",
    )
    market_p.add_argument(
        "--copyright",
        default=None,
        help="Filter by 2026 copyright status (e.g., public_domain_global, clearance_required).",
    )

    vendors_p = sub.add_parser(
        "vendors",
        help="Inspect Track 1 POD and Track 2 Fine Print House vendors across Books, Cards, Posters & Wall Graphics.",
    )
    vendors_p.add_argument(
        "--summary",
        action="store_true",
        help="Display aggregate vendor, track, paper, and calibration kit counts.",
    )
    vendors_p.add_argument(
        "--category",
        default=None,
        choices=["books", "cards", "posters", "wall_graphics", "fulfillment"],
        help="Filter by product category.",
    )
    vendors_p.add_argument(
        "--track",
        default=None,
        choices=["pod", "fine"],
        help="Filter by production track (pod or fine).",
    )
    vendors_p.add_argument(
        "--region",
        default=None,
        help="Filter by region (e.g., oregon, pnw, north_america, global).",
    )
    vendors_p.add_argument(
        "--white-on-black",
        action="store_true",
        help="Show only vendors supporting white-on-black dark-ground printing.",
    )
    vendors_p.add_argument(
        "--foil",
        action="store_true",
        help="Show only vendors supporting metallic foil or brushed-metal output.",
    )
    vendors_p.add_argument(
        "--shopify",
        action="store_true",
        help="Show only vendors with native Shopify POD integration.",
    )

    cal_p = sub.add_parser(
        "calibrate",
        help="Generate the 4-Kit GEOMETOR Print Calibration Suite (Books, Cover/Foil, Cards, Poster/Prodigi ART-FOIL).",
    )
    cal_p.add_argument(
        "--kit",
        default="all",
        choices=["all", "kit1", "kit2", "kit3", "kit4"],
        help="Which calibration kit to build (default: all).",
    )
    cal_p.add_argument(
        "--output-dir",
        type=Path,
        default=DEFAULT_CALIBRATION_DIR,
        help="Destination directory for calibration PDFs and PNGs.",
    )
    cal_p.add_argument(
        "--prodigi-dpi",
        type=int,
        default=300,
        help="Resolution in DPI for the Kit 4 Prodigi ART-FOIL PNG (default: 300).",
    )
    cal_p.add_argument(
        "--serif-font",
        default=None,
        help="Override CSS serif font stack when regenerating kits (e.g., '\"EB Garamond\", serif').",
    )
    cal_p.add_argument(
        "--sans-font",
        default=None,
        help="Override CSS sans-serif font stack when regenerating kits.",
    )
    cal_p.add_argument(
        "--mono-font",
        default=None,
        help="Override CSS monospace font stack when regenerating kits.",
    )
    cal_p.add_argument(
        "--gold-accent",
        default=None,
        help="Override primary gold accent hex color (default: #e8b85a).",
    )

    census_p = sub.add_parser(
        "census",
        help="Run live read-only repository census across the GEOMETOR workspace.",
    )
    census_p.add_argument(
        "--workspace",
        type=Path,
        default=Path("/home/phi/PROJECTS/geometor"),
        help="Path to the GEOMETOR workspace root.",
    )
    census_p.add_argument(
        "--output",
        type=Path,
        default=DEFAULT_CENSUS_JSON,
        help="Output JSON path for census snapshot.",
    )

    ct_p = sub.add_parser(
        "coffee-table",
        help="Build a facing-page spread Coffee Table Book PDF (e.g., for divine).",
    )
    ct_p.add_argument(
        "--repo",
        type=Path,
        default=Path("/home/phi/PROJECTS/geometor/divine"),
        help="Path to the source repository (default: geometor/divine).",
    )
    ct_p.add_argument(
        "--output",
        type=Path,
        default=Path("/home/phi/PROJECTS/geometor/press/editions/divine/golden_constructions_coffee_table.pdf"),
        help="Output PDF file path.",
    )
    ct_p.add_argument(
        "--limit",
        type=int,
        default=None,
        help="Optional limit on number of constructions to include (for quick previews).",
    )
    ct_p.add_argument(
        "--layout",
        choices=["spread", "phi-horz", "phi-vert"],
        default="spread",
        help="Page layout: 10x10 facing spread or 1:phi single-page horz/vert.",
    )

    cover_p = sub.add_parser(
        "coffee-table-cover",
        help="Build full-bleed hardcover wrap cover PDF for Golden Constructions.",
    )
    cover_p.add_argument(
        "--repo",
        type=Path,
        default=Path("/home/phi/PROJECTS/geometor/divine"),
        help="Path to the divine repository.",
    )
    cover_p.add_argument(
        "--output",
        type=Path,
        default=Path("/home/phi/PROJECTS/geometor/press/editions/divine/golden_constructions_wrap_cover.pdf"),
        help="Output PDF file path.",
    )
    cover_p.add_argument(
        "--spine-width",
        type=float,
        default=0.42,
        help="Spine width in inches (default: 0.42).",
    )

    cards_p = sub.add_parser(
        "collector-cards",
        help="Build a 52-card Tarot-format duplex Collector Deck PDF (The Golden Deck).",
    )
    cards_p.add_argument(
        "--repo",
        type=Path,
        default=Path("/home/phi/PROJECTS/geometor/divine"),
        help="Path to the source repository (default: geometor/divine).",
    )
    cards_p.add_argument(
        "--output",
        type=Path,
        default=Path("/home/phi/PROJECTS/geometor/press/editions/divine/the_golden_deck_52_cards.pdf"),
        help="Output PDF file path.",
    )
    cards_p.add_argument(
        "--limit",
        type=int,
        default=None,
        help="Optional limit on number of constructions to include.",
    )

    euclid_p = sub.add_parser(
        "euclid-pdf",
        help="Build a 6in x 9in Scholarly Trade Codex PDF for Euclid's Elements.",
    )
    euclid_p.add_argument(
        "--repo",
        type=Path,
        default=Path("/home/phi/PROJECTS/geometor/euclid"),
        help="Path to the euclid repository.",
    )
    euclid_p.add_argument(
        "--volume",
        default="volume_I",
        help="Volume directory (default: volume_I).",
    )
    euclid_p.add_argument(
        "--book",
        default="book_i",
        help="Book directory (default: book_i).",
    )
    euclid_p.add_argument(
        "--output",
        type=Path,
        default=Path("/home/phi/PROJECTS/geometor/press/editions/euclid/euclid_book_i_trade.pdf"),
        help="Output PDF file path.",
    )
    euclid_p.add_argument(
        "--limit",
        type=int,
        default=None,
        help="Optional limit on number of propositions.",
    )

    byrne_p = sub.add_parser(
        "byrne-pdf",
        help="Build an 8.5in x 11in Polychrome Fine-Color Quarto PDF for Byrne's Euclid.",
    )
    byrne_p.add_argument(
        "--repo",
        type=Path,
        default=Path("/home/phi/PROJECTS/geometor/byrne"),
        help="Path to the byrne repository.",
    )
    byrne_p.add_argument(
        "--output",
        type=Path,
        default=Path("/home/phi/PROJECTS/geometor/press/editions/byrne/byrne_polychrome_quarto.pdf"),
        help="Output PDF file path.",
    )
    byrne_p.add_argument(
        "--limit",
        type=int,
        default=None,
        help="Optional limit on number of propositions.",
    )

    kepler_p = sub.add_parser(
        "kepler-pdf",
        help="Build a 6in x 9in Trade Monograph PDF for Kepler's Geometric Trilogy.",
    )
    kepler_p.add_argument(
        "--repo",
        type=Path,
        default=Path("/home/phi/PROJECTS/geometor/kepler"),
        help="Path to the kepler repository.",
    )
    kepler_p.add_argument(
        "--output",
        type=Path,
        default=Path("/home/phi/PROJECTS/geometor/press/editions/kepler/kepler_trilogy_trade.pdf"),
        help="Output PDF file path.",
    )
    kepler_p.add_argument(
        "--limit",
        type=int,
        default=None,
        help="Optional limit on number of sections.",
    )

    return parser


def run_cli(argv: Sequence[str] | None = None) -> int:
    """Execute the ``press`` CLI and return a POSIX exit status.

    Args:
        argv: Optional command-line argument sequence; defaults to ``sys.argv[1:]``.

    Returns:
        Zero on clean completion.
    """
    parser = build_parser()
    args = parser.parse_args(argv)
    command = args.command or "summary"

    if command == "census":
        records = scan_workspace(args.workspace)
        write_census_json(records, args.output)
        print(f"Scanned {len(records)} repositories -> {args.output}")
        return 0

    if command == "market":
        audit = load_market()
        if args.summary or not any(
            (args.wave, args.cluster, args.availability, args.copyright)
        ):
            _print_market_summary(audit)
        else:
            _print_market_entries(
                audit,
                wave=args.wave,
                cluster=args.cluster,
                availability=args.availability,
                copyright_status=args.copyright,
            )
        return 0

    if command == "vendors":
        prod_catalog = load_production()
        if args.summary or not any(
            (
                args.category,
                args.track,
                args.region,
                args.white_on_black,
                args.foil,
                args.shopify,
            )
        ):
            _print_production_summary(prod_catalog)
        else:
            _print_vendors(
                prod_catalog,
                category=args.category,
                track=args.track,
                region=args.region,
                white_on_black=args.white_on_black,
                metallic_foil=args.foil,
                shopify_native=args.shopify,
            )
        return 0

    if command == "calibrate":
        style = CalibrationStyle(
            serif_font=args.serif_font or DEFAULT_CALIBRATION_STYLE.serif_font,
            sans_font=args.sans_font or DEFAULT_CALIBRATION_STYLE.sans_font,
            mono_font=args.mono_font or DEFAULT_CALIBRATION_STYLE.mono_font,
            gold_accent=args.gold_accent or DEFAULT_CALIBRATION_STYLE.gold_accent,
        )
        files = build_all_calibration_kits(
            args.output_dir,
            kit=args.kit,
            prodigi_dpi=args.prodigi_dpi,
            style=style,
        )
        for f in files:
            print(f"Calibration artifact created -> {f}")
        return 0

    if command == "coffee-table":
        from .coffee_table import build_divine_coffee_table_pdf, build_divine_phi_page_pdf

        if args.layout == "spread":
            out = build_divine_coffee_table_pdf(args.repo, args.output, limit=args.limit)
        else:
            orient = "horz" if args.layout == "phi-horz" else "vert"
            out = build_divine_phi_page_pdf(
                args.repo, args.output, orientation=orient, limit=args.limit
            )
        print(f"Coffee Table Book PDF created -> {out}")
        return 0

    if command == "coffee-table-cover":
        from .coffee_table import build_divine_cover_pdf

        out = build_divine_cover_pdf(args.repo, args.output, spine_width_in=args.spine_width)
        print(f"Wrap Cover PDF created -> {out}")
        return 0

    if command == "collector-cards":
        from .collector_cards import build_golden_deck_pdf

        out = build_golden_deck_pdf(args.repo, args.output, limit=args.limit)
        print(f"Collector Deck PDF created -> {out}")
        return 0

    if command == "euclid-pdf":
        from .euclid_print import build_euclid_trade_pdf

        out = build_euclid_trade_pdf(
            args.repo,
            args.output,
            volume=args.volume,
            book=args.book,
            limit=args.limit,
        )
        print(f"Euclid Trade PDF created -> {out}")
        return 0

    if command == "byrne-pdf":
        from .byrne_print import build_byrne_quarto_pdf

        out = build_byrne_quarto_pdf(args.repo, args.output, limit=args.limit)
        print(f"Byrne Quarto PDF created -> {out}")
        return 0

    if command == "kepler-pdf":
        from .kepler_print import build_kepler_trilogy_pdf

        out = build_kepler_trilogy_pdf(args.repo, args.output, limit=args.limit)
        print(f"Kepler Trade PDF created -> {out}")
        return 0

    catalog = load_shelf()
    if command == "summary":
        _print_summary(catalog)
    elif command == "shelf":
        _print_shelf(catalog, stage=args.stage, series=args.series)
    elif command == "products":
        _print_products(catalog, kind=args.kind)
    return 0


def main() -> None:
    """Console script entry point."""
    raise SystemExit(run_cli())
