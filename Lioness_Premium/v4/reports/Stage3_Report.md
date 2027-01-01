# Lioness Premium v4 - Stage 3 validation report (30 Dec 2026)

Tested with Blender 5.0.1's Python module (bpy) on Linux, rendered with Cycles. Not tested in the desktop app.
Raw numbers: `stage3_validation.json`. Renders: `../renders/`.

## Changes (from the Stage 2 checkpoint, which is untouched)
- Mouth: cut open along the lip line; new upper and lower lip rolls, palate, mouth floor and back wall.
- Removed: folded geometry hidden inside the muzzle, some lip-area faces, and detached pieces.
- Jaw weights rebuilt; six chin whiskers moved from the Head to the Jaw bone.
- Eyelids: weights solved so the margins meet at the test pose; lower margin thinner; new fur around the eyes.
- Outer eye corner relaxed; lighter eye rings (new texture `Lioness_Body_BaseColor_v4s3.png`).
- Nose leather relief and roughness variation; whisker follicle bumps, lip and chin shaping.
- Fur: Deform Curves on Surface modifier on body fur and tail tuft. 21,707 strands without usable skin removed;
  new strands added around the eyes. Final body fur: 452,823 strands.

## Rig and mesh
- 85 bones and 17 actions; rest pose and keyframes identical to Stage 2.
- 46,184 vertices (Stage 2: 41,007). No unweighted vertices, weights normalised, maximum 4 influences.
- Open (boundary) edges: 739 (Stage 2: 0). Other non-manifold edges: 1 (Stage 2: 0).
  The mouth parts are separate shells, so the body is no longer watertight.

## Deformation
Head edges stretched beyond 1.5x or below 0.5x (mouth lip/interior faces excluded), Stage 2 -> Stage 3:
| Test | Stage 2 | Stage 3 |
|---|---|---|
| Jaw 10 / 20 / 30 degrees | 1.83 / 2.61 / 3.06% | 0.40 / 0.61 / 0.74% |
| Full blink (34 / -18 degrees) | 2.55% | 3.01% (worse) |
| Grooming | 2.56% | 0.72% |
| Sitting_Idle | 2.45% | 2.91% (worse) |
| Idle_Standing | 0.74% | 0.89% (worse) |

Other actions: 0.15% or less in Stage 3. Each action was sampled at up to 9 frames.

## Fur following
Distance from sampled strand roots to the posed skin, 99th percentile: up to about 1,000 mm in Stage 2,
3.2 to 3.3 mm in every action in Stage 3 (largest sampled 6.0 mm). One strand in 60 was sampled.

## Animation scope
- There is no Roar action. Actions open the jaw at most 5.9 degrees and only partly close the eyelids;
  wide jaw and full blink were tested as manual poses.
- One frame per action was rendered and reviewed. Full playback was not reviewed.

## Remaining defects (not premium-ready)
1. Closed upper eyelid has a pointed fur tuft; fur around the eyes looks long and radial.
2. Smooth wedge still visible at the outer eye corner.
3. Lip line has a small break near the middle and can look like a dark tube.
4. Open lower jaw looks flat and tray-like, the lower lip is thin, and small fragments remain inside the mouth.
5. Lower lip is a separate piece from the chin skin.
6. Whisker positions essentially unchanged.
7. FBX/GLB are still v3; they do not contain these changes or the fur modifier.
8. Body anatomy was outside this stage.
9. The licence of the supplied base model is unknown; resolve this before selling.
