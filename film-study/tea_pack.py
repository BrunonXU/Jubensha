"""Create a portable copy with embedded textures. The original .blend stays unchanged."""
import bpy,sys
from pathlib import Path
P=Path(__file__).resolve().parent
sys.path.insert(0,str(P.parent/'pipeline'))
from machine import inventory,exclusive
with exclusive(P.parent/'studio/.worker.lock'):
    hi=inventory()
    assert hi['ram_free_mib']>10100 and hi['workspace']['free_mib']>20900
    dest=P/'Tea-03-packed.blend'
    assert not dest.exists()
    bpy.ops.wm.open_mainfile(filepath=str(P/'Tea-03.blend'),load_ui=False,use_scripts=False)
    for im in bpy.data.images:
        if im.source=='FILE' and im.filepath:
            p=Path(bpy.path.abspath(im.filepath)).resolve()
            assert p.parent==(P/'plates').resolve() and p.name.startswith('tea-')
            im.pack()
            im.filepath='//plates/'+p.name
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True,relative_remap=False)
    bpy.ops.wm.open_mainfile(filepath=str(dest),load_ui=False,use_scripts=False)
    ims=[im for im in bpy.data.images if im.source=='FILE' and im.filepath]
    assert len(ims)>=3 and all(im.packed_file and im.size[0]>1000 for im in ims)
    print([(im.name,im.packed_file.size) for im in ims],bpy.context.scene.frame_end)
