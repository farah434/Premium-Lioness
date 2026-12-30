# Premium Lioness: handoff (30 Dec 2026)

## Fixed rules
- Work in Blender 5.0.x. Never overwrite source files. Separate from Game-Ready and Low-Poly products.
- Read files from this public repo: download https://codeload.github.com/farah434/Premium-Lioness/zip/refs/heads/main
  (setting "Include Git LFS objects in archives" is on). Owner pushes deliverables with PowerShell.

## Latest checkpoint
`Lioness_Premium/v4/Lioness_Premium_v4_stage1.blend` (textures in `Lioness_Premium/Textures/`).
Base: `Lioness_Premium/Project/Lioness_Premium.blend` inside `Lioness_Premium_v3.zip`.

## Done in v4 stage 1
New base-colour texture (facial markings, muzzle/chin, whisker spots, lip line, ear backs, faint belly/leg spots),
new iris texture, matte dark eyelid material. Script: `v4/41_face_markings_v4.py`.

## Verified against v3 (both opened in 5.0.1)
85 bones and rest pose, 17 actions' keyframes, mesh coordinates, weights, hair strand counts: identical.

## Open problems, in order
1. Eyelid shells read as detached plates; iris reads very bright.
2. Nose is a small lumpy dark shape; mouth line weak.
3. Jaw opening beyond about 12 degrees tears the mesh (from v3 validation report; not retested).
4. Fur is bound to the rest pose only and does not follow animation; not in FBX/GLB.
5. Body anatomy, paw pads, deformation in crouch poses.
6. FBX/GLB still hold the v3 textures: re-export after visual work.

## Before selling
The v3 README says the licence of the originally supplied model is unknown (Sketchfab/Rodin strings in the file).
v3 was saved in Blender 5.3; anything 5.0 cannot read is absent from v4 files.
