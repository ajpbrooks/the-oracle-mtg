# Pre-rebuild diagnostic scripts — archived 2026-05-08

These scripts referenced anchor data from before the 2026-05-08 rebuild.

- `_diag_pool5.py` — was investigating Pool 5's "low synergy density," which turned out to be caused by a JSON mislabel (Pool_5 was labeled UR Prismari Opus but the underlying card data was actually BW Silverquill). The investigation has been retracted. Post-rebuild, Pool_5 is now genuinely UR Prismari Opus, so this script's selector logic is no longer semantically correct.
- `_build_anchor_pools.py` — superseded by `_rebuild_anchors_2026_05_08.py`. Kept for reference of the prior matching/normalization logic.

Do not run these against the post-rebuild data. They will produce nonsense results.
