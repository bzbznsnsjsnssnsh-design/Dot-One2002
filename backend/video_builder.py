import asyncio
import os
import tempfile
from pathlib import Path


async def build_video(
    page_paths: list[str],
    tts_results: list[tuple[int, str, float]],
    output_dir: str,
    progress_callback=None,
) -> str:
    out_dir = Path(output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    segments_dir = out_dir / "segments"
    segments_dir.mkdir(exist_ok=True)

    segment_files = []
    total = len(tts_results)

    for i, (idx, tts_path, duration) in enumerate(tts_results):
        if idx >= len(page_paths):
            continue
        page_path = page_paths[idx]
        seg_out = str(segments_dir / f"seg_{i:03d}.mp4")

        cmd = [
            "ffmpeg", "-y",
            "-loop", "1",
            "-i", page_path,
            "-i", tts_path,
            "-c:v", "libx264",
            "-tune", "stillimage",
            "-c:a", "aac",
            "-b:a", "192k",
            "-pix_fmt", "yuv420p",
            "-shortest",
            "-vf", "scale=1080:1920:force_original_aspect_ratio=decrease,pad=1080:1920:(ow-iw)/2:(oh-ih)/2:black",
            seg_out,
        ]

        proc = await asyncio.create_subprocess_exec(
            *cmd,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        await proc.communicate()

        if os.path.exists(seg_out):
            segment_files.append(seg_out)

        if progress_callback:
            pct = int(70 + (i + 1) / total * 25)
            await progress_callback(pct, f"بناء المقطع {i+1}/{total}...")

    if not segment_files:
        raise ValueError("لم يتم إنشاء أي مقاطع فيديو")

    concat_list = out_dir / "concat.txt"
    with open(concat_list, "w") as f:
        for seg in segment_files:
            f.write(f"file '{seg}'\n")

    final_output = str(out_dir / "summary.mp4")
    cmd = [
        "ffmpeg", "-y",
        "-f", "concat",
        "-safe", "0",
        "-i", str(concat_list),
        "-c", "copy",
        final_output,
    ]

    proc = await asyncio.create_subprocess_exec(
        *cmd,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )
    await proc.communicate()

    if progress_callback:
        await progress_callback(98, "اكتمل الفيديو")

    for seg in segment_files:
        try:
            os.remove(seg)
        except Exception:
            pass

    return final_output
