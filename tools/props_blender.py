"""Blender-side import for ep1-v7-props/glb_vc/*.glb (vertex-color GLBs).

Why this exists (verified 2026-12-12, Blender 5.3.1 Workbench):
  shading.color_type='TEXTURE' (what red_v7 shots.py bg() sets, needed for
  face/shirt textures) renders vertex-color-only meshes GREY, even with a
  Vertex Color node feeding Principled Base Color. 'VERTEX' shows the
  colors but would break every textured decal in the scene.
Fix: after glTF import, split faces by their (flat) vertex color into one
material per color with diffuse_color set the same way rbx/core.py mat()
does (gamma-encoded), which Workbench TEXTURE mode falls back to when a
material has no image texture. Principled Base Color gets the linear color
too, so an Eevee render later is also correct. COLOR_0 stays on the mesh.

Usage inside shots.py (after sys.path includes ep1-v7-props):
    from props_blender import import_prop
    import_prop("casa_simples_vc.glb", loc=(-18.5, 12, 0), rot_z=90)
Scale is already baked into the GLB (see manifest.json); do not rescale
unless dressing far background. Origin is lot centre, base at z=0,
front faces -Y after Blender's glTF Y-up -> Z-up conversion (verify per
prop on a test frame; rotate rot_z in 90-degree steps to face the street).
"""
import os
import bpy

PROPS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "glb_vc")
_MATS = {}


def _mat_for(rgba):
    key = tuple(round(c, 3) for c in rgba[:3])
    if key in _MATS:
        return _MATS[key]
    m = bpy.data.materials.new("prop_vc_%02x%02x%02x" % tuple(
        int(round(min(1.0, c) ** (1 / 2.2) * 255)) for c in key))
    m.use_nodes = True
    bsdf = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = (*key, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.9
    bsdf.inputs["Metallic"].default_value = 0.0
    # same convention as rbx/core.py mat(): Workbench viewport color
    m.diffuse_color = (*(min(1.0, c) ** (1 / 2.2) for c in key), 1.0)
    _MATS[key] = m
    return m


def import_prop(filename, loc=(0, 0, 0), rot_z=0.0, name=None):
    """Import one *_vc.glb, materialise vertex colors, place it. Returns root obj."""
    path = filename if os.path.isabs(filename) else os.path.join(PROPS_DIR, filename)
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    new = [o for o in bpy.data.objects if o not in before]
    root = None
    for ob in new:
        if ob.parent is None:
            root = ob
        if ob.type != "MESH":
            continue
        me = ob.data
        attr = me.color_attributes.active_color or (
            me.color_attributes[0] if me.color_attributes else None)
        if attr is None:
            continue
        # face color = first loop's color (flat per primitive in this kit)
        face_mats = []
        me.materials.clear()
        index = {}
        for poly in me.polygons:
            c = attr.data[poly.loop_start].color
            key = tuple(round(v, 3) for v in c[:3])
            if key not in index:
                index[key] = len(me.materials)
                me.materials.append(_mat_for(c))
            face_mats.append(index[key])
        for poly, mi in zip(me.polygons, face_mats):
            poly.material_index = mi
    if root is not None:
        root.location = loc
        root.rotation_euler = (0, 0, rot_z * 3.141592653589793 / 180.0)
        if name:
            root.name = name
    return root
