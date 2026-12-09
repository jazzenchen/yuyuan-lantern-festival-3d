#!/usr/bin/env python3
"""
render_colab.py — Self-Contained Production Headless GPU Renderer for Google Colab
(Blender 5.2.0 LTS on Linux NVIDIA T4 / L4 / A100 / H100, with automatic
OPTIX -> CUDA -> METAL -> CPU fallback).

Requires ONLY `shanghai_yuyuan_lantern_festival.blend` and this script on Colab
(zero external repo imports needed!).

Examples:
  # Dry-run health & GPU check:
  blender --background shanghai_yuyuan_lantern_festival.blend --python render_colab.py -- --dry-run

  # Render all 7 hero cameras in 4K at 192 samples (16-bit PNG):
  blender --background shanghai_yuyuan_lantern_festival.blend --python render_colab.py -- \
    --res 4k --samples 192 --cameras all --output ./outputs

  # Render 180-frame Cam_08_Flythrough animation & encode MP4 via ffmpeg:
  blender --background shanghai_yuyuan_lantern_festival.blend --python render_colab.py -- \
    --animation --res 1080p --samples 64 --fps 30 --resume --output ./outputs
"""

from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
import time
from pathlib import Path
from typing import List, Tuple

import bpy

RES_PRESETS = {
    "4k": (3840, 2160),
    "2k": (2560, 1440),
    "1440p": (2560, 1440),
    "1080p": (1920, 1080),
    "720p": (1280, 720),
    "480p": (854, 480),
}

HERO_CAMERAS: List[str] = [
    "Cam_01_Huxinting_NineTurn_Hero",
    "Cam_02_Central_Plaza_MainLantern",
    "Cam_03_Ninghui_FishDragon_Alley",
    "Cam_04_Aerial_Lantern_Sea_Overview",
    "Cam_05_Bridge_Crowd_POV",
    "Cam_06_Gold_Plaza_Wonderland",
    "Cam_07_TopDown_NineTurn_Crowd",
]

FLYTHROUGH_CAMERA = "Cam_08_Flythrough"
FPV_CAMERA = "Cam_19_Living30s_FPV"


def parse_args():
    argv = sys.argv
    if "--" in argv:
        argv = argv[argv.index("--") + 1 :]
    else:
        argv = []

    parser = argparse.ArgumentParser(
        description="Standalone Google Colab Cycles GPU renderer for Shanghai Yuyuan Lantern Festival (Blender 5.2.0 LTS)"
    )
    parser.add_argument("--res", default="4k", help="4k, 2k, 1440p, 1080p, 720p, 480p, or WxH (default: 4k)")
    parser.add_argument("--samples", type=int, default=None, help="Cycles samples (default: 192 stills, 64 animation)")
    parser.add_argument("--cameras", default="all", help="'all' or comma-separated hero camera names")
    parser.add_argument("--format", default="PNG", choices=["PNG", "OPEN_EXR"], help="Output format (default: PNG 16-bit)")
    parser.add_argument("--output", default="./renders", help="Output directory")
    parser.add_argument("--exposure", type=float, default=None, help="Optional AgX exposure override")
    parser.add_argument("--animation", "--fpv", dest="animation", action="store_true", help="Render FPV/animation (active camera by default) & encode MP4")
    parser.add_argument("--camera", default=None, help="Animation camera name (default: scene active camera, e.g. Cam_18_WholeYuyuan_FPV)")
    parser.add_argument("--frame-start", type=int, default=1, help="Animation start frame (default: 1)")
    parser.add_argument("--frame-end", type=int, default=None, help="Animation end frame (default: camera/scene frame_end, e.g. 816)")
    parser.add_argument("--fps", type=int, default=24, help="Video FPS (default: 24)")
    parser.add_argument("--motion-blur", action="store_true", help="Force Cycles physical motion blur (auto-enabled for FPV/Tour cameras)")
    parser.add_argument("--shutter", type=float, default=None, help="Cycles motion blur shutter (default: camera custom shutter, e.g. 0.25 for Cam_18)")
    parser.add_argument("--audio", default=None, help="Optional stereo WAV soundtrack to mux into the output MP4")
    parser.add_argument("--min-samples", type=int, default=16, help="Adaptive sampling minimum floor (default: 16)")
    parser.add_argument("--resume", action="store_true", help="Skip already-rendered frames in --animation mode")
    parser.add_argument("--dry-run", action="store_true", help="Audit GPU, packed assets & cameras without rendering")
    return parser.parse_args(argv)


def parse_resolution(res_str: str) -> Tuple[int, int]:
    key = res_str.lower().strip()
    if key in RES_PRESETS:
        return RES_PRESETS[key]
    if "x" in key:
        w, h = key.split("x", 1)
        return (int(w), int(h))
    raise ValueError(f"Unsupported resolution '{res_str}'. Use 4k, 2k, 1080p, 720p, or WxH.")


def configure_cycles_gpu(scene, samples: int, adaptive_threshold: float = 0.015, min_samples: int = 16, is_anim: bool = False):
    """Auto-detect optimal Cycles backend: OPTIX -> CUDA -> METAL -> CPU."""
    scene.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons["cycles"].preferences

    selected_backend = "CPU"
    selected_devices: List[str] = []

    for backend in ("OPTIX", "CUDA", "METAL"):
        try:
            prefs.compute_device_type = backend
            prefs.get_devices()
            matching = [d for d in prefs.devices if d.type == backend]
            if matching:
                for d in prefs.devices:
                    d.use = (d.type == backend)
                scene.cycles.device = "GPU"
                selected_backend = backend
                selected_devices = [d.name for d in matching]
                break
        except Exception:
            continue

    if selected_backend == "CPU":
        try:
            prefs.compute_device_type = "NONE"
        except Exception:
            pass
        scene.cycles.device = "CPU"
        selected_devices = ["CPU"]

    scene.cycles.samples = int(samples)
    scene.cycles.use_animated_seed = False
    scene.cycles.seed = 42
    if hasattr(scene.cycles, "use_light_tree"):
        scene.cycles.use_light_tree = True
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = float(adaptive_threshold)
    if hasattr(scene.cycles, "adaptive_min_samples"):
        scene.cycles.adaptive_min_samples = min(int(samples), max(1, int(min_samples)))

    scene.cycles.use_denoising = True
    scene.cycles.denoiser = "OPENIMAGEDENOISE"
    scene.cycles.denoising_input_passes = "RGB_ALBEDO_NORMAL"
    if hasattr(scene.cycles, "denoising_prefilter"):
        scene.cycles.denoising_prefilter = "ACCURATE"
    if hasattr(scene.cycles, "denoising_use_gpu"):
        scene.cycles.denoising_use_gpu = (selected_backend in ("OPTIX", "CUDA", "METAL"))

    dev_str = " ".join(selected_devices).upper()
    high_vram = any(k in dev_str for k in ("G4", "RTX PRO", "L4", "A100", "H100", "H200", "4090", "5090", "6000"))
    if hasattr(scene.cycles, "use_auto_tile"):
        if high_vram:
            scene.cycles.use_auto_tile = False
        else:
            scene.cycles.use_auto_tile = True
            scene.cycles.tile_size = 2048

    scene.cycles.max_bounces = 6 if is_anim else 8
    scene.cycles.diffuse_bounces = 3
    scene.cycles.glossy_bounces = 3 if is_anim else 4
    scene.cycles.transmission_bounces = 4 if is_anim else 6
    scene.cycles.volume_bounces = 0
    scene.cycles.transparent_max_bounces = 8
    scene.cycles.sample_clamp_direct = 10.0
    scene.cycles.sample_clamp_indirect = 4.5

    if hasattr(scene.render, "use_persistent_data"):
        scene.render.use_persistent_data = True

    print(f"[render_colab] Backend : {selected_backend} ({selected_devices})")
    print(f"[render_colab] Samples : {samples} (adaptive={adaptive_threshold}, OIDN RGB_ALBEDO_NORMAL)")
    return selected_backend, selected_devices


def scale_compositor_vignette(scene, w: int, h: int) -> None:
    ng = getattr(scene, "compositing_node_group", None)
    if ng is None:
        return
    for node in ng.nodes:
        if node.bl_idname == "CompositorNodeBlur":
            node.inputs["Size"].default_value = (max(640, w) * 0.16, max(360, h) * 0.16)


def print_dry_run_report(scene) -> None:
    libs = [lib.filepath for lib in bpy.data.libraries]
    unpacked = [
        img.name
        for img in bpy.data.images
        if img.packed_file is None and img.source in ("FILE", "GENERATED") and img.name != "Render Result"
    ]
    cams = sorted(o.name for o in bpy.data.objects if o.type == "CAMERA")
    print("\n" + "=" * 68)
    print("  YUYUAN LANTERN FESTIVAL — COLAB DRY-RUN AUDIT")
    print("=" * 68)
    print(f"  Objects       : {len(bpy.data.objects):,}")
    print(f"  Materials     : {len(bpy.data.materials):,}")
    print(f"  Images        : {len(bpy.data.images)} (unpacked={len(unpacked)})")
    print(f"  External Libs : {len(libs)} (must be 0)")
    print(f"  World         : {scene.world.name if scene.world else None}")
    print(f"  Compositor    : {scene.compositing_node_group.name if getattr(scene, 'compositing_node_group', None) else None}")
    print(f"  Active Camera : {scene.camera.name if scene.camera else None} ({scene.frame_start}..{scene.frame_end} @ {scene.render.fps}fps)")
    print(f"  Cameras ({len(cams)})  : {cams}")
    print("=" * 68 + "\n")
    if libs or unpacked:
        print(f"[render_colab] WARNING: Portability check issues! libs={libs}, unpacked={unpacked}")
    else:
        print("[render_colab] Portability check PASSED (100% self-contained .blend).")


def render_animation(scene, args, out_dir: Path, w: int, h: int) -> None:
    if args.camera:
        cam_obj = bpy.data.objects.get(args.camera)
    else:
        cam_obj = scene.camera or bpy.data.objects.get(FPV_CAMERA) or bpy.data.objects.get(FLYTHROUGH_CAMERA)
    if cam_obj is None:
        raise RuntimeError(f"Animation camera '{args.camera}' not found in .blend!")

    scene.camera = cam_obj
    cname_u = cam_obj.name.upper()
    is_cinematic = ("FPV" in cname_u) or ("TOUR" in cname_u) or ("fpv_motion_blur_shutter" in cam_obj)
    frame_start = int(args.frame_start)
    frame_end = int(args.frame_end) if args.frame_end is not None else int(cam_obj.get("fpv_frame_end", scene.frame_end))
    shutter = (
        float(args.shutter)
        if args.shutter is not None
        else float(
            cam_obj.get(
                "fpv_motion_blur_shutter",
                scene.render.motion_blur_shutter if scene.render.use_motion_blur else (0.28 if "CLAUDE" in cname_u else 0.25 if "TOUR" in cname_u else 0.5),
            )
        )
    )

    scene.render.fps = int(args.fps)
    scene.render.use_motion_blur = bool(args.motion_blur or is_cinematic)
    if scene.render.use_motion_blur:
        scene.render.motion_blur_shutter = shutter
        if hasattr(scene.cycles, "motion_blur_position"):
            scene.cycles.motion_blur_position = "CENTER"
    frames_dir = out_dir / f"{cam_obj.name.lower()}_frames"
    frames_dir.mkdir(parents=True, exist_ok=True)
    print(
        f"[render_colab] Animation: cam={cam_obj.name}, frames={frame_start}..{frame_end} @ {args.fps}fps, "
        f"motion_blur={scene.render.use_motion_blur} (shutter={shutter})"
    )

    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.image_settings.color_depth = "8"

    t_start = time.time()
    for fr in range(frame_start, frame_end + 1):
        frame_path = frames_dir / f"frame_{fr:04d}.png"
        if args.resume and frame_path.exists() and frame_path.stat().st_size > 1024:
            print(f"[render_colab] Resume skip frame {fr:04d}")
            continue
        scene.frame_set(fr)
        scene.render.filepath = str(frame_path)
        t0 = time.time()
        bpy.ops.render.render(write_still=True)
        print(f"[render_colab] Frame {fr:04d}/{frame_end:04d} rendered in {time.time() - t0:.1f}s")

    print(f"[render_colab] Animation frames finished in {time.time() - t_start:.1f}s")

    ffmpeg = shutil.which("ffmpeg")
    if ffmpeg:
        mp4_path = out_dir / f"{cam_obj.name.lower()}_{w}x{h}_{args.fps}fps.mp4"
        cmd = [
            ffmpeg,
            "-y",
            "-framerate",
            str(args.fps),
            "-start_number",
            str(frame_start),
            "-i",
            str(frames_dir / "frame_%04d.png"),
        ]
        if args.audio and Path(args.audio).exists():
            cmd += ["-i", str(Path(args.audio).resolve())]
        cmd += [
            "-c:v",
            "libx264",
            "-preset",
            "slow",
            "-crf",
            "17",
            "-pix_fmt",
            "yuv420p",
        ]
        if args.audio and Path(args.audio).exists():
            cmd += ["-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2", "-shortest"]
        cmd += ["-movflags", "+faststart", str(mp4_path)]
        print(f"[render_colab] Encoding MP4: {' '.join(cmd)}")
        subprocess.run(cmd, check=True)
        print(f"[render_colab] Encoded MP4 -> {mp4_path}")
    else:
        print("[render_colab] ffmpeg not found; PNG sequence saved in", frames_dir)


def main():
    args = parse_args()
    w, h = parse_resolution(args.res)
    samples = args.samples if args.samples is not None else (64 if args.animation else 192)
    out_dir = Path(args.output).resolve()

    scene = bpy.context.scene
    scene.render.resolution_x = w
    scene.render.resolution_y = h
    scene.render.resolution_percentage = 100
    if args.exposure is not None:
        scene.view_settings.exposure = float(args.exposure)
    scale_compositor_vignette(scene, w, h)

    configure_cycles_gpu(
        scene,
        samples=samples,
        adaptive_threshold=0.02 if args.animation else 0.015,
        min_samples=args.min_samples,
        is_anim=args.animation,
    )

    if args.dry_run:
        print_dry_run_report(scene)
        return

    out_dir.mkdir(parents=True, exist_ok=True)

    if args.animation:
        render_animation(scene, args, out_dir, w, h)
        return

    if args.format == "OPEN_EXR":
        scene.render.image_settings.file_format = "OPEN_EXR"
        scene.render.image_settings.color_mode = "RGBA"
        scene.render.image_settings.color_depth = "32"
        ext = ".exr"
    else:
        scene.render.image_settings.file_format = "PNG"
        scene.render.image_settings.color_mode = "RGB"
        scene.render.image_settings.color_depth = "16"
        scene.render.image_settings.compression = 15
        ext = ".png"

    if args.cameras.lower() == "all":
        cam_names = [c for c in HERO_CAMERAS if bpy.data.objects.get(c)]
        if not cam_names:
            cam_names = sorted(
                o.name for o in bpy.data.objects
                if o.type == "CAMERA" and "Flythrough" not in o.name
            )
    else:
        cam_names = [c.strip() for c in args.cameras.split(",") if c.strip()]

    t_total = time.time()
    for cam_name in cam_names:
        cam_obj = bpy.data.objects.get(cam_name)
        if cam_obj is None or cam_obj.type != "CAMERA":
            print(f"[render_colab] WARNING: Camera '{cam_name}' not found, skipping.")
            continue
        scene.camera = cam_obj
        out_file = out_dir / f"{cam_name}_{w}x{h}{ext}"
        scene.render.filepath = str(out_file)
        t0 = time.time()
        print(f"[render_colab] Rendering {cam_name} {w}x{h} @ {samples} spp -> {out_file}")
        bpy.ops.render.render(write_still=True)
        print(f"[render_colab] Finished {cam_name} in {time.time() - t0:.1f}s")

    print(f"[render_colab] All renders completed in {time.time() - t_total:.1f}s")


if __name__ == "__main__":
    main()
