:site_title: GEOMETOR Press

.. container:: author-overline

   semantic digital archive • publishing engine

==============
GEOMETOR Press
==============

.. image:: _static/medallion.svg
   :alt: GEOMETOR Press Medallion
   :class: repo-medallion-hero

**GEOMETOR Press** is the editorial, typographic, and artifact-design headquarters of the GEOMETOR archive. It organizes the workspace's scholarly codices, mathematical catalogs, archival folios, and calibrated vector plates into a unified five-spine publishing house—spanning clothbound print quartos, EPUB 3.3 editions, collector card decks, foil stationery, museum broadsides, and compass-and-straightedge author portraits.

Editions, Studios & Collections
-------------------------------

.. card:: brand/index
   :layout: hero
   :highlights: Visual Concept Lookbook <lookbook/index>, Master Shelf Census <manifest/index>

.. card:: studios/index
   :layout: hero
   :highlights: Codex & SVG Standards <standards/index>

.. card:: portraits/index
   :layout: hero

Key Features
------------

.. container:: home-feature-grid

   .. container:: home-feature-card

      **66-Repository Readiness Census**

      Track every GEOMETOR codex and catalog in ``resources/shelf.yaml`` across print quartos, EPUB 3.3 editions, collector decks, and broadsides.

   .. container:: home-feature-card

      **Live Parametric SVG Studios**

      Adjust Aldine page ratios, mineral spine pigments, and geometric motifs directly in the browser and export strict XML vector masters.

   .. container:: home-feature-card

      **Unified Codex & SVG Standards**

      Shared specifications for ``.euclid-graphic`` diagrams, theme-adaptive dark/light CSS, ``:layout: book`` navigation, and ``clerk`` scaffolding.

Reference & Project
-------------------

.. container:: home-columns

   .. container:: home-col

      .. rubric:: Publishing & Standards

      * :doc:`Brand & Print Strategy <brand/index>` — Imprint architecture, mineral series, and fulfillment tiers
      * :doc:`Codex & SVG Standards <standards/index>` — Canonical engineering checklist for XML-strict SVGs and Book Codices
      * :doc:`Shelf Readiness Manifest <manifest/index>` — Full multi-format census across 66 repositories

   .. container:: home-col

      .. rubric:: Chronicle & Code

      * :doc:`Chronicle Log <log/index>` — Press studio milestones, lookbook studies, and census updates
      * :doc:`Changelog <changelog>` — Release history for ``geometor.press``
      * :doc:`Python API Reference <modules/index>` — Typed shelf models, CLI tools, and workspace census scanners

.. toctree::
   :hidden:
   :maxdepth: 2

   brand/index
   standards/index
   manifest/index
   lookbook/index
   portraits/index
   studios/index
   changelog
   log/index
   modules/index
