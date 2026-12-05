<a href="https://geometor.github.io/press/"><img src="docsrc/_static/logo.png" alt="GEOMETOR • press Medallion" align="right" width="150"></a>

# GEOMETOR • press

**Visit the Online Archive:** https://geometor.github.io/press/

<p align="center">
  <a href="https://geometor.github.io/press/"><img src="docsrc/_static/lookbook/shelf-5-series-lineup.jpg" alt="GEOMETOR • press featured geometric construction"></a>
</p>

**GEOMETOR Press • Master shelf manifest, typographic system & collector editions**

## Mission

`geometor/press` is part of the interconnected [GEOMETOR](https://geometor.com) semantic digital archive. It serves as the editorial, typographic, and physical artifact headquarters of the GEOMETOR initiative—organizing the complete corpus of book codices, mathematical catalogs, parametric vector diagrams, and archival folios into a unified five-spine series of fine print editions, EPUB 3.3 codices, collector card decks, and museum broadsides.

## Capabilities & Interactive Docs

- [GEOMETOR Press](https://geometor.github.io/press/) — Central publishing house, master shelf manifest, and imprint identity.
- [Brand & Spine Series System](https://geometor.github.io/press/brand/) — The Five Mineral Spine Series, *Vesica-to-* $\phi$ colophon, and Aldine page canons.
- [Shelf Readiness Manifest](https://geometor.github.io/press/manifest/) — Comprehensive multi-format product matrix across books, e-books, card decks, and broadsides.
- [Commercial Market Availability & Rights Audit](https://geometor.github.io/press/market/) — 2026 print competition, Wave 1–4 launch prioritization, and US/EU copyright guardrails across 49 gathered repositories.
- [Two-Track Production & Print Calibration](https://geometor.github.io/press/production/) — Track 1 POD vs. Track 2 Fine Print House & PNW vendor catalog, white-on-black/foil prepress laws, and the 4-Kit Print Calibration Suite.
- [Visual Lookbook Plates](https://geometor.github.io/press/lookbook/) — High-resolution concept plates for clothbound covers, foiled spine shelves, and tactile objects.
- [Interactive Parametric Studios](https://geometor.github.io/press/studios/) — Live browser workbenches for parametric SVG cover generation and 3D collector cards with SVG export.

## Repository Contents

- `docsrc/` — RST technical documentation, brand guides, market audit, production handbook, and lookbook compiled by [PHOTON publish](https://github.com/photon-platform/publish).
- `resources/` — Canonical machine-readable manifests (`shelf`, `market`, `production`, `portraits`) and workspace census.
- `editions/calibration/` — Regenerable 4-Kit Print Calibration Suite (Books, Cover/Foil, Black-Stock White/Foil Cards, Poster & 300 DPI Prodigi `ART-FOIL` PNG).
- `src/geometor/press/` — Python CLI (`summary`, `shelf`, `products`, `market`, `vendors`, `calibrate`, `census`), typed manifest models, and PDF/PNG print generators.

## Local Build & Verification

```bash
publish build
uv run --no-sync pytest
```
## Part of the GEOMETOR Knowledge Archive

Explore all **74 Book Codices** and **11 Mathematical Catalogs** at https://geometor.com/books/.
