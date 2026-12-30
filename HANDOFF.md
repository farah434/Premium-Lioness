# Premium Lioness: handoff after V4 Stage 2 (30 Dec 2026)

## Fixed rules
- Work in Blender 5.0.x. Never overwrite source files. Separate from the Game-Ready and Low-Poly products.
- Read files from this public repo: https://codeload.github.com/farah434/Premium-Lioness/zip/refs/heads/main
  ("Include Git LFS objects in archives" is on). The owner pushes deliverables with PowerShell.

## Latest model
`Lioness_Premium/v4/Lioness_Premium_v4_stage2.blend`, textures in `Lioness_Premium/Textures/`.

## Stage 1 (textures and materials)
Facial markings, muzzle/chin colour, whisker spots, lip line, ear backs, faint belly/leg spots, new iris.
The separate Stage 1 .blend is not included: Stage 2 supersedes it and reuses its texture file names.

## Stage 2 (geometry)
- Eyelids formed from the face skin, weighted to the existing eyelid bones; old shells replaced by thin lid margins.
- About 11,000 new short fur strands per eye. Flatter cornea, deeper amber iris.
- New nose mesh with nostrils; whisker pads, nose bridge, cheeks, jaw, chin, brow, forehead reshaped.
- Body mesh 31,907 to 41,007 vertices.

## Checks performed (Blender 5.0.1, Stage 2 compared with Stage 1)
- 85 bones, rest pose, 17 actions and keyframes: identical.
- Body: 0 non-manifold edges, 0 unweighted vertices, maximum 4 influences.
- Head-region edge stretch (16 frames per action, edges beyond 1.5x or below 0.5x): similar or lower, except
  Lioness_Sitting_Idle 0.00% to 0.74% (probably the blink; not confirmed). Lioness_Grooming stays about 2.6%.
- Not checked: visual playback of the actions, wide jaw opening, FBX/GLB export.

## Remaining defects
1. Closed eyelids look smooth and hairless; the two lid margins bunch and cross.
2. Smooth stretched patch at the outer corner of the eye.
3. Dark ring around the eyes is heavy.
4. Nose leather is flat, with little surface detail.
5. Lips had no dedicated modelling; whisker follicle placement not improved.
6. v3 report: jaw opening beyond about 12 degrees tears the mesh.
7. Fur is bound to the rest pose and does not follow animation; it is not in FBX/GLB.
8. FBX/GLB exports are still v3.

## Next steps (Stage 3 not started)
Fix defects 1 to 3, then lips and jaw, body anatomy, fur that follows the rig, re-export.

## Rebuilding
Extract Lioness_Premium_v3.zip, add the v4 scripts, then run 41, 42, 43 in that order, each with
`-- <Lioness_Premium folder>`. render.py, blink.py and check.py are the render and test helpers.

## Before selling
The v3 README says the licence of the originally supplied model is unknown (Sketchfab/Rodin strings).
The repository is public. v3 was saved in Blender 5.3; anything 5.0 cannot read is absent from v4.
