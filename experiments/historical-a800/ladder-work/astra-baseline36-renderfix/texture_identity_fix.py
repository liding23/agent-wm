"""Use byte-identical, individually timestamped texture copies in a generated scene.

Original assets and scene payloads are retained. Only texture-valued attributes
receive local overrides. No object pose, material scalar, task or policy changes.
"""
import hashlib
import json
import os
import shutil
from pathlib import Path


def apply_texture_identity_fix(task, report_path):
    from pxr import Usd, Sdf
    scene_path = Path(os.environ['TMPDIR']) / 'robolab_composition_scenes' / (task + '.usda')
    stage = Usd.Stage.Open(str(scene_path))
    assert stage, scene_path
    texture_root = Path(os.environ['ROBOLAB_TEXTURE_COPY_ROOT'])
    texture_root.mkdir(parents=True, exist_ok=True)
    changes = []
    timestamps = {}
    for prim in stage.Traverse():
        for attr in prim.GetAttributes():
            value = attr.Get()
            if not isinstance(value, Sdf.AssetPath) or not value.resolvedPath:
                continue
            src = Path(value.resolvedPath)
            if src.suffix.lower() not in ('.png', '.jpg', '.jpeg', '.exr', '.tif', '.tiff'):
                continue
            digest = hashlib.sha256(src.read_bytes()).hexdigest()
            dst = texture_root / (digest + src.suffix.lower())
            # Positive, stable and distinct timestamps avoid zero-time asset identity.
            stamp = 1262304000 + int(digest[:12], 16) % 400000000
            assert stamp not in timestamps or timestamps[stamp] == digest
            timestamps[stamp] = digest
            if not dst.exists():
                temporary = dst.with_name(dst.name + '.' + str(os.getpid()) + '.tmp')
                shutil.copyfile(src, temporary)
                os.utime(temporary, (stamp, stamp))
                temporary.replace(dst)
            assert hashlib.sha256(dst.read_bytes()).hexdigest() == digest
            assert int(dst.stat().st_mtime) == stamp
            attr.Set(Sdf.AssetPath(str(dst)))
            changes.append(dict(attribute=str(attr.GetPath()), original=str(src), copy=str(dst),
                                sha256=digest, original_mtime_ns=src.stat().st_mtime_ns,
                                copy_mtime_ns=dst.stat().st_mtime_ns))
    assert changes, 'No textures found in composition scene'
    stage.GetRootLayer().Save()
    Path(report_path).write_text(json.dumps(dict(task=task, scene=str(scene_path),
        modified_fields='texture asset references only', changes=changes), indent=2))
    print('TEXTURE_IDENTITY_FIX_READY', task, len(changes), flush=True)
