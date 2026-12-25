"""Render signed film, score and matching gallery stills with no stock assets."""

import argparse
import os
from pathlib import Path
import subprocess
import tempfile
import time

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

from renderer import Render
from scenes import DURATION
from score import save_score

AUTHOR = "Fear1ess Amb1t1on Productions"
TITLE = "The Aurora Passage"
YEAR = 2026
SYSTEM_SCRIPT = Path("/usr/share/fonts/opentype/urw-base35/Z003-MediumItalic.otf")
CAVEAT = Path("/usr/share/fonts/truetype/artifacts/caveat/Caveat_700Bold.ttf")
SCRIPT = Path(os.environ.get("ATLAS_SCRIPT_FONT", str(SYSTEM_SCRIPT if SYSTEM_SCRIPT.exists() else CAVEAT)))
SERIF = Path(os.environ.get("ATLAS_TITLE_FONT",
                           "/usr/share/fonts/truetype/artifacts/cormorant-garamond/CormorantGaramond_400Regular.ttf"))
MONO = Path(os.environ.get("ATLAS_MONO_FONT",
                           "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"))


def make_stamp(width, height):
    unit = width / 1280
    signature = ImageFont.truetype(str(SCRIPT), round(43 * unit))
    small = ImageFont.truetype(str(MONO), round(13 * unit))
    x, y = np.meshgrid(np.linspace(0., 1., width), np.linspace(0., 1., height))
    opacity = Image.fromarray((139. * np.clip((x - .43) / .55, 0., 1.)
                               * np.clip((y - .78) / .21, 0., 1.)).astype(np.uint8))
    stamp = Image.new("RGBA", (width, height), (4, 8, 23, 0))
    stamp.putalpha(opacity)
    mask = Image.new("L", (width, height))
    origin = (round(width - 40 * unit), round(height - 48 * unit))
    caption = (origin[0] - round(4 * unit), round(height - 27 * unit))
    shadow = ImageDraw.Draw(mask)
    shadow.text(origin, AUTHOR, font=signature, anchor="rs", fill=238, stroke_width=round(2.1 * unit))
    shadow.text(caption, f"© {YEAR}", font=small, anchor="rs", fill=210, stroke_width=round(unit))
    softened = Image.new("RGBA", stamp.size, (7, 11, 24, 0))
    softened.putalpha(mask.filter(ImageFilter.GaussianBlur(2.5 * unit)))
    stamp = Image.alpha_composite(stamp, softened)
    ink = ImageDraw.Draw(stamp)
    ink.text(origin, AUTHOR, font=signature, anchor="rs", fill=(255, 246, 224, 255))
    ink.text(caption, f"© {YEAR}", font=small, anchor="rs", fill=(245, 225, 206, 244))
    return stamp


def tracked(draw, text, anchor, font, tracking, color):
    x, y = anchor
    for letter in text:
        draw.text((round(x), y), letter, font=font, fill=color)
        x += font.getlength(letter) + tracking


def make_title(width, height):
    unit = width / 1280
    serif = ImageFont.truetype(str(SERIF if SERIF.exists() else "/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf"),
                             round(62 * unit))
    mono = ImageFont.truetype(str(MONO), round(12 * unit))
    title = Image.new("RGBA", (width, height))
    draw = ImageDraw.Draw(title)
    x, y = round(.074 * width), round(.69 * height)
    draw.line((x, y, x + round(32 * unit), y), fill=(255, 192, 143, 242), width=max(1, round(unit)))
    tracked(draw, "CINEMATIC ATLAS", (x + round(43 * unit), y - round(7 * unit)), mono,
            3.0 * unit, (255, 224, 186, 255))
    draw.text((x, y + round(12 * unit)), TITLE, font=serif, fill=(255, 245, 226, 255),
              stroke_width=max(1, round(unit)), stroke_fill=(24, 17, 39, 135))
    return title


def signed(frame, stamp, title=None, title_opacity=0.):
    signed_frame = Image.alpha_composite(frame.convert("RGBA"), stamp)
    if title is not None and title_opacity > 0.:
        layer = title.copy()
        layer.putalpha(layer.getchannel("A").point(lambda value: round(value * title_opacity)))
        signed_frame = Image.alpha_composite(signed_frame, layer)
    return signed_frame.convert("RGB")


def smoothstep(a, b, t):
    value = max(0., min(1., (t - a) / (b - a)))
    return value * value * (3. - 2. * value)


def lit_frame(renderer, second):
    frame = Image.fromarray(renderer.frame(second))
    # Let sea fog bridge each cut while keeping its original sound and chapter time.
    for cut in (7.5, 15.):
        if cut - .36 < second < cut + .36:
            outgoing = frame if second < cut else Image.fromarray(renderer.frame(cut - 1. / 48.))
            incoming = frame if second >= cut else Image.fromarray(renderer.frame(cut))
            frame = Image.blend(outgoing, incoming, smoothstep(cut - .36, cut + .36, second))
            break
    bloom_size = (max(1, frame.width // 4), max(1, frame.height // 4))
    highlights = frame.resize(bloom_size, Image.Resampling.BOX).point(
        lambda value: max(0, round((value - 145) * .61)))
    glow = highlights.filter(ImageFilter.GaussianBlur(max(1., frame.width / 270.)))
    glow = glow.resize(frame.size, Image.Resampling.BILINEAR)
    return ImageChops.screen(frame, glow)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="Folder for the finished MP4 and three WebP frames")
    parser.add_argument("--width", type=int, default=1600)
    parser.add_argument("--height", type=int, default=900)
    parser.add_argument("--fps", type=int, default=24)
    parser.add_argument("--stills", action="store_true", help="Render gallery stills and omit the film")
    parser.add_argument("--sample", type=float, help="Render one signed sample PNG at the given second")
    args = parser.parse_args()
    if min(args.width, args.height, args.fps) <= 0 or args.width % 2 or args.height % 2:
        parser.error("Use positive, even frame dimensions and a positive frame rate.")
    if args.sample is not None and not 0. <= args.sample < DURATION:
        parser.error(f"The sample timestamp must fall between 0 and {DURATION} seconds.")

    args.output.mkdir(parents=True, exist_ok=True)
    width, height, fps = args.width, args.height, args.fps
    renderer = Render(width, height)
    stamp = make_stamp(width, height)
    title = make_title(width, height)
    if args.sample is not None:
        signed(lit_frame(renderer, args.sample), stamp, title, float(.65 < args.sample < 3.65)).save(
            args.output / "sample.png")
        return

    for name, second in (("ember-coast", 4.65), ("jade-narrows", 10.8), ("aurora-passage", 20.9),
                         ("passage-film", 16.5)):
        signed(lit_frame(renderer, second), stamp).save(args.output / f"{name}.webp", quality=88, method=6)
    if args.stills:
        return

    with tempfile.TemporaryDirectory(prefix="aurora-passage-") as temp:
        score = Path(temp) / "score.wav"
        save_score(score, DURATION)
        final = args.output / "The-Aurora-Passage.mp4"
        staging = args.output / ".aurora-passage-rendering.mp4"
        command = [
            "ffmpeg", "-hide_banner", "-loglevel", "warning", "-y", "-f", "rawvideo",
            "-pixel_format", "rgb24", "-video_size", f"{width}x{height}", "-framerate", str(fps),
            "-i", "pipe:0", "-i", str(score), "-c:v", "libx264", "-preset", "fast", "-crf", "20",
            "-maxrate", "3200k", "-bufsize", "3200k",
            "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart",
            "-metadata", f"title={TITLE}", "-metadata", f"artist={AUTHOR}",
            "-metadata", f"copyright=© {YEAR} {AUTHOR}", "-shortest", str(staging),
        ]
        started = time.monotonic()
        with subprocess.Popen(command, stdin=subprocess.PIPE) as ffmpeg:
            assert ffmpeg.stdin is not None
            for frame in range(round(DURATION * fps)):
                second = frame / fps
                opacity = smoothstep(.36, .98, second) * (1. - smoothstep(3.20, 4.15, second))
                image = signed(lit_frame(renderer, second), stamp, title, opacity)
                ffmpeg.stdin.write(image.tobytes())
                if frame % (fps * 4) == 0:
                    print(f"{second:05.2f}s rendered in {time.monotonic() - started:.1f}s", flush=True)
            ffmpeg.stdin.close()
            if ffmpeg.wait():
                raise RuntimeError("FFmpeg did not finish encoding the film.")
        staging.replace(final)


if __name__ == "__main__":
    main()
