"""Compose a documentation figure from unchanged recorded benchmark images."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil

SCENES = [
    ('mujoco-actual-humanoid-0100.png', 'MuJoCo MJWarp', 'Humanoid / step 100', 'GPU replay / offscreen rendering'),
    ('genesis-provided-franka-1000.png', 'Genesis World', 'Franka / step 1000', 'GPU replay / offscreen rendering'),
    ('instinct-provided-libero.png', 'Instinct Sim', 'LIBERO spatial task 0', 'Actual GPU camera observation'),
    ('fluidlab-provided-actual-particles.png', 'FluidLab', 'MixingEnv / forward simulation', 'Recorded GPU particle state'),
    ('incflo-provided-actual-field.png', 'AMReX incflo', '2D lid-driven cavity', 'Recorded GPU velocity field'),
    ('gsplat-provided-garden.png', 'GSplat', 'Garden fixture / forward rasterization', 'GPU fixture rendering / untrained'),
    ('genesis-provided-sph-0100.png', 'Genesis World SPH', 'SPH / rigid coupling / step 100', 'GPU replay / offscreen rendering'),
]


def build(source, output):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    import matplotlib.image as mpimg
    output.mkdir(parents=True, exist_ok=True)
    manifest = []
    for filename, title, scene, kind in SCENES:
        data = (source / filename).read_bytes()
        shutil.copyfile(source / filename, output / filename)
        manifest.append(dict(file=filename, sha256=hashlib.sha256(data).hexdigest(),
                             simulator=title, scene=scene, kind=kind))
    fig = plt.figure(figsize=(18, 10.8), dpi=100, facecolor='#101b2a')
    fig.text(.025, .958, 'SIMULATION ON AMD INSTINCT MI355X', color='white', fontsize=23, weight='bold')
    fig.text(.025, .922, 'Recorded scene replays, camera observations and GPU state visualizations',
             color='#b5c7d9', fontsize=12)
    for i, row in enumerate(manifest[:6]):
        left = .025 + (i % 3) * .322
        bottom = .49 - (i // 3) * .43
        ax = fig.add_axes([left, bottom, .305, .33])
        ax.imshow(mpimg.imread(output / row['file']), interpolation='nearest', aspect='equal')
        ax.set_axis_off()
        fig.text(left, bottom + .357, row['simulator'], color='white', fontsize=17, weight='bold')
        fig.text(left, bottom + .334, row['scene'], color='#b5c7d9', fontsize=11)
        fig.text(left, bottom - .02, row['kind'], color='#b5c7d9', fontsize=9)
    fig.savefig(output / 'mi355x-simulator-gallery.png', dpi=100, facecolor=fig.get_facecolor())
    plt.close(fig)
    manifest = dict(scope='Actual benchmark scene outputs; see docs/benchmark-gallery.md for capture scope',
                    layout='3 columns by 2 rows; first six entries', captures=manifest)
    (output / 'captures.json').write_text(json.dumps(manifest, indent=2) + '\n', encoding='utf-8')
    print('Built hero figure and copied seven unchanged source images')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    root = Path(__file__).resolve().parents[1]
    parser.add_argument('--source-dir', type=Path, default=root / 'report/images')
    parser.add_argument('--output-dir', type=Path, default=root / 'assets/readme')
    args = parser.parse_args()
    build(args.source_dir, args.output_dir)
