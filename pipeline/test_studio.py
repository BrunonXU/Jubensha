import sys, tempfile, unittest, json, hashlib, zlib, struct
from pathlib import Path
from unittest import mock
sys.path.insert(0,str(Path(__file__).resolve().parent))
import studio as s

class Controls(unittest.TestCase):
    def setUp(self):
        td=tempfile.TemporaryDirectory(dir=s.ROOT/'output')
        self.addCleanup(td.cleanup)
        self.folder=Path(td.name)
        self.hw={'ram_free_mib':18000,'workspace':{'free_mib':90000},'system_disk':{'free_mib':14000},
                 'gpu':{'free_mib':6000,'load_pct':5}}
        self.plan=s.estimate(256000,{'evaluated_faces':20000})

    def test_gate(self):
        self.assertFalse(s.gate(self.hw,self.plan,'OPTIX'))
        for field in ('ram_mib','disk_mib','vram_mib'):
            plan=dict(self.plan)
            plan[field]=100000
            self.assertTrue(s.gate(self.hw,plan,'OPTIX'))
        self.hw['gpu']={}
        self.assertTrue(s.gate(self.hw,self.plan,'OPTIX'))
        self.assertFalse(s.gate(self.hw,self.plan,'CPU'))

    def test_render_only_modifier_budget(self):
        data=dict(summary={'faces_with_instances':8000},
                  geometry=[dict(object='wall',original_faces=8000,evaluated_faces=8000,hide_render=False)],
                  modifiers=[dict(object='wall',type='ARRAY',fit='FIXED_COUNT',count=150),
                             dict(object='wall',type='SUBSURF',render_levels=3)])
        count=s.budget_faces(data)
        self.assertEqual(count,76800000)
        self.assertTrue(s.gate(self.hw,s.estimate(0,dict(faces_with_instances=count)),'OPTIX'))

    def test_lock(self):
        path=self.folder/'guard'
        with s.exclusive(path):
            with self.assertRaises(RuntimeError):
                with s.exclusive(path):pass
        with s.exclusive(path):pass

    def test_growth(self):
        diff,alerts=s.compare(dict(objects=150),dict(objects=100))
        self.assertTrue(alerts)
        self.assertEqual(diff['objects']['pct'],50)
        self.assertFalse(s.compare(dict(objects=4),dict(objects=1))[1])

    def test_ranges(self):
        self.assertEqual(s.parse_frames('2-3,1,2'),[1,2,3])
        for bad in ('0','2-1','-5','1-200000'):
            self.assertRaises(ValueError,s.parse_frames,bad)
        self.assertRaises(ValueError,s.enforce_limit,s.parse_frames('1-384'))

    def test_asset_links_and_cycles(self):
        spec={'picture':dict(files=['film/stage.py']),
              'music':dict(files=['audio.js']),
              'edit':dict(files=['film/mix.cjs'],uses=['picture','music'])}
        old=s.check_assets(spec)
        spec['music']['files']=['music.js']
        changed=s.check_assets(spec,old['modules'])
        self.assertEqual(changed['affected'],['music','edit'])
        spec['picture']['uses']=['edit']
        self.assertRaises(ValueError,s.check_assets,spec)

    def test_clean_git_checkout_excludes_private_dependencies(self):
        root=self.folder
        (root/'film').mkdir()
        (root/'studio').mkdir()
        (root/'studio/catalog.json').write_bytes(s.CATALOG.read_bytes())
        (root/'film/rain.portable.blend').touch()
        spec=s.checkout_catalog(root)
        self.assertEqual(spec['default_scene'],'film/rain.portable.blend')
        self.assertFalse(any(m.get('scope')=='private' for m in spec['modules'].values()))
        with mock.patch.object(s,'ROOT',root):
            for m in spec['modules'].values():
                for f in m['files']:
                    (root/f).parent.mkdir(parents=True,exist_ok=True)
                    (root/f).touch()
            self.assertTrue(s.check_assets(spec['modules'])['files'])
            (root/'film/rain-preview.mp4').unlink()
            self.assertRaises(ValueError,s.check_assets,spec['modules'])
        # A partly damaged workstation must not silently switch to proxy checks.
        (root/'film/rain.blend').touch()
        self.assertEqual(s.checkout_catalog(root),s.read(s.CATALOG))

    def test_host_only_measurements(self):
        a={'device':'CPU','monitor':{'peak_vram_delta_mib':333,'peak_rss_mib':220}}
        self.assertNotIn('peak_vram_delta_mib',s.metrics(a))
        self.assertEqual(s.metrics(dict(a,device='OPTIX'))['peak_vram_delta_mib'],333)

    def test_incremental_plan(self):
        path=self.folder/'f.png'
        def chunk(typ,body):
            return struct.pack('>I',len(body))+typ+body+struct.pack('>I',zlib.crc32(typ+body))
        data=b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',480,270,8,2,0,0,0))
        data+=chunk(b'IDAT',zlib.compress(bytes(270*(1+480*3))))+chunk(b'IEND',b'')
        path.write_bytes(data)
        history={'1':dict(name=path.name,sha256=s.digest(path))}
        self.assertEqual(s.frame_plan([1,2],self.folder,history),[2])
        self.assertEqual(s.frame_plan([1],self.folder,history,False),[1])
        path.write_bytes(data[:-10])
        self.assertFalse(s.valid_png(path))
        self.assertEqual(s.frame_plan([1],self.folder,history),[1])

    def test_material_invalidates_but_not_sound(self):
        src=self.folder/'test.blend'
        img=self.folder/'texture.png'
        src.write_bytes(b'scene');img.write_bytes(b'first')
        report={'blender_build':'test','dependencies':[dict(path=str(img))]}
        old=s.catalog(src,report)[0]
        (self.folder/'music.wav').write_bytes(b'edit')
        self.assertEqual(s.catalog(src,report)[0],old)
        img.write_bytes(b'second')
        self.assertNotEqual(s.catalog(src,report)[0],old)

    def test_version_and_restore(self):
        src=self.folder/'asset.blend'
        src.write_bytes(b'v1')
        report={'blender_build':'unit','dependencies':[],'report':'sample'}
        with mock.patch.object(s,'HISTORY',self.folder/'versions'),mock.patch.object(s,'STATE',self.folder),mock.patch.object(s,'job') as job:
            version=s.preserve(src,report,s.catalog(src,report)[1])
            src.write_bytes(b'v2')
            s.restore(version)
            self.assertEqual(job.call_args.args[1].read_bytes(),b'v1')
            self.assertEqual(src.read_bytes(),b'v2')
            self.assertRaises(ValueError,s.restore,'../../outside')

if __name__=='__main__':unittest.main()
