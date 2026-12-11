# Benchmark scene gallery

These images were saved from MI355X benchmark scene replays, camera observations
or recorded GPU state. They show the supplied workloads used in the measurements.
The [benchmark settings](benchmark-parameters.md) and
[engine benchmark recipes](benchmark-recipes.md) define the timed workloads.

![Six MI355X workloads: MuJoCo MJWarp, Genesis, Instinct Sim, FluidLab, incflo and GSplat](../assets/readme/mi355x-simulator-gallery.png)

## MuJoCo MJWarp: Humanoid

![Humanoid at step 100](../assets/readme/mujoco-actual-humanoid-0100.png)

The same Humanoid XML, keyframe and zero controls as the benchmark, replayed with
one MJWarp HIP world at step 100 (t=0.5 s). GPU state was read back for MuJoCo
offscreen rendering. This is an MJWarp capture; no separate MJX screenshot is
available. Capture work was excluded from throughput timing.

[GPU recipe](../recipes/mujoco/README.md) ·
[Capture adapter](../tools/capture/capture_actual.py)

## Genesis World: Franka and SPH coupling

![Franka GPU replay at step 1000](../assets/readme/genesis-provided-franka-1000.png)

The supplied `single_franka_envs.py` scene at step 1000.

![SPH and rigid-cube coupling at step 100](../assets/readme/genesis-provided-sph-0100.png)

The supplied `sph_rigid.py` liquid and rigid-cube coupling scene at step 100.
Both images came from GPU scene replays with offscreen cameras. Capture rendering
was separate from throughput timing.

[GPU recipe](../recipes/genesis/README.md) ·
[Capture adapter](../recipes/genesis/benchmarks/capture_provided_genesis.py)

## Instinct Sim: LIBERO spatial task 0

![LIBERO task 0 camera observation](../assets/readme/instinct-provided-libero.png)

Actual GPU camera observation for
`pick_up_the_black_bowl_between_the_plate_and_the_ramekin_and_place_it_on_the_plate`.
The source PNG retains its small native resolution. Instinct's measured
`env.step` includes physics, control, camera rendering and host observation work;
saving this image is a separate documentation step.

[GPU recipe](../recipes/instinct/README.md)

## FluidLab: MixingEnv particle state

![MixingEnv recorded GPU particle state](../assets/readme/fluidlab-provided-actual-particles.png)

Postprocessed GPU particle positions and speeds after 100 steps, with 86,527
particles. This is a state visualization, not a FluidLab camera rendering.
The benchmark covers forward simulation only. Plotting was outside timing.

[Measurement scope](../recipes/fluidlab/README.md) ·
[Capture adapter](../recipes/fluidlab/benchmarks/capture_provided_fluidlab.py)

## AMReX incflo: lid-driven cavity

![Recorded cavity velocity magnitude and streamlines](../assets/readme/incflo-provided-actual-field.png)

Velocity magnitude and streamlines from the supplied cavity's actual GPU result
after 50 steps. This figure postprocesses recorded field data; it is not a camera
image. Export and plotting were outside throughput timing.

[GPU recipe](../recipes/incflo/README.md) ·
[Field export adapter](../tools/capture/export_incflo_field.py)

## GSplat: garden fixture

![Actual GSplat garden fixture output](../assets/readme/gsplat-provided-garden.png)

Actual MI355X rendering from the supplied `assets/test_garden.npz` fixture and
official helper initialization. Positions and colors come from the supplied
asset; scale, rotation and opacity use helper defaults. This image does not show
the quality of a trained checkpoint. The benchmark measures forward rasterization;
image saving and host readback were excluded.

[Rendering benchmark recipe](../recipes/gsplat/README.md)

## Provenance and figure generation

The [capture manifest](../assets/readme/captures.json) identifies each selected
source image and its SHA-256. Published individual PNGs are byte-identical copies
of the saved captures. The hero places the first six images in three columns and
two rows, with labels and preserved aspect ratios. It uses no generated scene
content, cropping or image enhancement. The small Instinct camera image is shown
with nearest-neighbor scaling.

Rebuild the hero from the published PNGs without a GPU:

```bash
uv run --python 3.12 --with matplotlib python tools/build_readme_gallery.py \
  --source-dir assets/readme --output-dir /path/to/gallery-output
```

The tool also accepts the local `report/images` directory as input. Re-running the
simulation capture adapters requires the engine runtime and assets described in
the recipes. Chrono, nekRS and Taichi have throughput results but no scene images
in this selection. See [LICENSES.md](../LICENSES.md) for engine and asset notices.
