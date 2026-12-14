#!/usr/bin/env python3
"""Curate tpl-Haiko89Sym (Haiko89 Adult Baboon Symmetric Template) for TemplateFlow 2.0.

Downloads or reads cached official Haiko89 adult symmetric baboon template and
brain/CSF/GM/WM maps from OpenNeuro ds005424 v1.0.1 (CC0-1.0,
https://doi.org/10.18112/openneuro.ds005424.v1.0.1; originally published in
Love et al., 2016, https://doi.org/10.1016/j.neuroimage.2016.03.018), verifies
SHA-256 checksums, stores T1w as scaled int16 (exact 0.0 preserved), stores
the binary brain mask as unscaled uint8, keeps CSF/GM/WM probsegs as float32
in [0, 1], and writes TemplateFlow 2.0 metadata, sidecars, LICENSE, README.md,
and CHANGES.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import tempfile
import urllib.request
from pathlib import Path

import nibabel as nib
import numpy as np

S3_BASE = "https://s3.amazonaws.com/openneuro.org/ds005424"
CC0_10_URL = "https://creativecommons.org/publicdomain/zero/1.0/legalcode.txt"

SOURCE_FILES = {
    "T1w": (
        "derivatives/template/sub-Haiko89/ses-Adult/anat/sub-Haiko89_ses-Adult_desc-symmetric_T1w.nii.gz",
        "7c319562f9d48627a2aa76d0bb02ce4f5d6fccc6f7bee51b771b80786d57d581",
    ),
    "brain_mask": (
        "derivatives/atlas/sub-Haiko89/ses-Adult/anat/sub-Haiko89_ses-Adult_desc-symmetric_label-BM_probseg.nii.gz",
        "2ebb55b4ff8d9e2a4b7a4beafb80c1c9fd2c2a2393777fb48916652e8fc8c1a4",
    ),
    "CSF_probseg": (
        "derivatives/atlas/sub-Haiko89/ses-Adult/anat/sub-Haiko89_ses-Adult_desc-symmetric_label-CSF_probseg.nii.gz",
        "bbf20c7941ff6f47c22fef3ea0ad73107897b0b5ae359e18ae34e83a26d0396f",
    ),
    "GM_probseg": (
        "derivatives/atlas/sub-Haiko89/ses-Adult/anat/sub-Haiko89_ses-Adult_desc-symmetric_label-GM_probseg.nii.gz",
        "d435c1755efb2f62ec3b783ba81fe002b38a6f65bf61525546e61c93b4fbfb17",
    ),
    "WM_probseg": (
        "derivatives/atlas/sub-Haiko89/ses-Adult/anat/sub-Haiko89_ses-Adult_desc-symmetric_label-WM_probseg.nii.gz",
        "6f2242e962a3888c2d961703f4f51acd73ad291db3c03b103b4e6d067f057409",
    ),
}

README_TEXT = """# Haiko89 Symmetric Adult Baboon Brain Template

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
"""

CHANGES_TEXT = """1.0.0 2026-12-14
  - Initial TemplateFlow 2.0.0 curation of the Haiko89 symmetric adult baboon template
    (0.6 mm isotropic) from OpenNeuro ds005424 v1.0.1 (CC0-1.0).
  - Stored T1w as scaled int16 (exact 0.0 preserved), binary brain mask as unscaled
    uint8, and CSF/GM/WM tissue probability maps as float32 in [0, 1].
  - Added BIDS 1.11 / TemplateFlow 2.0.0 metadata, sidecars, LICENSE, and README.md.
"""


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def dump_json(obj: dict) -> str:
    return json.dumps(obj, indent=2) + "\n"


def fetch_file(rel_path: str, cache_dir: Path) -> Path:
    local = cache_dir / rel_path
    if local.exists() and local.stat().st_size > 1000:
        return local
    local.parent.mkdir(parents=True, exist_ok=True)
    url = f"{S3_BASE}/{rel_path}"
    print(f"Downloading {url} ...")
    tmp = local.with_suffix(local.suffix + ".part")
    urllib.request.urlretrieve(url, tmp)
    os.replace(tmp, local)
    return local


def load_license_body(license_text_path: Path | None) -> str:
    if license_text_path is not None and license_text_path.exists():
        return license_text_path.read_text(encoding="utf-8").strip()
    with urllib.request.urlopen(CC0_10_URL, timeout=30) as resp:
        return resp.read().decode("utf-8").strip()


def curate(out_dir: Path, cache_dir: Path, license_text_path: Path | None) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    verified: dict[str, tuple[Path, str, str]] = {}
    for key, (rel, expected_sha) in SOURCE_FILES.items():
        local = fetch_file(rel, cache_dir)
        actual_sha = sha256_file(local)
        if actual_sha != expected_sha:
            raise RuntimeError(
                f"SHA-256 mismatch for {rel}: expected {expected_sha}, got {actual_sha}"
            )
        verified[key] = (local, rel, expected_sha)

    # T1w as scaled int16
    t1_path, t1_rel, t1_sha = verified["T1w"]
    t1_img = nib.load(t1_path)
    t1_arr = np.asanyarray(t1_img.dataobj, dtype=np.float32)
    affine = t1_img.affine.copy()
    if "".join(nib.aff2axcodes(affine)) != "RAS":
        raise RuntimeError(f"Expected RAS orientation, got {nib.aff2axcodes(affine)}")

    t1_hdr = t1_img.header.copy()
    t1_hdr.set_data_dtype(np.int16)
    t1_hdr.set_slope_inter(np.nan, np.nan)
    t1_hdr.set_xyzt_units(xyz="mm", t="sec")
    t1_out = nib.Nifti1Image(t1_arr, affine, t1_hdr)
    t1_out.header.set_sform(affine, 2)
    t1_out.header.set_qform(affine, 2)
    t1_dst = out_dir / "tpl-Haiko89Sym_res-1_T1w.nii.gz"
    t1_out.to_filename(t1_dst)

    reloaded = nib.load(t1_dst)
    rdata = np.asanyarray(reloaded.dataobj, dtype=np.float32)
    if np.any(t1_arr == 0.0) and not np.all(rdata[t1_arr == 0.0] == 0.0):
        raise RuntimeError("Zero background shifted on Haiko89 T1w")

    (out_dir / "tpl-Haiko89Sym_res-1_T1w.json").write_text(
        dump_json(
            {
                "Description": (
                    "Haiko89 symmetric adult olive baboon (Papio anubis) T1-weighted MRI "
                    "template averaged from 89 individuals (0.6 mm isotropic)."
                ),
                "SourceFile": t1_rel,
                "SourceURL": f"{S3_BASE}/{t1_rel}",
                "SourceSHA256": t1_sha,
                "SkullStripped": False,
            }
        ),
        encoding="utf-8",
    )

    # Binary brain mask (uint8, unscaled)
    bm_path, bm_rel, bm_sha = verified["brain_mask"]
    bm_img = nib.load(bm_path)
    bm_raw = np.asanyarray(bm_img.dataobj)
    uniq = set(np.unique(bm_raw).tolist())
    if not uniq.issubset({0.0, 1.0}):
        raise RuntimeError(f"Expected binary Haiko89 brain mask, got unique values {uniq}")
    bm_hdr = bm_img.header.copy()
    bm_hdr.set_data_dtype(np.uint8)
    bm_hdr.set_slope_inter(np.nan, np.nan)
    bm_hdr.set_xyzt_units(xyz="mm", t="sec")
    bm_out = nib.Nifti1Image(bm_raw.astype(np.uint8), affine, bm_hdr)
    bm_out.header.set_sform(affine, 2)
    bm_out.header.set_qform(affine, 2)
    bm_out.to_filename(out_dir / "tpl-Haiko89Sym_res-1_desc-brain_mask.nii.gz")
    (out_dir / "tpl-Haiko89Sym_res-1_desc-brain_mask.json").write_text(
        dump_json(
            {
                "Description": (
                    "Binary brain mask of the Haiko89 symmetric adult baboon template "
                    "(unscaled uint8, converted from upstream float32 {0, 1} volume)."
                ),
                "SourceFile": bm_rel,
                "SourceURL": f"{S3_BASE}/{bm_rel}",
                "SourceSHA256": bm_sha,
            }
        ),
        encoding="utf-8",
    )

    # Tissue probsegs
    for tissue in ("CSF", "GM", "WM"):
        p_path, p_rel, p_sha = verified[f"{tissue}_probseg"]
        p_img = nib.load(p_path)
        p_arr = np.clip(np.asanyarray(p_img.dataobj, dtype=np.float32), 0.0, 1.0)
        p_hdr = p_img.header.copy()
        p_hdr.set_data_dtype(np.float32)
        p_hdr.set_slope_inter(np.nan, np.nan)
        p_hdr.set_xyzt_units(xyz="mm", t="sec")
        p_out = nib.Nifti1Image(p_arr, affine, p_hdr)
        p_out.header.set_sform(affine, 2)
        p_out.header.set_qform(affine, 2)
        p_out.to_filename(out_dir / f"tpl-Haiko89Sym_res-1_label-{tissue}_probseg.nii.gz")
        (out_dir / f"tpl-Haiko89Sym_res-1_label-{tissue}_probseg.json").write_text(
            dump_json(
                {
                    "Description": (
                        f"Haiko89 symmetric adult baboon {tissue} tissue probability map "
                        "(0.6 mm isotropic, values in [0, 1])."
                    ),
                    "SourceFile": p_rel,
                    "SourceURL": f"{S3_BASE}/{p_rel}",
                    "SourceSHA256": p_sha,
                }
            ),
            encoding="utf-8",
        )

    grid = {
        "zooms": [round(float(z), 6) for z in reloaded.header.get_zooms()[:3]],
        "shape": [int(n) for n in reloaded.shape[:3]],
        "origin": [round(float(o), 6) for o in reloaded.affine[:3, 3]],
    }

    template_desc = {
        "Identifier": "Haiko89Sym",
        "Name": "Haiko89 Symmetric Adult Baboon Brain Template",
        "Description": (
            "Symmetric 0.6 mm isotropic T1-weighted MRI template, brain mask, and "
            "CSF/GM/WM probability maps built from 89 adult olive baboons (Papio anubis)."
        ),
        "Authors": [
            "Love SA",
            "Marié D",
            "Roth M",
            "Lacoste R",
            "Nazarian B",
            "Bertello A",
            "Coulon O",
            "Anton JL",
            "Meguerditchian A",
        ],
        "License": "CC0-1.0",
        "Species": "Papio anubis",
        "ReferencesAndLinks": [
            "https://doi.org/10.1016/j.neuroimage.2016.03.018",
            "https://doi.org/10.18112/openneuro.ds005424.v1.0.1",
        ],
        "HowToAcknowledge": (
            "Please cite Love et al. (2016), NeuroImage 132:526-533 "
            "(https://doi.org/10.1016/j.neuroimage.2016.03.018) and OpenNeuro ds005424 "
            "(https://doi.org/10.18112/openneuro.ds005424.v1.0.1)."
        ),
        "BIDSVersion": "1.11.0",
        "TemplateFlowVersion": "2.0.0",
        "res": {"1": grid},
    }
    (out_dir / "template_description.json").write_text(
        dump_json(template_desc), encoding="utf-8"
    )

    license_body = load_license_body(license_text_path)
    (out_dir / "LICENSE").write_text(
        f"SPDX-License-Identifier: CC0-1.0\n\n{license_body}\n", encoding="utf-8"
    )
    (out_dir / "README.md").write_text(README_TEXT.lstrip(), encoding="utf-8")
    (out_dir / "CHANGES").write_text(CHANGES_TEXT.lstrip(), encoding="utf-8")
    print(f"Curated tpl-Haiko89Sym cleanly into {out_dir}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--out-dir",
        type=Path,
        default=Path(__file__).resolve().parent.parent,
        help="Target tpl-Haiko89Sym directory.",
    )
    parser.add_argument(
        "--cache-dir",
        type=Path,
        default=None,
        help="Directory holding cached OpenNeuro ds005424 files (downloads if absent).",
    )
    parser.add_argument(
        "--license-text",
        type=Path,
        default=None,
        help="Optional local path to verbatim CC0-1.0.txt legal text.",
    )
    args = parser.parse_args()

    if args.cache_dir is not None:
        curate(args.out_dir, args.cache_dir, args.license_text)
    else:
        with tempfile.TemporaryDirectory(prefix="haiko89_") as tmpdir:
            curate(args.out_dir, Path(tmpdir), args.license_text)


if __name__ == "__main__":
    main()
