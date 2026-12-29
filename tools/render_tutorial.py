"""Render a caption-ready walkthrough from real CLI output and runner frames."""

import argparse
from pathlib import Path
import shlex
import subprocess
import sys
from tempfile import TemporaryDirectory

from PIL import Image, ImageDraw, ImageFont

from runnerkit.archive import from_zip


ROOT = Path(__file__).resolve().parents[1]
SIZE = (1280, 720)
FFMPEG = ("ffmpeg", "-hide_banner", "-loglevel", "error", "-y")


def command_output(arguments: list[str], directory: Path) -> list[str]:
    # Only the fixed CLI invocations in main() are used, with no shell.
    result = subprocess.run(  # noqa: S603
        [sys.executable, "-m", "runnerkit.cli", *arguments],
        cwd=directory,
        text=True,
        check=True,
        capture_output=True,
    )
    return ["$ runnerkit " + shlex.join(arguments), *result.stdout.splitlines()]


def run_ffmpeg(*args: str) -> None:
    # Use the local ffmpeg with a fixed argument layout and no shell.
    subprocess.run([*FFMPEG, *args], check=True)  # noqa: S603


def panel(
    destination: Path,
    title: str,
    description: str,
    lines: list[str],
    ui_font: Path,
    mono_font: Path,
    with_runner: bool = False,
) -> None:
    image = Image.new("RGB", SIZE, "#211b19")
    draw = ImageDraw.Draw(image)
    draw.rectangle((0, 0, SIZE[0], 12), fill="#e9914b")
    big = ImageFont.truetype(str(ui_font), 58)
    body = ImageFont.truetype(str(ui_font), 28)
    small = ImageFont.truetype(str(ui_font), 22)
    mono = ImageFont.truetype(str(mono_font), 19)
    draw.text((84, 64), "RUNCAT RUNNER KIT", fill="#f5b681", font=small)
    draw.text((80, 135), title, fill="#fff5e8", font=big)
    draw.text((84, 234), description, fill="#ebd8c8", font=body)
    if lines:
        box_end = 874 if with_runner else 1194
        draw.rounded_rectangle((84, 311, box_end, 602), radius=13, fill="#332922", outline="#60483a")
        y = 346
        for line in lines:
            parts = [line]
            if line.startswith("$ ") and " --duration " in line:
                command, duration = line.split(" --duration ", 1)
                parts = [command + " " + chr(92), "    --duration " + duration]
            for part in parts:
                draw.text((106, y), part, fill="#fff0d2", font=mono)
                y += 34
    if with_runner:
        draw.rounded_rectangle((923, 306, 1192, 574), radius=20, fill="#f6e8d5")
        draw.text((970, 586), "36 × 36 · 24 frames", fill="#f5b681", font=mono)
    image.save(destination)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output_dir", type=Path)
    parser.add_argument("--ui-font", type=Path, default=Path("/System/Library/Fonts/Hiragino Sans GB.ttc"))
    parser.add_argument("--mono-font", type=Path, default=Path("/System/Library/Fonts/Monaco.ttf"))
    args = parser.parse_args()
    output = args.output_dir.resolve()
    output.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory() as tmp:
        work = Path(tmp)
        sample = ROOT / "examples/lens-monk-run.zip"
        archive = work / "lens-monk-run.zip"
        archive.write_bytes(sample.read_bytes())
        (work / "preview.png").write_bytes((ROOT / "docs/media/lens-monk-preview.png").read_bytes())
        check = command_output(["check", "lens-monk-run.zip", "--preview", "preview.png"], work)
        gallery = command_output(["gallery", "lens-monk-run.zip", "lens-monk-run", "--duration", "32"], work)
        package = command_output(["pack", "lens-monk-run", "import.zip"], work)
        scenes = (
            (5, "制作你的菜单栏跑者", "以「镜僧跑步」为例，走完校验、打包和导入。", [], True),
            (9, "校验帧与预览", "检查画布尺寸、帧数、顺序和预览时长。", check, False),
            (11, "导出 Gallery 目录和 ZIP", "同一组帧生成投稿目录与可导入的 ZIP。", [*gallery, *package], False),
            (9, "把跑者导入 RunCat Neo", "在应用里选择「从 ZIP 导入」，然后选中 import.zip。", [
                "Settings → Runner → Add Custom Runner",
                "         → Import from ZIP → import.zip",
            ], True),
            (5, "下载样例与工具", "官网提供安装包、绘制源码和 SHA-256 校验和。", [
                "frankonxy.github.io/runcat-runner-kit/"
            ], True),
        )
        frames = from_zip(sample).images
        for index, frame in enumerate(frames):
            frame.save(work / f"frame-{index:02d}.png")

        manifest = []
        for index, (duration, title, sub, lines, animated) in enumerate(scenes):
            card = work / f"card-{index}.png"
            clip = work / f"clip-{index}.mp4"
            panel(card, title, sub, lines, args.ui_font, args.mono_font, animated)
            flags = ["-loop", "1", "-framerate", "30", "-i", str(card)]
            if animated:
                flags += ["-loop", "1", "-framerate", "125/4", "-i", str(work / "frame-%02d.png"),
                          "-filter_complex", "[1:v]scale=216:216:flags=neighbor[s];[0:v][s]overlay=949:332"]
            run_ffmpeg(*flags, "-t", str(duration), "-r", "30", "-an",
                       "-c:v", "libx264", "-preset", "veryfast", "-crf", "19",
                       "-pix_fmt", "yuv420p", str(clip))
            manifest.append(f"file {clip.name}")
        cuts = work / "cuts.txt"
        cuts.write_text("\n".join(manifest) + "\n", encoding="utf-8")
        video = output / "tutorial.mp4"
        run_ffmpeg("-f", "concat", "-safe", "0", "-i", str(cuts), "-c", "copy",
                   "-movflags", "+faststart", str(video))
        run_ffmpeg("-ss", "0.5", "-i", str(video), "-frames:v", "1", str(output / "tutorial-poster.jpg"))


if __name__ == "__main__":
    main()
