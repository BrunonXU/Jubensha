"""In-memory checks. No .blend or preview writes and no render operator calls."""
import json
from pathlib import Path
import sys
import unittest
from types import SimpleNamespace
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import blender_job as job

try:
    import bpy
except ImportError:
    bpy = None


class Contract(unittest.TestCase):
    def test_refuse_movie_and_extra_output(self):
        args = SimpleNamespace(job='sample', frame=1, blend=Path('preview.blend'),
                               image=Path('movie.mp4'), source=None)
        with self.assertRaises(ValueError):
            job.validate(args)
        args.job = 'probe'
        with self.assertRaises(ValueError):
            job.validate(args)

    def test_existing_blend_not_replaced(self):
        args = SimpleNamespace(job='sample', frame=1, blend=Path('already.blend'),
                               image=Path('preview.png'), source=None)
        with mock.patch.object(Path, 'exists', return_value=True):
            with self.assertRaises(FileExistsError):
                job.validate(args)

    def test_range_cannot_be_submitted(self):
        with mock.patch.object(sys, 'argv', ['worker', '--job', 'render', '--report', 'report.json',
                                             '--frame', '1-384']), mock.patch('sys.stderr'):
            with self.assertRaises(SystemExit):
                job.options()


@unittest.skipUnless(bpy and bpy.app.background, 'Run under the dedicated headless bpy interpreter')
class Audit(unittest.TestCase):
    def setUp(self):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        self.scene = bpy.context.scene
        self.args = SimpleNamespace(job='sample', frame=118, image=Path('preview.png'), source=None,
                                    device='CPU')
        self.report = dict(errors=[], warnings=[], devices=[])
        job.sample_scene(bpy)

    def audit(self):
        data = job.audit(bpy, self.scene, self.args, self.report)
        json.dumps(data, allow_nan=False)
        return data

    def test_mesh_sharing_differs_from_duplication(self):
        s = self.audit()['summary']
        self.assertEqual((s['objects'], s['linked_instances'], s['duplicate_meshes']), (10, 3, 0))
        self.assertGreater(s['evaluated_faces'], s['original_faces'])
        obj = bpy.data.objects.get('Linked test')
        obj.data = obj.data.copy()
        s = self.audit()['summary']
        self.assertEqual((s['linked_instances'], s['duplicate_meshes']), (2, 1))

    def test_cache_modifier_texture_and_missing_dependency(self):
        obj = bpy.data.objects.get('Linked test')
        mod = obj.modifiers.new('Subdivide', 'SUBSURF')
        mod.render_levels = 4
        mod.show_viewport = False
        cloth = obj.modifiers.new('Cloth', 'CLOTH')
        cloth.show_viewport = False
        bpy.data.images.new('Texture', 128, 64)
        missing = bpy.data.images.new('Missing', 8, 8)
        missing.source = 'FILE'
        missing.filepath = '//__missing_test_texture__.png'
        data = self.audit()
        self.assertGreaterEqual(data['summary']['texture_bytes_estimate'], 128*64*4)
        self.assertTrue(any(m['type'] == 'SUBSURF' for m in data['heavy_modifiers']))
        self.assertTrue(any(m['type'] == 'CLOTH' for m in data['uncached_simulations']))
        self.assertTrue(any(not d['exists'] for d in data['dependencies']))
        self.assertFalse(data['cache_reusable'])
        self.assertIn('missing_dependency', {e['code'] for e in self.report['errors']})

    def test_one_frame_only(self):
        job.probe(bpy, self.report)
        self.scene.frame_set(self.args.frame)
        job.preview_settings(bpy, self.scene, self.args, self.report)
        r = self.scene.render
        self.assertEqual((self.scene.frame_start, self.scene.frame_end), (118, 118))
        self.assertEqual((r.resolution_x, r.resolution_y, r.image_settings.file_format), (480, 270, 'PNG'))
        self.assertFalse(r.use_compositing or r.use_sequencer or r.use_multiview)

    def test_shared_material_library(self):
        sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'studio'))
        try:
            from materials.garden import make_library,wood
            materials=make_library(bpy)
            self.assertEqual(materials('Beam',wood),materials('Frame',wood))
            self.assertNotEqual(materials('Cedar',wood),materials('Beam',wood))
        finally:
            sys.path.pop(0)


if __name__ == '__main__':
    unittest.main()
