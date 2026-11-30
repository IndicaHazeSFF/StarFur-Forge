# Murr art and rig workbench

Open [the offline preview](Preview/murr-preview.html) as a local file. Pick a PNG from `Review/`; the page needs no API key, server, or game engine.

| Location | Purpose |
| --- | --- |
| `Murr_S_Idle.png` | Existing pinned stock sprite. Do not replace, rename or repurpose it as authoring art. |
| `Preview/murr-preview.html` | Local canvas, background and scale controls, foot guide and matched hair overlays. |
| `Review/murr-fur-rig-base-v1.png` | Roger-approved likeness/reference, with hair baked in. Immutable reference, not a live sprite. |
| `Review/murr-clean-head-v1-draft.png` | Built-in imagegen clean-head fit study. Same dimensions as the base, not pixel-registered production art. |

Future exports belong under versioned `Rig/` subfolders once a clean body/head and registered layers exist. Use names that show the view, pose and role (e.g. `murr-front-three-quarter-hair-ponytail-v1.png`). Don't mix draft PNGs into a production export or treat a manifest or folder as permission to serve it.

The [living workflow](../../murr.workflow.md) holds provenance, motion requirements and acceptance notes. The repo's [preview regression](../../tests/test_murr_preview.cjs) stays under `tests/`. The old `presentation/murr-preview.html` is only a pointer here.
