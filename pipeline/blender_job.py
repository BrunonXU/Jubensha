"""Single-operation Blender worker. Run with Python 3.11 and bpy 4.3.

No animation entry point. A render job accepts one integer frame, a new
PNG target, and (for sample only) a new .blend target. Inspect evaluates
the saved viewport state in memory and never saves or seeks the scene.
"""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import hashlib
import json
import os
from pathlib import Path
import platform
import struct
import sys
from time import perf_counter
import traceback

WIDTH, HEIGHT, SAMPLES = 480, 270, 4


def options():
    p = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    p.add_argument('--job', choices=['probe', 'sample', 'inspect', 'render'], required=True)
    p.add_argument('--report', required=True, type=Path)
    p.add_argument('--source', type=Path)
    p.add_argument('--blend', type=Path)
    p.add_argument('--image', type=Path)
    p.add_argument('--device', choices=['CPU', 'OPTIX', 'CUDA'], default='CPU')
    p.add_argument('--frame', type=int, default=118)
    return p.parse_args()


def issue(report, code, message, subject='', *, error=False):
    record = dict(code=code, message=message, subject=str(subject))
    report['errors' if error else 'warnings'].append(record)
    return record


def validate(args):
    required = {'probe': set(), 'sample': {'blend', 'image'}, 'inspect': {'source'},
                'render': {'source', 'image'}}[args.job]
    for attr, suffix in [('source', '.blend'), ('blend', '.blend'), ('image', '.png')]:
        path = getattr(args, attr)
        if (path is not None) != (attr in required):
            raise ValueError(f'{args.job} requires only these data paths: {sorted(required)}')
        if not path:
            continue
        if path.suffix.lower() != suffix:
            raise ValueError(f'--{attr} must end in {suffix}')
        if attr == 'source':
            if not path.is_file():
                raise FileNotFoundError(path)
        else:
            if path.exists() or path.is_symlink():
                raise FileExistsError(f'Output already exists: {path}')
            if '#' in str(path):
                raise ValueError('Frame placeholders are not accepted in output paths')
            path.parent.mkdir(exist_ok=True, parents=True)
    if not -1048574 <= args.frame <= 1048574:
        raise ValueError('Frame is outside the Blender frame range')


def probe(bpy, report):
    report['blender_version'] = bpy.app.version_string
    report['blender_build'] = bpy.app.build_hash.decode(errors='replace')
    addon = bpy.context.preferences.addons.get('cycles')
    if not addon:
        raise RuntimeError('Cycles is unavailable in this Blender build')
    prefs = addon.preferences
    seen = set()
    for kind in ['CPU'] + [x[0] for x in prefs.get_device_types(bpy.context)
                           if x[0] not in ('NONE', 'CPU')]:
        try:
            for d in prefs.get_devices_for_type(kind):
                if d.type == kind and (d.type, d.id) not in seen:
                    seen.add((d.type, d.id))
                    report['devices'].append(dict(type=d.type, name=d.name, id=d.id))
        except RuntimeError as exc:
            issue(report, 'device_query', str(exc), kind)
    if not report['devices']:
        raise RuntimeError('Cycles reported no usable devices')


def sample_scene(bpy):
    """A tiny studio calibration chart in 3D, with three linked copies."""
    from mathutils import Vector
    scene = bpy.context.scene
    scene.name = 'Cycles calibration'
    world = bpy.data.worlds.new('Soft grey')
    world.use_nodes = True
    world.node_tree.nodes.get('Background').inputs[0].default_value = (.12, .15, .2, 1.)
    scene.world = world

    def material(name, rgb, roughness, metallic=0.):
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        m.diffuse_color = (*rgb, 1.)
        bs = m.node_tree.nodes.get('Principled BSDF')
        bs.inputs['Base Color'].default_value = m.diffuse_color
        bs.inputs['Metallic'].default_value = metallic
        bs.inputs['Roughness'].default_value = roughness
        return m

    bpy.ops.mesh.primitive_plane_add(size=100.)
    floor = bpy.context.object
    floor.name = 'Ground'
    floor.data.materials.append(material('Matte grey', (.26, .31, .34), .69))
    bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=1.62, depth=.19, location=(0, 0, .095))
    plinth = bpy.context.object
    plinth.name = 'Test platform'
    plinth.data.materials.append(material('Off-white', (.77, .75, .68), .36))
    edge = plinth.modifiers.new('Edge highlight', 'BEVEL')
    edge.width, edge.segments = .037, 3
    bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=24, radius=.68,
                                         location=(0., .36, .87))
    center = bpy.context.object
    center.name = 'Roughness target'
    center.data.materials.append(material('Teal glaze', (.041, .23, .26), .24, .13))
    for poly in center.data.polygons:
        poly.use_smooth = True
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, radius=.21,
                                         location=(-.79, -.68, .4))
    target = bpy.context.object
    target.name = 'Linked test'
    target.data.materials.append(material('Satin bronze', (.63, .32, .12), .28, .78))
    for poly in target.data.polygons:
        poly.use_smooth = True
    for x, y in [(-.27, -.79), (.27, -.79), (.79, -.68)]:
        copy = target.copy()
        copy.location = (x, y, .4)
        scene.collection.objects.link(copy)
    for name, pos, color, watts, size in [
            ('Key', (-3., -2.2, 4.75), (1., .87, .74), 430., 3.5),
            ('Rim', (2., 3., 3.4), (.68, .85, 1.), 560., 2.2)]:
        lamp = bpy.data.lights.new(name, type='AREA')
        lamp.energy, lamp.color, lamp.size = watts, color, size
        obj = bpy.data.objects.new(name, lamp)
        scene.collection.objects.link(obj)
        obj.location = pos
        obj.rotation_euler = (Vector((0., 0., .3)) - obj.location).to_track_quat('-Z', 'Y').to_euler()
    camera = bpy.data.objects.new('Camera', bpy.data.cameras.new('Camera'))
    camera.location = (2.52, -6.4, 3.04)
    camera.rotation_euler = (Vector((0., 0., .64)) - camera.location).to_track_quat('-Z', 'Y').to_euler()
    camera.data.lens = 57
    scene.collection.objects.link(camera)
    scene.camera = camera


def preview_settings(bpy, scene, args, report):
    """Override inherited output options, including compositor side effects."""
    prefs = bpy.context.preferences.addons['cycles'].preferences
    devices = [d for d in report['devices'] if d['type'] == args.device]
    if not devices:
        raise RuntimeError(f'No {args.device} device. No implicit fallback.')
    selected = devices[0]
    prefs.compute_device_type = 'NONE' if args.device == 'CPU' else args.device
    for d in prefs.devices:
        d.use = d.id == selected['id'] and d.type == args.device
    r = scene.render
    r.engine = 'CYCLES'
    r.threads_mode, r.threads = 'FIXED', min(os.cpu_count() or 1, 8)
    r.use_sequencer = r.use_compositing = r.use_multiview = False
    r.use_border = r.use_crop_to_border = r.use_motion_blur = False
    r.use_stamp = r.use_freestyle = False
    r.resolution_x, r.resolution_y, r.resolution_percentage = WIDTH, HEIGHT, 100
    r.pixel_aspect_x = r.pixel_aspect_y = 1.
    r.image_settings.file_format = 'PNG'
    r.image_settings.color_mode = 'RGB'
    r.image_settings.color_depth = '8'
    r.use_file_extension = True
    r.filepath = str(args.image.resolve())
    scene.cycles.device = 'CPU' if args.device == 'CPU' else 'GPU'
    scene.cycles.samples = SAMPLES
    scene.cycles.max_bounces = 3
    scene.cycles.use_denoising = True
    scene.cycles.denoiser = 'OPENIMAGEDENOISE'
    scene.cycles.use_adaptive_sampling = False
    for layer in scene.view_layers:
        layer.samples = 0
    # Remove any inherited multi-frame range, including non-default start frames.
    scene.frame_start = 0
    scene.frame_end = scene.frame_start = max(0, args.frame)
    scene.use_preview_range = False
    report['render'] = dict(engine='CYCLES', samples=SAMPLES, width=WIDTH, height=HEIGHT,
                            frames=1, device=selected, frame=args.frame)


def single_frame(bpy, scene, args, report):
    if (args.job not in ('render', 'sample') or scene.frame_current != args.frame or
            scene.frame_start != scene.frame_end):
        raise ValueError('Expected one explicit preview frame')
    if args.image.exists():
        raise FileExistsError(args.image)
    start = perf_counter()
    try:
        result = bpy.ops.render.render(animation=False, write_still=True, use_viewport=False,
                                       scene=scene.name)
        if 'FINISHED' not in result:
            raise RuntimeError(f'Render failed: {result}')
        with args.image.open('rb') as f:
            header = f.read(24)
        if (header[:8] != bytes.fromhex('89504e470d0a1a0a') or
                header[16:24] != struct.pack('>II', WIDTH, HEIGHT)):
            raise RuntimeError('Preview is missing or has unexpected dimensions')
        report['render']['bytes'] = args.image.stat().st_size
    finally:
        report['timings']['render_s'] = round(perf_counter() - start, 6)


def scene_job(bpy, args, report):
    start = perf_counter()
    try:
        if args.job == 'sample':
            bpy.ops.wm.read_factory_settings(use_empty=True)
            sample_scene(bpy)
        else:
            result = bpy.ops.wm.open_mainfile(filepath=str(args.source.resolve()), load_ui=False,
                                               use_scripts=False, display_file_selector=False)
            if 'FINISHED' not in result:
                raise RuntimeError(f'File read failed: {result}')
        scene = bpy.context.scene
    finally:
        report['timings']['load_s'] = round(perf_counter() - start, 6)
    start = perf_counter()
    try:
        report['audit'] = audit(bpy, scene, args, report)
        report['dependencies'] = report['audit']['dependencies']
    finally:
        report['timings']['audit_s'] = round(perf_counter() - start, 6)
    if args.job == 'inspect' or report['errors']:
        return
    scene.frame_set(args.frame)
    preview_settings(bpy, scene, args, report)
    if args.job == 'sample':
        if args.blend.exists():
            raise FileExistsError(args.blend)
        bpy.context.preferences.filepaths.save_version = 0
        # Store a portable path in the sample, then restore the absolute preview path.
        path = scene.render.filepath
        scene.render.filepath = '//preview.png'
        status = bpy.ops.wm.save_as_mainfile(filepath=str(args.blend.resolve()), compress=True,
                                            relative_remap=False, check_existing=False)
        scene.render.filepath = path
        if 'FINISHED' not in status:
            raise RuntimeError(f'Cannot save sample: {status}')
    single_frame(bpy, scene, args, report)


def mesh_digest(mesh):
    """Detect exact duplicate geometry (local space); no destructive merging."""
    import numpy as np
    h = hashlib.sha256()
    for collection, field, width, dtype in [
        (mesh.vertices, 'co', 3, np.float32), (mesh.edges, 'vertices', 2, np.int32),
        (mesh.loops, 'vertex_index', 1, np.int32), (mesh.polygons, 'loop_total', 1, np.int32)
    ]:
        h.update(struct.pack('<Q', len(collection)))
        if collection:
            values = np.empty(len(collection) * width, dtype=dtype)
            collection.foreach_get(field, values)
            h.update(memoryview(values))
            del values
    return h.hexdigest()


def geometry(bpy, scene, data, report):
    s = data['summary']
    objects = list(scene.objects)
    meshes = defaultdict(list)
    for obj in objects:
        if obj.type == 'MESH' and obj.data:
            meshes[obj.data].append(obj.name_full)
    s.update(objects=len(objects), file_objects=len(bpy.data.objects), meshes=len(meshes),
             mesh_objects=sum(map(len, meshes.values())), file_meshes=len(bpy.data.meshes),
             original_faces=sum(len(m.polygons)*len(names) for m, names in meshes.items()),
             unique_faces=sum(len(m.polygons) for m in meshes), evaluated_faces=0, triangles=0,
             linked_instances=0, evaluated_instances=0, evaluated_instance_faces=0)
    data['object_types'] = dict(Counter(obj.type for obj in objects))
    by_size = defaultdict(list)
    for mesh, owners in meshes.items():
        by_size[len(mesh.vertices), len(mesh.edges), len(mesh.loops), len(mesh.polygons)].append(mesh)
        if len(owners) > 1:
            data['instances'].append(dict(type='linked_mesh', mesh=mesh.name_full,
                                          count=len(owners)-1, objects=owners))
            s['linked_instances'] += len(owners)-1
    for size, candidates in by_size.items():
        if len(candidates) < 2 or not size[0]:
            continue
        groups = defaultdict(list)
        for mesh in candidates:
            groups[mesh_digest(mesh)].append(mesh.name_full)
        for names in groups.values():
            if len(names) > 1:
                data['duplicate_meshes'].append(dict(meshes=names, count=len(names),
                                                     redundant_faces=size[-1]*(len(names)-1)))
    if data['duplicate_meshes']:
        issue(report, 'duplicate_geometry',
              '发现几何坐标和拓扑相同的独立网格。材质、UV 和形态键仍需单独比较。')
    s['duplicate_meshes'] = sum(g['count']-1 for g in data['duplicate_meshes'])
    graph = bpy.context.evaluated_depsgraph_get()
    expanded = Counter()
    for item in graph.object_instances:
        if not item.is_instance:
            continue
        obj = item.object
        expanded[(item.parent.name_full if item.parent else '', obj.name_full)] += 1
        if obj.type == 'MESH' and obj.data:
            s['evaluated_instance_faces'] += len(obj.data.polygons)
    for (owner, name), count in expanded.items():
        data['instances'].append(dict(type='depsgraph', parent=owner, object=name, count=count))
    s['evaluated_instances'] = sum(expanded.values())
    s['instances'] = s['linked_instances'] + s['evaluated_instances']
    for obj in objects:
        if obj.type not in {'MESH', 'CURVE', 'FONT', 'SURFACE', 'META'}:
            continue
        ev = obj.evaluated_get(graph)
        direct = ev.type == 'MESH'
        try:
            mesh = ev.data if direct else ev.to_mesh()
            if mesh is None:
                continue
            faces = len(mesh.polygons)
            triangles = max(0, len(mesh.loops)-2*faces)
            original = len(obj.data.polygons) if obj.type == 'MESH' else 0
            data['geometry'].append(dict(object=obj.name_full, mesh=obj.data.name_full,
                                         original_faces=original, evaluated_faces=faces,
                                         evaluated_triangles=triangles, hide_render=obj.hide_render))
            s['evaluated_faces'] += faces
            s['triangles'] += triangles
            if faces >= 200000 and faces > max(1, original)*4 and obj.modifiers:
                data['heavy_modifiers'].append(dict(object=obj.name_full, type='STACK',
                                                    name='Evaluated stack', faces=faces))
        except (RuntimeError, ValueError) as exc:
            issue(report, 'geometry_unavailable', str(exc), obj.name_full)
        finally:
            if not direct:
                ev.to_mesh_clear()
    s['faces_with_instances'] = s['evaluated_faces'] + s['evaluated_instance_faces']


def tree_nodes(tree, seen=None):
    if seen is None:
        seen = set()
    if not tree or tree in seen:
        return
    seen.add(tree)
    for node in tree.nodes:
        yield node
        if node.type == 'GROUP':
            yield from tree_nodes(node.node_tree, seen)


def resources(bpy, scene, args, data, report):
    paths = {}
    resolved_sources = set()

    def invalid(code, msg, subject, error=False):
        data['invalid_resources'].append(issue(report, code, msg, subject, error=error))

    def dependency(raw, kind, owner=None, required=True, packed=False):
        if not raw or packed:
            return
        path = Path(bpy.path.abspath(raw, library=getattr(owner, 'library', None))).resolve()
        key = os.path.normcase(str(path))
        if key in paths:
            return
        try:
            st = path.stat()
        except OSError:
            st = None
        paths[key] = dict(path=str(path), kind=kind, exists=bool(st),
                          size=st.st_size if st else None, mtime_ns=st.st_mtime_ns if st else None,
                          directory=path.is_dir(), owner=getattr(owner, 'name_full', ''))
        if not st:
            invalid('missing_dependency', '外部文件不存在或不可读取。', path, error=required)

    if args.source:
        dependency(str(args.source.resolve()), 'source')
    for mat in bpy.data.materials:
        nodes = list(tree_nodes(mat.node_tree if mat.use_nodes else None))
        tex = [n for n in nodes if n.type in ('TEX_IMAGE', 'TEX_ENVIRONMENT')]
        data['materials'].append(dict(name=mat.name_full, users=mat.users, nodes=len(nodes),
                                      images=sorted({n.image.name_full for n in tex if n.image})))
        for n in nodes:
            if (n in tex and not n.image) or (n.type == 'GROUP' and not n.node_tree):
                invalid('unassigned_node', '材质节点没有引用图像或节点组。', mat.name_full+'/'+n.name)
            if n.type == 'SCRIPT' and n.mode == 'EXTERNAL':
                dependency(n.filepath, 'shader', mat)
        if len(nodes) >= 256:
            issue(report, 'large_material', '该材质展开后节点数较多。', mat.name_full)
    for lib in bpy.data.libraries:
        dependency(lib.filepath, 'library', lib, packed=bool(lib.packed_file))
    for attr, kind in [('fonts', 'font'), ('sounds', 'sound'), ('movieclips', 'clip'),
                       ('cache_files', 'cache'), ('volumes', 'volume')]:
        for item in getattr(bpy.data, attr, []):
            seq = getattr(item, 'is_sequence', False) or getattr(item, 'source', '') == 'SEQUENCE'
            if item.filepath and item.filepath != '<builtin>':
                dependency(item.filepath, kind+'_sequence' if seq else kind, item,
                           packed=bool(getattr(item, 'packed_file', None)))
            if seq:
                issue(report, 'sequence_review', '外部序列只记录首个引用文件，请逐帧核对。', item.name_full)
    for im in bpy.data.images:
        if im.source in ('VIEWER', 'GENERATED') and im.name in {'Render Result', 'Viewer Node'}:
            continue
        packed = bool(im.packed_files)
        w, h = im.size
        ntiles = max(1, len(im.tiles))
        nbytes = w*h*max(1, im.channels)*(4 if im.is_float else 1)*ntiles
        data['textures'].append(dict(name=im.name_full, width=w, height=h, channels=im.channels,
                                     float=im.is_float, source=im.source, packed=packed, tiles=ntiles,
                                     bytes_estimate=nbytes))
        if not w or not h:
            invalid('unreadable_image', '图像尺寸不可读。', im.name_full, error=im.users > 0)
        if max(w, h) >= 4096:
            issue(report, 'large_texture', f'大尺寸贴图 {w} × {h}', im.name_full)
        if im.source in ('FILE', 'SEQUENCE', 'MOVIE', 'TILED') and not packed:
            if im.source == 'TILED':
                resolved_sources.add(os.path.normcase(str(Path(bpy.path.abspath(im.filepath,
                                     library=im.library)).resolve())))
                for tile in im.tiles:
                    idx = tile.number - 1001
                    name = im.filepath.replace('<UDIM>', str(tile.number))
                    dependency(name.replace('<UVTILE>', f'u{idx%10+1}_v{idx//10+1}'), 'tile', im)
            else:
                dependency(im.filepath, 'image_sequence' if im.source == 'SEQUENCE' else 'image', im)
                if im.source == 'SEQUENCE':
                    issue(report, 'sequence_review', '序列文件需要按帧复查。', im.name_full)
        if im.is_missing:
            invalid('missing_image', '链接的图像缺失。', im.name_full, error=True)
    for item in data['cache_paths']:
        dependency(item['path'], 'simulation_cache', required=False)
    for raw in bpy.utils.blend_paths(absolute=True, packed=True):
        if not raw or raw.startswith('<') or os.path.normcase(str(Path(raw).resolve())) in resolved_sources:
            continue
        dependency(raw, 'external', required=False)
    for asset in [*bpy.data.objects, *bpy.data.materials, *bpy.data.meshes, *bpy.data.node_groups]:
        if asset.is_missing:
            invalid('missing_linked_data', '缺少链接的数据块。', asset.name_full, error=True)
    data['dependencies'] = sorted(paths.values(), key=lambda item:item['path'])
    data['summary'].update(materials=len(data['materials']), images=len(data['textures']),
                           texture_bytes_estimate=sum(t['bytes_estimate'] for t in data['textures']))


def modifiers(bpy, scene, data, report):
    def check_cache(owner, label, typ, cache=None, path='', status=None):
        if cache:
            status = cache.is_baked and not cache.is_outdated
            if cache.use_external:
                path = cache.filepath
            elif cache.use_disk_cache and bpy.data.filepath:
                source = Path(bpy.data.filepath)
                path = str(source.parent / ('blendcache_' + source.stem))
        if path:
            path = str(Path(bpy.path.abspath(path, library=getattr(owner, 'library', None))).resolve())
            data['cache_paths'].append(dict(object=owner.name_full, type=typ, path=path))
            if not Path(path).exists():
                status = False
        result = dict(object=owner.name_full, name=label, type=typ, path=path,
                      status='unknown' if status is None else 'baked' if status else 'uncached')
        data['simulations'].append(result)
        if status is not True:
            data['uncached_simulations'].append(result)
            message = ('无法从静态数据确认模拟缓存。' if status is None
                       else '模拟尚未烘焙或缓存已失效。')
            issue(report, 'unverified_simulation' if status is None else 'uncached_simulation',
                  message, f'{owner.name_full}/{label}')

    if scene.rigidbody_world and scene.rigidbody_world.enabled:
        check_cache(scene, 'Rigid Body World', 'RIGID_BODY', scene.rigidbody_world.point_cache)
    for obj in scene.objects:
        for mod in obj.modifiers:
            if not mod.show_render:
                continue
            typ = mod.type
            item = dict(object=obj.name_full, name=mod.name, type=typ)
            heavy = False
            if typ in ('SUBSURF', 'MULTIRES'):
                level = mod.render_levels
                base = len(obj.data.polygons) if obj.type == 'MESH' else 0
                item.update(levels=mod.levels, render_levels=level,
                            estimated_faces=base*4**level)
                heavy = level >= 3 or item['estimated_faces'] >= 400000
            elif typ == 'ARRAY':
                item.update(count=mod.count, fit=mod.fit_type)
                heavy = mod.count >= 32 or mod.fit_type != 'FIXED_COUNT'
            elif typ == 'BEVEL':
                item['segments'] = mod.segments
                heavy = mod.segments >= 8
            elif typ == 'BOOLEAN':
                item['solver'] = mod.solver
                heavy = mod.solver == 'EXACT'
            elif typ in ('CLOTH', 'SOFT_BODY'):
                heavy = True
                check_cache(obj, mod.name, typ, mod.point_cache)
            elif typ == 'PARTICLE_SYSTEM' and mod.particle_system:
                ps = mod.particle_system
                if ps.settings:
                    item['count'] = ps.settings.count
                    heavy = ps.settings.count >= 10000 or ps.use_hair_dynamics
                    if ps.settings.type != 'HAIR' or ps.use_hair_dynamics:
                        check_cache(obj, mod.name, typ, ps.point_cache)
            elif typ == 'FLUID' and mod.domain_settings:
                domain = mod.domain_settings
                heavy = True
                item['resolution'] = domain.resolution_max
                cached = domain.has_cache_baked_data and (not domain.use_mesh or domain.has_cache_baked_mesh)
                check_cache(obj, mod.name, typ, path=domain.cache_directory, status=cached)
            elif typ == 'DYNAMIC_PAINT' and mod.canvas_settings:
                heavy = True
                for surface in mod.canvas_settings.canvas_surfaces:
                    check_cache(obj, surface.name, typ, surface.point_cache)
            elif typ == 'NODES':
                nodes = list(tree_nodes(mod.node_group))
                item['nodes'] = len(nodes)
                sim = any(n.bl_idname == 'GeometryNodeSimulationOutput' for n in nodes)
                heavy = sim or len(nodes) >= 128 or any(n.bl_idname in
                        ('GeometryNodeRealizeInstances', 'GeometryNodeVolumeToMesh') for n in nodes)
                if sim:
                    check_cache(obj, mod.name, 'GEOMETRY_NODES', path=(
                                mod.bake_directory if mod.bake_target == 'DISK' else ''))
            elif typ in ('REMESH', 'VOLUME_TO_MESH', 'MESH_TO_VOLUME', 'OCEAN'):
                heavy = True
                if typ == 'OCEAN':
                    check_cache(obj, mod.name, typ, path=mod.filepath, status=mod.is_cached)
            data['modifiers'].append(item)
            if heavy:
                data['heavy_modifiers'].append(item)


def audit(bpy, scene, args, report):
    data = {key: [] for key in ('duplicate_meshes', 'geometry', 'instances', 'materials',
                                 'textures', 'modifiers', 'heavy_modifiers', 'simulations',
                                 'uncached_simulations', 'invalid_resources', 'cache_paths',
                                 'dependencies')}
    data['summary'] = {}
    data.update(scene=scene.name, frame=scene.frame_current, evaluation='saved_viewport',
                frame_start=scene.frame_start, frame_end=scene.frame_end,
                camera=scene.camera.name if scene.camera else None)
    if not scene.camera:
        data['invalid_resources'].append(issue(report, 'missing_camera', '场景没有活动相机。',
                                               scene.name, error=True))
    modifiers(bpy, scene, data, report)
    geometry(bpy, scene, data, report)
    resources(bpy, scene, args, data, report)
    if data['heavy_modifiers']:
        issue(report, 'heavy_modifiers', '部分修改器可能增加求值或渲染开销。', scene.name)
    data['cache_reusable'] = not (data['simulations'] or data['invalid_resources'] or
                                  any(d['directory'] or d['kind'].endswith('_sequence')
                                      for d in data['dependencies']))
    for name in ['modifiers', 'heavy_modifiers', 'uncached_simulations', 'invalid_resources',
                 'dependencies']:
        data['summary'][name] = len(data[name])
    return data


def run(args):
    start = perf_counter()
    report = dict(schema_version=1, job=args.job, ok=False, errors=[], warnings=[],
                  python_version=platform.python_version(), blender_version='', devices=[],
                  frame=args.frame, device=args.device, audit={}, render={}, dependencies=[],
                  timings=dict(load_s=0., audit_s=0., render_s=0., total_s=0.))
    for attr in ['source', 'blend', 'image']:
        value = getattr(args, attr)
        report[attr] = str(value.resolve()) if value else None
    try:
        validate(args)
        import bpy
        bpy.context.preferences.filepaths.use_scripts_auto_execute = False
        probe(bpy, report)
        if args.job != 'probe':
            scene_job(bpy, args, report)
        report['ok'] = not report['errors']
    except Exception as exc:
        issue(report, type(exc).__name__, str(exc), error=True)
        traceback.print_exc()
    report['timings']['total_s'] = round(perf_counter() - start, 6)
    return report


def main():
    args = options()
    if args.report.suffix.lower() != '.json' or args.report.is_symlink():
        raise ValueError('The report must be a regular .json path')
    if any(p and p.resolve() == args.report.resolve() for p in (args.source, args.blend, args.image)):
        raise ValueError('Report and data paths must be distinct')
    report = run(args)
    args.report.parent.mkdir(exist_ok=True, parents=True)
    tmp = args.report.with_name(f'.{args.report.name}.{os.getpid()}.tmp')
    tmp.write_text(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False), encoding='utf-8')
    tmp.replace(args.report)
    return 0 if report['ok'] else 1


if __name__ == '__main__':
    sys.exit(main())
