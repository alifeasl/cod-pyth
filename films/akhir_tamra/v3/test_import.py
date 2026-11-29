"""Version test: append the puppets from Ali's Last_Date.blend (saved by 4.3) into Blender 4.0,
render the rest pose, then bend Filfil's knee + move a paw and render again."""
import bpy, math, os, sys
from mathutils import Vector, Quaternion
HERE = os.path.dirname(os.path.abspath(__file__))
SRC = sys.argv[sys.argv.index('--') + 1]
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
names = ['Dahroor - Pose', 'Dahroor - Artwork', 'Filfil - Pose', 'Filfil - Artwork', 'Character lineup']
with bpy.data.libraries.load(SRC, link=False) as (src, dst):
    dst.objects = [n for n in src.objects if n in names]
for o in dst.objects:
    sc.collection.objects.link(o)
print('APPENDED', [o.name for o in dst.objects])
for o in dst.objects:
    if o.type == 'MESH':
        for m in o.data.materials:
            img = [n.image for n in m.node_tree.nodes if n.type == 'TEX_IMAGE']
            print('MAT', o.name, m.name, 'image', img[0].name if img and img[0] else None, img[0].size[:] if img and img[0] else None,
                  'packed', bool(img and img[0] and img[0].packed_file), 'blend', m.blend_method)
        print('MOD', o.name, [(md.type, md.object.name if md.object else None) for md in o.modifiers], 'groups', len(o.vertex_groups))
MODE = os.environ.get('MODE', 'BLEND')
for o in dst.objects:      # Blender 4.0 fix: legacy EEVEE needs an explicit transparent blend mode
    if o.type == 'MESH':
        for m in o.data.materials:
            m.blend_method = MODE; m.shadow_method = 'NONE'; m.alpha_threshold = .5
sc.camera = bpy.data.objects['Character lineup']
sc.render.engine = 'BLENDER_EEVEE'
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 1920, 1080, 50
sc.view_settings.view_transform = 'Standard'
w = bpy.data.worlds.new('W'); sc.world = w; w.color = (.45, .2, .08)   # dark warm wall to expose any white fringe
out = os.path.join(HERE, 'test')
sc.render.filepath = os.path.join(out, 'A_rest_%s.png' % MODE); bpy.ops.render.render(write_still=True)
# frame B: bend Filfil's knee, move his paw
rig = bpy.data.objects['Filfil - Pose']
def brot(name, deg):
    pb = rig.pose.bones[name]; pb.rotation_mode = 'QUATERNION'
    ax = pb.bone.matrix_local.to_3x3().inverted() @ Vector((0, -1, 0))
    pb.rotation_quaternion = Quaternion(ax.normalized(), math.radians(deg))
brot('Thigh.L', -35); brot('Shin.L', 55); brot('Arm.Far', 40); brot('Paw.Far', 30)
bpy.context.view_layer.update()
sc.render.filepath = os.path.join(out, 'B_posed_%s.png' % MODE); bpy.ops.render.render(write_still=True)
print('DONE')
