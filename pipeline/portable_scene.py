"""Export a sibling *.portable.blend with relative textures and no local file-browser paths.
Use the project's Python 3.11 + bpy. Original working files are never saved over.
"""
from pathlib import Path
import hashlib
import os
import re
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'pipeline'))
from machine import exclusive, inventory


def summary(bpy):
    return ([(sc.name, sc.frame_start, sc.frame_end, sc.render.fps,
              sc.camera.name if sc.camera else None, len(sc.timeline_markers))
             for sc in bpy.data.scenes],
            sorted((ob.name, ob.type) for ob in bpy.data.objects),
            sorted((m.name, len(m.vertices), len(m.polygons)) for m in bpy.data.meshes),
            sorted(i.name for i in bpy.data.materials),
            sorted((a.name, sum(len(c.keyframe_points) for c in a.fcurves))
                   for a in bpy.data.actions),
            sorted((im.name, len(im.packed_files)) for im in bpy.data.images))


def clean_paths(bpy, folder):
    if bpy.data.texts or bpy.data.sounds or bpy.data.movieclips or bpy.data.libraries:
        raise ValueError('Check scripts, audio, footage or linked libraries by hand first.')
    for screen in bpy.data.screens:
        for area in screen.areas:
            for space in area.spaces:
                if space.type == 'FILE_BROWSER' and space.params:
                    # Blender can retain bytes after a shorter NUL-terminated path.
                    space.params.directory = b'//' + b'_' * 990
                    space.params.directory = b'//'
    for img in bpy.data.images:
        if img.source != 'FILE' or not img.filepath:
            continue
        path = Path(bpy.path.abspath(img.filepath)).resolve()
        if not path.is_relative_to(ROOT) or not path.is_file():
            raise ValueError(f'Missing or external texture for {img.name}')
        ref = '//' + Path(os.path.relpath(path, folder)).as_posix()
        img.filepath_raw = '//' + '_' * 990
        img.filepath_raw = ref
        for packed in img.packed_files:
            packed.filepath = '//' + '_' * 990
            packed.filepath = ref


def export(bpy, source):
    import zstandard
    src = (ROOT/source).resolve()
    if (not src.is_relative_to(ROOT) or src.suffix != '.blend' or
            not src.is_file() or src.name.endswith('.portable.blend')):
        raise ValueError(source)
    dest = src.with_suffix('.portable.blend')
    if dest.exists():
        raise FileExistsError(f'{dest.name} already exists. Export a new scene revision.')
    if src.stat().st_size > 128*2**20:
        raise ValueError('Plan a smaller release copy for this scene.')
    original = hashlib.sha256(src.read_bytes()).digest()
    bpy.ops.wm.open_mainfile(filepath=str(src), load_ui=False, use_scripts=False)
    signature = summary(bpy)
    clean_paths(bpy, src.parent)
    # Placeholder and result share the source folder, so relative paths resolve identically.
    with tempfile.NamedTemporaryFile(dir=src.parent, suffix='.tmp.blend', delete=False) as f:
        tmp = Path(f.name)
    try:
        bpy.ops.wm.save_as_mainfile(filepath=str(tmp), copy=True, compress=True,
                                    relative_remap=False, check_existing=False)
        if not 0 < tmp.stat().st_size <= 12*2**20:
            raise ValueError('Review the scene size before publishing.')
        with tmp.open('rb') as infile, zstandard.ZstdDecompressor().stream_reader(infile) as stream:
            raw = stream.read(256*2**20)
        if not raw.startswith(b'BLENDER') or len(raw) == 256*2**20:
            raise ValueError('Invalid or oversized scene.')
        if re.search(rb'(?i)[a-z]:[\\/][a-z0-9_ .-]{4,}[\\/]|/(?:users|home)/|\x5cusers\x5c|\.codex[\\/]', raw):
            raise ValueError('Absolute paths remain in this file.')
        bpy.ops.wm.open_mainfile(filepath=str(tmp), load_ui=False, use_scripts=False)
        if summary(bpy) != signature or hashlib.sha256(src.read_bytes()).digest() != original:
            raise ValueError('Unexpected change in source or scene data.')
        for im in bpy.data.images:
            if im.source == 'FILE' and im.filepath:
                if not im.filepath.startswith('//') or not Path(bpy.path.abspath(im.filepath)).is_file():
                    raise ValueError('Invalid texture path: ' + im.name)
        if dest.exists():
            raise FileExistsError(dest.name)
        tmp.rename(dest)
        print(dest.relative_to(ROOT), dest.stat().st_size, 'bytes, objects', len(bpy.data.objects),
              'actions', len(bpy.data.actions), 'textures', len(bpy.data.images))
    finally:
        tmp.unlink(missing_ok=True)


if __name__ == '__main__':
    if not sys.argv[1:]:
        raise SystemExit('Supply one or more project-relative .blend files.')
    os.environ.update(BLENDER_USER_RESOURCES=str(ROOT/'output/bpy-profile'),
                      BLENDER_USER_EXTENSIONS=str(ROOT/'output/bpy-profile/extensions'),
                      OMP_NUM_THREADS='1', OPENBLAS_NUM_THREADS='1')
    with exclusive(ROOT/'studio/.worker.lock'):
        hw = inventory()
        if (hw['ram_free_mib'] < 10240 or hw['workspace']['free_mib'] < 21504 or
                hw['system_disk']['free_mib'] < 8704):
            raise RuntimeError('Insufficient reserve for a copy.')
        import bpy
        bpy.context.preferences.filepaths.save_version = 0
        bpy.context.preferences.filepaths.use_scripts_auto_execute = False
        for name in sys.argv[1:]:
            export(bpy, name)
