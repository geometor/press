=========
Changelog
=========

0.2.0 (2026-12-05)
------------------

- **added**: Commercial Market Availability & Rights Audit across **49 gathered repositories (56 distinct works)** in ``resources/market.yaml`` / ``resources/market.json``, typed loader :mod:`geometor.press.market` (``load_market()``, ``sync_market_json()``), ``press market`` CLI subcommand, published audit page ``docsrc/market/index.rst``, and chronicle log ``docsrc/log/26.339-market-availability-audit.rst`` (identifying **18 Wave 1 global-PD launch flagships**, **16 never-in-complete-English titles**, and **13 translation-hygiene & copyright guardrails**).
- **added**: Two-Track Sovereign Production & Vendor Catalog in ``resources/production.yaml`` / ``resources/production.json`` (**28 verified Track 1 POD & Track 2 Fine Print House / Oregon & PNW vendors**, 7 archival paper specs, 6 prepress physics laws, and 4 calibration kits), typed loader :mod:`geometor.press.production`, ``press vendors`` CLI subcommand, published handbook ``docsrc/production/index.rst``, and chronicle log ``docsrc/log/26.339-two-track-production-and-calibration.rst``.
- **added**: Modular **4-Kit Print Calibration Suite** generator (:mod:`geometor.press.calibration` & ``press calibrate`` CLI with configurable ``CalibrationStyle`` font/palette overrides) producing 8 press-ready files in ``editions/calibration/`` (Kit 1 16pp Book Interior, Kit 2 Cover + 100% K Foil Mask, Kit 3 Tarot & 5"×7" Black-Stock White/Foil Cards + Separation Masks, and Kit 4 18"×24" Poster + pixel-verified 300 DPI 3-channel Prodigi ``ART-FOIL`` PNG).
- **changed**: Streamlined public Editions & Formats showcase in ``docsrc/manifest/index.rst`` and moved the internal stage readiness ledger into ``ROADMAP.md``; mirrored ``market.{yaml,json}`` and ``production.{yaml,json}`` into ``docsrc/_static/`` via ``docsrc/conf.py``.

0.1.2 (2026-12-04)
------------------

- **Right Margin Rail Editorial Standard & Chronicle Log**: Added Section 6 to ``docsrc/standards/index.rst`` codifying canonical loci (``:locus:`` & auto-promoted Bekker/Stephanus/Aquinas/Purple Numbers), marginal Euclid justifications (``:just:``, ``.. assertion::``, ``.. subclause::``), and first-class marginalia (``:margin:`` / ``.. margin::``) across GEOMETOR Press codices, and logged the ``publish v0.13.0`` rollout and Kepler/Ceva pilots in ``docsrc/log/26.338-right-margin-rail.rst``.

0.1.1 (2026-11-15)
------------------

- Ensure canonical GEOMETOR ``logo.png`` and ``favicon.ico`` brand assets are provisioned in ``docsrc/_static/`` and rendered in site headers and browser tabs.

0.1.0 (2026-11-13)
------------------

- Initialized ``geometor-press`` as the dedicated repository for **GEOMETOR Press** brand architecture, shelf curation, parametric design systems, and multi-format product lines.
- Authored ``resources/shelf.yaml`` and ``resources/shelf.json`` cataloging **48 repositories**, **44+ distinct book works**, **5 mineral-pigment Spine Series**, and derived collector card decks, greeting cards, broadside posters, and interactive apps.
- Added ``resources/census.json`` capturing empirical RST, archival folio, SVG, and Python module counts across the GEOMETOR workspace.
- Built zero-CDN standalone interactive workbenches in ``demos/`` (``cover_studio.html`` and ``cards_posters_studio.html``) with live SVG export and dark/light theme switching.
- Archived 12 high-resolution concept plates in ``docsrc/_static/lookbook/`` spanning Round 1 Aldine/Nocturnal covers, Round 2 alternate cover philosophies (Styles A–D), 5-series clothbound spines, collector card decks, greeting folios, and ``24" × 36"`` museum broadsides.
- Implemented Python 3.13 package ``geometor.press`` (``shelf``, ``census``, ``cli``) and compiled the Sphinx documentation codex via ``photon-platform/publish``.
