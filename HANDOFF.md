# Premium Lioness: handoff after V4 Stage 3 (30 Dec 2026)

## Fixed rules
- Work in Blender 5.0.x. Never overwrite source files. Separate from the Game-Ready and Low-Poly products.
- Read files from this public repo: https://codeload.github.com/farah434/Premium-Lioness/zip/refs/heads/main
  ("Include Git LFS objects in archives" is on). The owner pushes deliverables with PowerShell.

## Latest model
`Lioness_Premium/v4/Lioness_Premium_v4_stage3.blend`, textures in `Lioness_Premium/Textures/`.

## Stage 3
Details, measurements and defects: `Lioness_Premium/v4/reports/Stage3_Report.md`.
Rebuild from Stage 2: `python 51_stage3_build.py -- <Lioness_Premium dir>` (needs `v2/eye_params.json`).
This overwrites the Stage 3 file, so keep a copy first.
Renders: `52_stage3_render.py`, `54_stage3_actions.py`. Checks: `53_stage3_validate.py`.

## Next steps (Stage 4 not started)
Do not start without the owner's request. Open items: eye fur and corner, lip line, lower jaw and lip,
FBX/GLB re-export, body anatomy, licence of the base model.
