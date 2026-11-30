"""Animation checks for a shot script that follows the v3 conventions (hedge/rooster rigs, T IK targets, ev()).
    blender -b --python check_shot.py -- v3/shot_pull_smooth.py [release_seconds]
Prints, per sampled frame: paw-to-grip gap (in the picture plane), hip position, heel position, arm extension.
Fails loudly (exit 1) if a paw leaves its grip by more than 0.01 during the pull, or a heel slides more than 0.01.
See ANIMATION_NOTES.md (checks section) for what each number means.
"""
import bpy, sys, runpy, os
args = sys.argv[sys.argv.index('--') + 1:]
shot = os.path.abspath(args[0]); rel = float(args[1]) if len(args) > 1 else None
sys.argv = ['x', '--']
g = runpy.run_path(shot)
sc = bpy.context.scene
vl = sc.view_layers[0]
if 'CHARS' in vl.layer_collection.children: vl.layer_collection.children['CHARS'].exclude = False   # evaluate the rigs
rel = rel or g.get('REL', 99)
fps = sc.render.fps; bad = []; heel0 = None
for f in range(sc.frame_start, sc.frame_end + 1, 2):
    sc.frame_set(f); dg = g['ev']()
    h = g['hedge'].evaluated_get(dg)
    line = 'f%03d t%5.2f' % (f, f / fps)
    for side, tk in (('Far', 'paw_far'), ('Near', 'paw_near')):
        tgt = g['T'][tk].evaluated_get(dg).matrix_world.translation
        tip = h.matrix_world @ h.pose.bones['Paw.' + side].tail
        gap = ((tip.x - tgt.x) ** 2 + (tip.z - tgt.z) ** 2) ** .5
        S, L = g['shoulder_and_reach'](dg, side)
        ext = ((S.x - tgt.x) ** 2 + (S.z - tgt.z) ** 2) ** .5 / L
        line += '  %s gap %.3f ext %.2f' % (side, gap, ext)
        if f / fps < rel and gap > .01: bad.append('f%d %s paw off the grip by %.3f' % (f, side, gap))
    hip = h.matrix_world @ h.pose.bones['Body'].head
    heel = h.matrix_world @ h.pose.bones['Shin.L'].tail          # ankle/heel (leg IK end)
    toe = h.matrix_world @ h.pose.bones['Foot.L'].tail           # toe tip
    heel0 = heel0 or (heel.copy(), toe.copy())
    for nm, p, p0 in (('heel', heel, heel0[0]), ('toe', toe, heel0[1])):
        if f / fps < rel and abs(p.x - p0.x) > .01: bad.append('f%d %s slid %.3f' % (f, nm, p.x - p0.x))
    line += '  hip x %.3f z %.3f  heel x %.3f  toe x %.3f' % (hip.x, hip.z, heel.x, toe.x)
    print('CHECK', line)
print('CHECK RESULT', 'OK' if not bad else 'FAIL'); [print('CHECK  ', b) for b in bad[:20]]
sys.exit(1 if bad else 0)
