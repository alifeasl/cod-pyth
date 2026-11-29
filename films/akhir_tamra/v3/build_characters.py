"""Blender 4.3+. Build the two painted puppets in a new scene.
CLI: blender -b --factory-startup -P build_characters.py -- new_file.blend
UI: open this file in the Text Editor from the extracted project and Run Script.
"""
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

script_file = getattr(bpy.context.space_data, "text", None)
base = Path(bpy.path.abspath(script_file.filepath) if script_file and script_file.filepath else __file__).resolve().parent
assets = base / "assets"
for name in ("Dahroor", "Filfil"):
    if not (assets / (name + ".png")).is_file():
        raise FileNotFoundError(f"Extract the full ZIP first. Missing artwork for {name} in {assets}")

scene = bpy.data.scenes.new("The Last Date - Character Studio")
bpy.context.window.scene = scene

# Coordinates on the original design sheet: bone, parent, start, end.
rooster = [
    ("Chest", None, (518,303),(484,216)),
    ("Neck","Chest",(484,216),(507,99)),
    ("Head","Neck",(507,99),(349,121)),
    ("Wing","Chest",(518,217),(633,260)),
    ("Tail","Chest",(579,180),(674,68)),
    ("Leg.L","Chest",(479,312),(453,350)),
    ("Shin.L","Leg.L",(453,350),(429,385)),
    ("Foot.L","Shin.L",(429,385),(382,394)),
    ("Leg.R","Chest",(550,314),(568,353)),
    ("Shin.R","Leg.R",(568,353),(585,392)),
    ("Foot.R","Shin.R",(585,392),(635,398)),
]
hedgehog = [
    ("Body",None,(155,369),(147,269)),
    ("Head","Body",(147,269),(154,188)),
    ("Spines","Body",(111,284),(73,223)),
    ("Arm.Far","Body",(170,259),(212,269)),
    ("Paw.Far","Arm.Far",(212,269),(254,281)),
    ("Arm.Near","Body",(151,269),(176,282)),
    ("Paw.Near","Arm.Near",(176,282),(210,292)),
    ("Thigh.L","Body",(146,349),(134,377)),
    ("Shin.L","Thigh.L",(134,377),(116,400)),
    ("Foot.L","Shin.L",(116,400),(148,405)),
    ("Thigh.R","Body",(186,350),(194,372)),
    ("Shin.R","Thigh.R",(194,372),(187,394)),
    ("Foot.R","Shin.R",(187,394),(215,399)),
]

def paint(name):
    image = bpy.data.images.load(str(assets / (name + ".png")), check_existing=False)
    image.pack()
    mat = bpy.data.materials.new(name + " cel paint")
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    nodes.clear()
    tex = nodes.new("ShaderNodeTexImage")
    tex.image = image
    tex.extension = "CLIP"
    emission = nodes.new("ShaderNodeEmission")
    transparent = nodes.new("ShaderNodeBsdfTransparent")
    mix = nodes.new("ShaderNodeMixShader")
    output = nodes.new("ShaderNodeOutputMaterial")
    link = mat.node_tree.links.new
    link(tex.outputs["Color"], emission.inputs["Color"])
    link(tex.outputs["Alpha"], mix.inputs[0])
    link(transparent.outputs[0], mix.inputs[1])
    link(emission.outputs[0], mix.inputs[2])
    link(mix.outputs[0], output.inputs["Surface"])
    return mat

def puppet(name, box, scale, start_x, bones):
    collection = bpy.data.collections.new(name)
    scene.collection.children.link(collection)
    left, top, right, bottom = box

    def point(x,y):
        return ((x-left)*scale, 0, (bottom-y)*scale)

    arm = bpy.data.armatures.new(name + " skeleton")
    rig = bpy.data.objects.new(name + " - Pose", arm)
    collection.objects.link(rig)
    rig.location.x = start_x
    bpy.context.view_layer.objects.active = rig
    rig.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    for label,parent,a,b in bones:
        bone = arm.edit_bones.new(label)
        bone.head, bone.tail = point(*a), point(*b)
        if parent:
            bone.parent = arm.edit_bones[parent]
    bpy.ops.object.mode_set(mode="OBJECT")
    arm.display_type = "STICK"
    rig.show_in_front = True
    # Dense UV grid supports continuous bending through knees, neck and elbows.
    nx,ny = math.ceil((right-left)/6),math.ceil((bottom-top)/6)
    samples = [(left+(right-left)*i/nx, bottom-(bottom-top)*j/ny)
               for j in range(ny+1) for i in range(nx+1)]
    faces = []
    for j in range(ny):
        for i in range(nx):
            k=j*(nx+1)+i
            faces.append((k,k+1,k+nx+2,k+nx+1))
    mesh=bpy.data.meshes.new(name + " deformation grid")
    mesh.from_pydata([point(x,y) for x,y in samples],[],faces)
    mesh.update()
    art=bpy.data.objects.new(name + " - Artwork",mesh)
    collection.objects.link(art)
    art.parent=rig
    uv=mesh.uv_layers.new(name="Paint UV")
    for loop in mesh.loops:
        x,y=samples[loop.vertex_index]
        uv.data[loop.index].uv=((x-left)/(right-left),(bottom-y)/(bottom-top))
    art.data.materials.append(paint(name))
    segments=[(label,Vector(a),Vector(b)-Vector(a)) for label,_,a,b in bones]
    groups={label:art.vertex_groups.new(name=label) for label,_,_ in segments}
    for index,xy in enumerate(samples):
        p=Vector(xy)
        weights=[]
        for label,a,delta in segments:
            t=max(0,min(1,(p-a).dot(delta)/delta.length_squared))
            distance=(p-a-delta*t).length
            weights.append((1/(12+distance)**5,label))
        best=sorted(weights,reverse=True)[:4]
        total=sum(w for w,_ in best)
        for w,label in best:
            groups[label].add([index],w/total,"REPLACE")
    mod=art.modifiers.new("Paint deformation","ARMATURE")
    mod.object=rig
    mod.use_deform_preserve_volume=True
    rig.select_set(False)
    return rig

puppet("Filfil",(0,100,274,427),.011,-4.35,hedgehog)
puppet("Dahroor",(272,0,760,427),.013,-.95,rooster)

camera=bpy.data.cameras.new("Portrait camera")
obj=bpy.data.objects.new("Character lineup",camera)
scene.collection.objects.link(obj)
obj.location=(.45,-16,2.78)
obj.rotation_euler=(math.pi/2,0,0)
camera.type="ORTHO"
camera.ortho_scale=11.1
scene.camera=obj
scene.world=bpy.data.worlds.new("Warm paper")
scene.world.use_nodes=True
scene.world.node_tree.nodes["Background"].inputs[0].default_value=(.84,.73,.53,1)
scene.render.engine="CYCLES"
scene.cycles.samples=1
scene.cycles.use_denoising=False
scene.view_settings.view_transform="Standard"
scene.render.resolution_x=1920
scene.render.resolution_y=1080
scene.render.resolution_percentage=100
scene.render.fps=24
for area in bpy.context.screen.areas:
    if area.type=="VIEW_3D":
        area.spaces.active.region_3d.view_perspective="CAMERA"
        area.spaces.active.shading.type="MATERIAL"
        area.spaces.active.overlay.show_overlays=False
# No automatic writes when used from the Blender text editor.
if bpy.app.background and "--" in sys.argv:
    target=Path(sys.argv[sys.argv.index("--")+1]).resolve()
    if target.exists():
        raise FileExistsError(f"Choose an unused output filename: {target}")
    bpy.ops.wm.save_as_mainfile(filepath=str(target))
