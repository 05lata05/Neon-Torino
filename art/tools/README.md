# Blender tools

Reproducible generators and checks for the art track. They run inside Blender, not with the system Python.

## A0 calibration arrow

Tested with **Blender 5.3.0** on Windows. From the repository root, with Blender 4.2+ on PATH:

```bash
blender --background --factory-startup --python art/tools/build_calibration_arrow.py
blender --background --factory-startup --python art/tools/validate_calibration_arrow.py
```

If `blender` is not on PATH, use the full executable path. The first command:

- builds the 1 × 1 × 2 m `SM_Calibration_Arrow` at real scale, with the pivot at base centre;
- marks Blender front (`-Y`) with F and right (`+X`) with R, and puts an arrow on top;
- generates the three 16 × 16 px solid BaseColor textures used by `unreal/scripts/import_art.py`;
- saves `art/source/SM_Calibration_Arrow.blend`;
- exports `art/exports/Test/SM_Calibration_Arrow.fbx` with the **Neon Torino** preset;
- writes `art/renders/Test/SM_Calibration_Arrow.png` and the measurements in `art/qa/Test/`;
- installs the operator preset in Blender's user presets and keeps a reproducible copy in `export_presets/`.

The second command imports the FBX into an empty scene and checks dimensions, ground alignment, material names,
and the arrow direction. These checks do **not** replace the A0 import and visual check in Unreal Engine.

The calibration colours, typography and bevel are invented test graphics, not real-world Turin references.
