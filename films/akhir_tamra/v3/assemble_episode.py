"""Edit the full «آخر تمرة» episode from the approved pieces (python3 assemble_episode.py out.mp4).
  A  film      0.0 -  9.0   intro, peek, Filfil takes the spoon, toe pins it          (Akhir_Tamra_preview_720p.mp4)
  B  pull      0.0 -  3.0   NEW smooth pull: look at the toe, heels in, heave, release (pull_smooth_test.mp4)
  C  film     11.6 - 21.0   proud eyes shut, snatch, istikan trick, glass whisked     (film)
  D  chase     0.0 -  5.0   NEW teapot chase (mirrored to keep screen direction): hop through the loop, weighted head-jam  (chase_test.mp4)
  E  film     27.9 - 45.0   pulls free, chase back, the date takes off, punchline     (film)
The last frame is held 1.5 s (with the music tail) so the episode runs 45 s.
Each piece keeps its own sound; 2-frame audio fades at every cut avoid clicks. Output: 1280x720, 24 fps, AAC.
"""
import subprocess, sys, os, json
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, 'Akhir_Tamra_episode_preview.mp4')
SEG = [('film', 'Akhir_Tamra_preview_720p.mp4', 0.0, 9.0),
       ('pull', 'pull_smooth_test.mp4', 0.0, 3.0),
       ('film', 'Akhir_Tamra_preview_720p.mp4', 11.6, 21.0),
       ('chase_flip', 'chase_test.mp4', 0.0, 5.0),        # mirrored: keeps screen direction with the film (chase runs right, handle on the left)
       ('film', 'Akhir_Tamra_preview_720p.mp4', 27.9, 45.0)]
cmd = ['ffmpeg', '-v', 'error', '-y']
for _, f, _, _ in SEG: cmd += ['-i', os.path.join(HERE, f)]
fc = []; fade = 2 / 24
for i, (_, _, a, b) in enumerate(SEG):
    d = b - a
    flip = ',hflip' if SEG[i][0].endswith('_flip') else ''
    fc.append(f'[{i}:v]trim={a}:{b},setpts=PTS-STARTPTS,scale=1280:720:flags=lanczos,fps=24,setsar=1,format=yuv420p{flip}[v{i}]')
    fc.append(f'[{i}:a]atrim={a}:{b},asetpts=PTS-STARTPTS,aresample=44100,aformat=channel_layouts=stereo,'
              f'afade=t=in:d={fade},afade=t=out:st={d - fade:.4f}:d={fade}[a{i}]')
HOLD = 1.5
fc.append(''.join(f'[v{i}][a{i}]' for i in range(len(SEG))) + f'concat=n={len(SEG)}:v=1:a=1[vc][ac]')
fc.append(f'[vc]tpad=stop_mode=clone:stop_duration={HOLD}[v]')
fc.append(f'[ac]apad=pad_dur={HOLD}[a]')
cmd += ['-filter_complex', ';'.join(fc), '-map', '[v]', '-map', '[a]', '-c:v', 'libx264', '-preset', 'medium', '-crf', '20',
        '-c:a', 'aac', '-b:a', '160k', '-movflags', '+faststart', OUT]
subprocess.run(cmd, check=True)
t = 0.; cuts = []
for name, _, a, b in SEG: cuts.append((name, round(t, 3))); t += b - a
t += HOLD
json.dump({'segments': SEG, 'cuts': cuts, 'duration': round(t, 3)}, open(os.path.join(HERE, 'episode_edit.json'), 'w'), indent=1)
print('episode', OUT, 'duration', round(t, 3), 'cuts', cuts)
