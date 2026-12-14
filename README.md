# Haiko89 Symmetric Adult Baboon Brain Template

## Overview

`tpl-Haiko89Sym` is the symmetric adult olive baboon (*Papio anubis*) MRI brain
template and tissue probability atlas built from **89 individual baboons** at the
Station de Primatologie CNRS and Centre IRM-INT (Love et al., 2016), redistributed
under `CC0-1.0` alongside the BaBa21 longitudinal baboon dataset in OpenNeuro
`ds005424` v1.0.1 (`https://doi.org/10.18112/openneuro.ds005424.v1.0.1`).

## Coordinate Grid and Contents

All volumes share an identical 0.6 mm isotropic RAS+ grid:
`shape = [180, 180, 180]`, `zooms = [0.6, 0.6, 0.6]` mm, `origin = [-54.0, -64.8, -54.6]` mm.

- `tpl-Haiko89Sym_res-1_T1w.nii.gz`: Symmetric adult T1-weighted average template
  (stored as scaled `int16`, preserving exact `0.0` background; relative error `<= 7.7e-6`).
- `tpl-Haiko89Sym_res-1_desc-brain_mask.nii.gz`: Binary brain mask (`uint8`, unscaled;
  upstream `desc-symmetric_label-BM_probseg.nii.gz` contains strictly `{0.0, 1.0}`).
- `tpl-Haiko89Sym_res-1_label-{CSF,GM,WM}_probseg.nii.gz`: Continuous `[0, 1]` `float32`
  tissue probability maps for cerebrospinal fluid, gray matter, and white matter.

Note: Upstream OpenNeuro `ds005424` also includes an asymmetric variant
(`sub-Haiko89_ses-Adult_desc-asymmetric_*`) and the 4-session developing baboon
template `BaBa21` (staged separately as `tpl-BaBa21Sym`).

## License and Citation

Released into the public domain under Creative Commons Zero v1.0 Universal (`CC0-1.0`)
in OpenNeuro `ds005424` v1.0.1.

Please cite:

- Love SA, Marié D, Roth M, Lacoste R, Nazarian B, Bertello A, Coulon O, Anton JL,
  Meguerditchian A (2016). *The average baboon brain: MRI templates and tissue
  probability maps from 89 individuals.* NeuroImage, 132:526-533.
  https://doi.org/10.1016/j.neuroimage.2016.03.018
- Le Troter A, Meunier D, Bryant K, Sein J, Bouziane S, Meguerditchian A (2025).
  *BaBa21.* OpenNeuro Dataset. https://doi.org/10.18112/openneuro.ds005424.v1.0.1
