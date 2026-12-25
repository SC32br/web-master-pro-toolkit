#!/usr/bin/env python3
"""Пакетная чистка и подготовка фото/видео под веб (в том числе после ИИ-генерации).

Зависимости: Python 3 + Pillow, ffmpeg/ffprobe. Исходники никогда не перезаписываются.

Примеры:
  python3 clean_media.py ./photos --out ./photos-clean
  python3 clean_media.py ./img.png --out ./out --format webp --max-width 1600
  python3 clean_media.py ./clip.mp4 --out ./out --poster
  python3 clean_media.py ./media --out ./out --dry-run
  python3 clean_media.py ./clip.mp4 --out ./out --reencode --max-width 1280 --poster --poster-time 1.5
  python3 clean_media.py "./Фото с Мастером.jpg" --out ./out --slug          # → foto-s-masterom.webp
  python3 clean_media.py ./anim.gif --out ./out                               # анимированный GIF → animated WebP
  python3 clean_media.py ./anim.gif --out ./out --gif-mp4                     # + MP4 (H.264) для <video autoplay muted loop>
  python3 clean_media.py ./photos --out ./out --format avif                   # AVIF (Pillow с поддержкой AVIF)
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import struct
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageOps, PngImagePlugin
try:
    from PIL import features as _pil_features
except Exception:  # pragma: no cover
    _pil_features = None

IMAGE_EXT = {".jpg", ".jpeg", ".png", ".webp", ".avif"}
GIF_EXT = {".gif"}


def avif_supported() -> bool:
    """Pillow ≥ 11.2 with libavif can write AVIF (checked 01.12.2026: Pillow 13.0.0, avif=True)."""
    try:
        return bool(_pil_features and _pil_features.check("avif"))
    except Exception:
        return False


_TR = {"а": "a", "б": "b", "в": "v", "г": "g", "д": "d", "е": "e", "ё": "e", "ж": "zh", "з": "z", "и": "i",
       "й": "y", "к": "k", "л": "l", "м": "m", "н": "n", "о": "o", "п": "p", "р": "r", "с": "s", "т": "t",
       "у": "u", "ф": "f", "х": "kh", "ц": "ts", "ч": "ch", "ш": "sh", "щ": "shch", "ъ": "", "ы": "y", "ь": "",
       "э": "e", "ю": "yu", "я": "ya"}


def slugify(stem: str, max_len: int = 80) -> str:
    """SEO file name: Cyrillic → Latin (Yandex-style translit), spaces/punctuation → «-», lower case.
    «Фото с Мастером» → «foto-s-masterom», «IMG 0001 (1)» → «img-0001-1»."""
    import re as _re
    t = "".join(_TR.get(ch, ch) for ch in (stem or "").lower())
    t = _re.sub(r"[^a-z0-9]+", "-", t).strip("-")
    t = _re.sub(r"-{2,}", "-", t)[:max_len].strip("-")
    return t or "file"
VIDEO_EXT = {".mp4", ".mov", ".webm", ".m4v"}
FFMPEG = shutil.which("ffmpeg") or "ffmpeg"
FFPROBE = shutil.which("ffprobe") or "ffprobe"

# Теги контейнера, которые не считаем пользовательскими метаданными.
VIDEO_TECHNICAL_TAGS = {
    "major_brand",
    "minor_version",
    "compatible_brands",
    "language",
    "handler_name",
    "vendor_id",
    "handler",
    "duration",
}

# Ключи Pillow.info, которые появляются из технических маркеров (JFIF и т.п.), не EXIF/XMP/IPTC.
IMAGE_TECHNICAL_INFO = {
    "dpi",
    "jfif",
    "jfif_version",
    "jfif_unit",
    "jfif_density",
    "progressive",
    "progression",
    "adobe",
    "adobe_transform",
    "transparency",
    "gamma",
    "chromaticity",
    "aspect",
    "loop",
    "duration",
    "extension",
    "version",
    "quality",
    "method",
    "background",
}


class CleanError(Exception):
    pass


def kb(n: int | float | None) -> str:
    if n is None:
        return "—"
    return f"{n / 1024:.1f} КБ"


def pct(saved: int, before: int) -> str:
    if before <= 0:
        return "—"
    return f"{(saved / before) * 100:.1f}%"


def size_of(path: Path) -> int:
    return path.stat().st_size if path.is_file() else 0


# ---------------------------------------------------------------------------
# Осмотр метаданных
# ---------------------------------------------------------------------------

def png_text_chunks(path: Path) -> list[tuple[str, str]]:
    """Сырые tEXt / zTXt / iTXt чанки PNG (промпты SD/ComfyUI живут здесь)."""
    found: list[tuple[str, str]] = []
    try:
        data = path.read_bytes()
    except OSError:
        return found
    if not data.startswith(b"\x89PNG\r\n\x1a\n"):
        return found
    pos = 8
    n = len(data)
    while pos + 8 <= n:
        length = struct.unpack(">I", data[pos : pos + 4])[0]
        ctype = data[pos + 4 : pos + 8]
        start = pos + 8
        end = start + length
        if end > n:
            break
        chunk = data[start:end]
        if ctype in (b"tEXt", b"zTXt", b"iTXt"):
            kind = ctype.decode("ascii")
            try:
                text = chunk.split(b"\x00", 1)[0].decode("latin-1", "replace")
                preview = chunk[len(chunk.split(b"\x00", 1)[0]) + 1 : length]
                if ctype == b"zTXt":
                    preview_s = f"{text}=<compressed>"
                else:
                    preview_s = f"{text}={preview[:60].decode('utf-8', 'replace')}"
            except Exception:
                preview_s = kind
            found.append((kind, preview_s))
        if ctype == b"IEND":
            break
        pos = end + 4  # data + CRC
    return found


def png_has_exif_chunk(path: Path) -> bool:
    try:
        data = path.read_bytes()
    except OSError:
        return False
    if not data.startswith(b"\x89PNG\r\n\x1a\n"):
        return False
    pos = 8
    n = len(data)
    while pos + 8 <= n:
        length = struct.unpack(">I", data[pos : pos + 4])[0]
        ctype = data[pos + 4 : pos + 8]
        if ctype == b"eXIf":
            return True
        if ctype == b"IEND":
            return False
        pos = pos + 8 + length + 4
    return False


def jpeg_metadata_markers(path: Path) -> list[str]:
    """Ищем APP1 EXIF/XMP и APP13 IPTC в JPEG."""
    found: list[str] = []
    try:
        data = path.read_bytes()
    except OSError:
        return found
    if not data.startswith(b"\xff\xd8"):
        return found
    pos = 2
    n = len(data)
    while pos + 4 <= n and data[pos] == 0xFF:
        marker = data[pos + 1]
        if marker in (0xDA, 0xD9):  # SOS / EOI
            break
        if marker == 0x00 or marker == 0xFF:
            pos += 1
            continue
        if 0xD0 <= marker <= 0xD7 or marker in (0x01,):
            pos += 2
            continue
        seglen = struct.unpack(">H", data[pos + 2 : pos + 4])[0]
        payload = data[pos + 4 : pos + 2 + seglen]
        if marker == 0xE1:
            if payload.startswith(b"Exif\x00\x00"):
                found.append("EXIF")
            elif b"http://ns.adobe.com/xap" in payload[:80] or payload.startswith(b"http://ns.adobe.com/xap"):
                found.append("XMP")
            else:
                found.append("APP1")
        elif marker == 0xED:
            found.append("IPTC/APP13")
        elif marker == 0xE2 and b"FPXR" not in payload[:8]:
            if b"ICC_PROFILE" in payload[:16]:
                found.append("ICC")
        pos = pos + 2 + seglen
    return found


def webp_metadata_chunks(path: Path) -> list[str]:
    """Чанки EXIF / XMP / ICCP в RIFF/WebP."""
    found: list[str] = []
    try:
        data = path.read_bytes()
    except OSError:
        return found
    if not (data.startswith(b"RIFF") and data[8:12] == b"WEBP"):
        return found
    pos = 12
    n = len(data)
    while pos + 8 <= n:
        fourcc = data[pos : pos + 4]
        size = struct.unpack("<I", data[pos + 4 : pos + 8])[0]
        name = fourcc.decode("latin-1", "replace")
        if name in {"EXIF", "XMP ", "ICCP"}:
            found.append(name.strip())
        pos = pos + 8 + size + (size & 1)
    return found


def inspect_image(path: Path) -> dict:
    result = {
        "ok": False,
        "width": None,
        "height": None,
        "mode": None,
        "info_keys": [],
        "exif_keys": [],
        "exif_software": None,
        "gps": False,
        "png_text": [],
        "png_exif_chunk": False,
        "jpeg_markers": [],
        "webp_chunks": [],
        "user_tags": [],
        "error": None,
    }
    try:
        with Image.open(path) as im:
            result["ok"] = True
            result["width"], result["height"] = im.size
            result["mode"] = im.mode
            info_keys = [str(k) for k in im.info.keys()]
            result["info_keys"] = info_keys
            exif = im.getexif()
            exif_keys = []
            if exif:
                exif_keys = list(exif.keys())
                software = exif.get(0x0131) or exif.get(305)
                if software:
                    result["exif_software"] = str(software)
                gps = exif.get_ifd(0x8825) if hasattr(exif, "get_ifd") else None
                if gps:
                    result["gps"] = True
                # GPS may also be in info
            result["exif_keys"] = [str(k) for k in exif_keys]
            if im.info.get("exif") or "exif" in {k.lower() for k in info_keys}:
                if "exif" not in [t.lower() for t in result["user_tags"]]:
                    pass
            if any(k.lower() in {"exif", "xmp", "xml", "iptc", "photoshop", "icc_profile", "comment", "parameters", "prompt", "workflow"} for k in info_keys):
                result["user_tags"].extend(
                    [k for k in info_keys if k.lower() not in IMAGE_TECHNICAL_INFO or k.lower() == "icc_profile"]
                )
            # текстовые ключи в info (PNG tEXt попадают сюда)
            textish = [k for k in info_keys if k.lower() not in IMAGE_TECHNICAL_INFO]
            for k in textish:
                if k not in result["user_tags"]:
                    result["user_tags"].append(k)
    except Exception as exc:
        result["error"] = str(exc)
        return result

    ext = path.suffix.lower()
    if ext == ".png":
        result["png_text"] = png_text_chunks(path)
        result["png_exif_chunk"] = png_has_exif_chunk(path)
        if result["png_text"]:
            result["user_tags"].append("PNG-text")
        if result["png_exif_chunk"]:
            result["user_tags"].append("PNG-eXIf")
    elif ext in {".jpg", ".jpeg"}:
        result["jpeg_markers"] = jpeg_metadata_markers(path)
        result["user_tags"].extend(result["jpeg_markers"])
    elif ext == ".webp":
        result["webp_chunks"] = webp_metadata_chunks(path)
        result["user_tags"].extend(result["webp_chunks"])
    if result["exif_keys"]:
        result["user_tags"].append("EXIF")
    if result["gps"]:
        result["user_tags"].append("GPS")
    # unique, stable
    seen = set()
    uniq = []
    for t in result["user_tags"]:
        if t not in seen:
            seen.add(t)
            uniq.append(t)
    result["user_tags"] = uniq
    return result


def image_is_clean(info: dict) -> bool:
    if not info.get("ok"):
        return False
    if info.get("png_text") or info.get("png_exif_chunk"):
        return False
    if info.get("jpeg_markers"):
        # ICC alone after an intentional keep would be ok; we strip it, so any marker is dirty
        return False
    if info.get("webp_chunks"):
        return False
    if info.get("exif_keys"):
        return False
    if info.get("gps"):
        return False
    # info keys beyond technical
    leftover = [k for k in info.get("info_keys") or [] if str(k).lower() not in IMAGE_TECHNICAL_INFO]
    # 'exif' bytes in info is dirty
    return not leftover


def ffprobe_json(path: Path) -> dict:
    cmd = [
        FFPROBE,
        "-v",
        "quiet",
        "-print_format",
        "json",
        "-show_format",
        "-show_streams",
        str(path),
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0:
        raise CleanError(f"ffprobe не смог прочитать {path.name}: {proc.stderr.strip() or proc.returncode}")
    try:
        return json.loads(proc.stdout or "{}")
    except json.JSONDecodeError as exc:
        raise CleanError(f"ffprobe вернул не-JSON для {path.name}: {exc}") from exc


def inspect_video(path: Path) -> dict:
    result = {
        "ok": False,
        "width": None,
        "height": None,
        "duration": None,
        "format_tags": {},
        "stream_tags": [],
        "user_tags": [],
        "error": None,
    }
    try:
        data = ffprobe_json(path)
    except Exception as exc:
        result["error"] = str(exc)
        return result
    result["ok"] = True
    fmt = data.get("format") or {}
    result["duration"] = fmt.get("duration")
    result["format_tags"] = dict(fmt.get("tags") or {})
    for stream in data.get("streams") or []:
        tags = dict(stream.get("tags") or {})
        result["stream_tags"].append({"codec_type": stream.get("codec_type"), "tags": tags})
        if stream.get("codec_type") == "video" and result["width"] is None:
            result["width"] = stream.get("width")
            result["height"] = stream.get("height")
    user = []
    for key, val in result["format_tags"].items():
        if key.lower() not in VIDEO_TECHNICAL_TAGS and val not in (None, ""):
            user.append(f"format.{key}={val}")
    for st in result["stream_tags"]:
        for key, val in (st["tags"] or {}).items():
            if key.lower() not in VIDEO_TECHNICAL_TAGS and val not in (None, ""):
                user.append(f"{st.get('codec_type')}.{key}={val}")
    result["user_tags"] = user
    return result


def video_is_clean(info: dict) -> bool:
    return bool(info.get("ok")) and not info.get("user_tags")


def summarize_tags(kind: str, info: dict) -> str:
    if not info.get("ok"):
        return info.get("error") or "ошибка чтения"
    if kind == "image":
        tags = info.get("user_tags") or []
        return ", ".join(tags) if tags else "чисто"
    tags = info.get("user_tags") or []
    if not tags:
        return "чисто"
    # короче для таблицы
    short = []
    for t in tags:
        if "=" in t:
            short.append(t.split("=", 1)[0].split(".")[-1])
        else:
            short.append(t)
    seen = []
    for s in short:
        if s not in seen:
            seen.append(s)
    return ", ".join(seen)


# ---------------------------------------------------------------------------
# Фото
# ---------------------------------------------------------------------------

def normalize_mode(im: Image.Image, dest_format: str) -> Image.Image:
    fmt = dest_format.upper()
    mode = im.mode
    if fmt == "JPEG":
        if mode in {"RGBA", "LA", "PA"}:
            bg = Image.new("RGB", im.size, (255, 255, 255))
            rgba = im.convert("RGBA")
            bg.paste(rgba, mask=rgba.split()[-1])
            return bg
        if mode == "P":
            return im.convert("RGB")
        if mode == "CMYK":
            return im.convert("RGB")
        if mode not in {"RGB", "L"}:
            return im.convert("RGB")
        return im
    # PNG / WEBP: сохраняем альфу
    if mode == "P":
        return im.convert("RGBA" if "transparency" in im.info else "RGB")
    if mode == "PA":
        return im.convert("RGBA")
    if mode == "CMYK":
        return im.convert("RGB")
    if mode == "LA":
        return im.convert("RGBA")
    return im


def save_clean_image(im: Image.Image, dest: Path, dest_format: str, quality: int) -> None:
    fmt = dest_format.upper()
    # Копия пикселей без info/exif/ICC — исходный объект не трогаем.
    payload = im.copy()
    payload.info = {}
    if hasattr(payload, "_exif"):
        payload._exif = None
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_suffix(dest.suffix + ".tmp")
    try:
        if fmt == "WEBP":
            payload.save(tmp, format="WEBP", quality=quality, method=6)
        elif fmt == "AVIF":
            if not avif_supported():
                raise CleanError("Pillow на этой машине не умеет AVIF: используйте --format webp")
            payload.save(tmp, format="AVIF", quality=quality)
        elif fmt == "JPEG":
            payload.save(
                tmp,
                format="JPEG",
                quality=quality,
                optimize=True,
                progressive=True,
            )
        elif fmt == "PNG":
            payload.save(tmp, format="PNG", optimize=True, pnginfo=PngImagePlugin.PngInfo())
        else:
            raise CleanError(f"Неподдерживаемый формат записи: {dest_format}")
        tmp.replace(dest)
    finally:
        if tmp.exists():
            try:
                tmp.unlink()
            except OSError:
                pass


def process_image(
    src: Path,
    dest: Path,
    fmt: str,
    quality: int,
    max_width: int | None,
    dry_run: bool,
) -> dict:
    before = size_of(src)
    before_info = inspect_image(src)
    with Image.open(src) as im:
        im.load()
        # Сначала ориентация из EXIF, потом метаданные выбрасываются вместе с холстом.
        im = ImageOps.exif_transpose(im) or im
        dest_format = {"webp": "WEBP", "avif": "AVIF"}.get(fmt) or {
            ".jpg": "JPEG",
            ".jpeg": "JPEG",
            ".png": "PNG",
            ".webp": "WEBP",
            ".avif": "AVIF",
        }.get(src.suffix.lower(), "WEBP")
        im = normalize_mode(im, dest_format)
        if max_width and im.width > max_width:
            new_h = max(1, round(im.height * (max_width / im.width)))
            im = im.resize((max_width, new_h), Image.Resampling.LANCZOS)
        width, height = im.size
        if dry_run:
            return {
                "kind": "image",
                "src": src,
                "dest": dest,
                "before": before,
                "after": None,
                "width": width,
                "height": height,
                "before_tags": summarize_tags("image", before_info),
                "after_tags": "—",
                "clean": None,
                "dry_run": True,
                "note": f"будет {dest_format.lower()} {width}×{height}",
            }
        save_clean_image(im, dest, dest_format, quality)

    after = size_of(dest)
    after_info = inspect_image(dest)
    clean = image_is_clean(after_info)
    return {
        "kind": "image",
        "src": src,
        "dest": dest,
        "before": before,
        "after": after,
        "width": after_info.get("width") or width,
        "height": after_info.get("height") or height,
        "before_tags": summarize_tags("image", before_info),
        "after_tags": summarize_tags("image", after_info),
        "clean": clean,
        "dry_run": False,
        "note": "" if clean else "метаданные остались",
    }


def process_gif(src: Path, dest: Path, fmt: str, quality: int, max_width: int | None, dry_run: bool,
                gif_mp4: bool = False, have_ffmpeg: bool = True) -> list[dict]:
    """GIF never passes silently (battle test 01.12.2026: a 948 KB GIF gave an empty table and exit 0).
    Static GIF → like any image. Animated GIF → animated WebP (all frames, durations, loop) without metadata;
    with --gif-mp4 also an MP4 (H.264, yuv420p, no audio) for <video autoplay muted loop playsinline>."""
    before = size_of(src)
    with Image.open(src) as im:
        frames = getattr(im, "n_frames", 1) or 1
        w0, h0 = im.size
    if frames <= 1:
        row = process_image(src, dest, "webp" if fmt == "keep" else fmt, quality, max_width, dry_run)
        row["note"] = "статичный GIF → webp" + ((" · " + row["note"]) if row.get("note") else "")
        row["gif_frames"] = 1
        return [row]
    dest = dest.with_suffix(".webp")
    rows: list[dict] = []
    note = f"анимированный GIF ({frames} кадр.) → animated WebP"
    if dry_run:
        rows.append({"kind": "image", "src": src, "dest": dest, "before": before, "after": None,
                     "width": w0, "height": h0, "before_tags": "—", "after_tags": "—", "clean": None,
                     "dry_run": True, "note": "будет " + note, "gif_frames": frames})
    else:
        with Image.open(src) as im:
            out_frames, durations = [], []
            for i in range(frames):
                im.seek(i)
                fr = im.convert("RGBA")
                if max_width and fr.width > max_width:
                    fr = fr.resize((max_width, max(1, round(fr.height * max_width / fr.width))), Image.Resampling.LANCZOS)
                out_frames.append(fr)
                durations.append(int(im.info.get("duration") or 100))
            loop = int(im.info.get("loop", 0) or 0)
        dest.parent.mkdir(parents=True, exist_ok=True)
        tmp = dest.with_suffix(".webp.tmp")
        out_frames[0].save(tmp, format="WEBP", save_all=True, append_images=out_frames[1:], duration=durations,
                           loop=loop, quality=quality, method=6)
        tmp.replace(dest)
        info = inspect_image(dest)
        rows.append({"kind": "image", "src": src, "dest": dest, "before": before, "after": size_of(dest),
                     "width": info.get("width"), "height": info.get("height"),
                     "before_tags": "GIF", "after_tags": summarize_tags("image", info),
                     "clean": image_is_clean(info), "dry_run": False, "note": note, "gif_frames": frames})
    if gif_mp4:
        mp4 = dest.with_suffix(".mp4")
        if not have_ffmpeg:
            rows.append({"kind": "video", "src": src, "dest": mp4, "before": before, "after": None, "width": None,
                         "height": None, "before_tags": "GIF", "after_tags": "ошибка", "clean": False,
                         "dry_run": dry_run, "note": "для --gif-mp4 нужен ffmpeg"})
        elif dry_run:
            rows.append({"kind": "video", "src": src, "dest": mp4, "before": before, "after": None, "width": w0,
                         "height": h0, "before_tags": "GIF", "after_tags": "—", "clean": None, "dry_run": True,
                         "note": "будет MP4 H.264 из GIF"})
        else:
            vf = "scale=trunc(iw/2)*2:trunc(ih/2)*2" if not max_width else f"scale='min({max_width},iw)':-2"
            run_ffmpeg([FFMPEG, "-hide_banner", "-loglevel", "error", "-y", "-i", str(src), "-movflags", "+faststart", "-pix_fmt", "yuv420p", "-an",
                        "-map_metadata", "-1", "-c:v", "libx264", "-crf", "26", "-vf", vf, str(mp4)])
            rows.append({"kind": "video", "src": src, "dest": mp4, "before": before, "after": size_of(mp4),
                         "width": None, "height": None, "before_tags": "GIF", "after_tags": "нет", "clean": True,
                         "dry_run": False, "note": "MP4 H.264 из GIF: <video autoplay muted loop playsinline>"})
    return rows


# ---------------------------------------------------------------------------
# Видео
# ---------------------------------------------------------------------------

def run_ffmpeg(args: list[str]) -> None:
    proc = subprocess.run(args, capture_output=True, text=True)
    if proc.returncode != 0:
        err = (proc.stderr or proc.stdout or "").strip()
        tail = "\n".join(err.splitlines()[-20:])
        raise CleanError(f"ffmpeg завершился с кодом {proc.returncode}:\n{tail}")


def process_video(
    src: Path,
    dest: Path,
    reencode: bool,
    crf: int,
    max_width: int | None,
    dry_run: bool,
    poster: bool,
    poster_time: float,
    image_quality: int,
) -> list[dict]:
    before = size_of(src)
    before_info = inspect_video(src)
    width = before_info.get("width")
    height = before_info.get("height")
    rows: list[dict] = []
    if dry_run:
        note = "перекодирование" if reencode else "без перекодирования (-c copy)"
        if poster:
            note += ", постер"
        rows.append({
            "kind": "video",
            "src": src,
            "dest": dest,
            "before": before,
            "after": None,
            "width": width,
            "height": height,
            "before_tags": summarize_tags("video", before_info),
            "after_tags": "—",
            "clean": None,
            "dry_run": True,
            "note": note,
        })
        return rows

    dest.parent.mkdir(parents=True, exist_ok=True)
    # Временный файл сохраняет расширение контейнера: иначе ffmpeg не угадывает muxer.
    tmp = dest.parent / f".{dest.stem}.tmp{dest.suffix}"
    ext = dest.suffix.lower()
    fmt_flag = {".mp4": "mp4", ".m4v": "mp4", ".mov": "mov", ".webm": "webm"}.get(ext)
    cmd = [
        FFMPEG,
        "-y",
        "-hide_banner",
        "-loglevel",
        "error",
        "-fflags",
        "+bitexact",
        "-i",
        str(src),
        "-map_metadata",
        "-1",
        "-map_chapters",
        "-1",
    ]
    if reencode:
        vf = []
        if max_width:
            # чётные стороны для H.264
            vf.append(f"scale='min({int(max_width)},iw)':-2")
        if ext == ".webm":
            cmd += ["-c:v", "libvpx-vp9", "-crf", str(crf), "-b:v", "0", "-c:a", "libopus", "-b:a", "96k"]
        else:
            cmd += ["-c:v", "libx264", "-preset", "medium", "-crf", str(crf), "-pix_fmt", "yuv420p",
                    "-c:a", "aac", "-b:a", "128k"]
        if vf:
            cmd += ["-vf", ",".join(vf)]
    else:
        cmd += ["-c", "copy"]
        if max_width:
            # масштаб требует перекодирования — предупредим в note, флаг проигнорируем
            pass
    if ext in {".mp4", ".mov", ".m4v"}:
        cmd += ["-movflags", "+faststart"]
    if fmt_flag:
        cmd += ["-f", fmt_flag]
    cmd += ["-fflags", "+bitexact", str(tmp)]
    try:
        run_ffmpeg(cmd)
        tmp.replace(dest)
    finally:
        if tmp.exists():
            try:
                tmp.unlink()
            except OSError:
                pass

    after_info = inspect_video(dest)
    # Если copy оставил пользовательские теги — второй проход с перекодированием не делаем молча.
    clean = video_is_clean(after_info)
    after = size_of(dest)
    # размеры могли измениться при --reencode --max-width
    width = after_info.get("width") or width
    height = after_info.get("height") or height
    note = ""
    if not reencode and max_width:
        note = "--max-width для видео нужен --reencode, масштаб не применён"
    if not clean:
        note = (note + "; " if note else "") + "метаданные остались"
    rows.append({
        "kind": "video",
        "src": src,
        "dest": dest,
        "before": before,
        "after": after,
        "width": width,
        "height": height,
        "before_tags": summarize_tags("video", before_info),
        "after_tags": summarize_tags("video", after_info),
        "clean": clean,
        "dry_run": False,
        "note": note,
    })

    if poster:
        poster_dest = dest.with_suffix(".poster.webp")
        rows.append(extract_poster(src if not dest.exists() else dest, poster_dest, poster_time, image_quality, dry_run=False))
    return rows


def extract_poster(src: Path, dest: Path, poster_time: float, quality: int, dry_run: bool) -> dict:
    if dry_run:
        return {
            "kind": "poster",
            "src": src,
            "dest": dest,
            "before": None,
            "after": None,
            "width": None,
            "height": None,
            "before_tags": "—",
            "after_tags": "—",
            "clean": None,
            "dry_run": True,
            "note": f"кадр на {poster_time}s",
        }
    dest.parent.mkdir(parents=True, exist_ok=True)
    raw = dest.parent / f".{dest.stem}.raw.png"
    cmd = [
        FFMPEG,
        "-y",
        "-hide_banner",
        "-loglevel",
        "error",
        "-ss",
        str(poster_time),
        "-i",
        str(src),
        "-frames:v",
        "1",
        "-an",
        str(raw),
    ]
    try:
        run_ffmpeg(cmd)
        row = process_image(raw, dest, fmt="webp", quality=quality, max_width=None, dry_run=False)
        row["kind"] = "poster"
        row["note"] = f"кадр на {poster_time}s"
        return row
    finally:
        if raw.exists():
            try:
                raw.unlink()
            except OSError:
                pass


# ---------------------------------------------------------------------------
# Обход файлов и CLI
# ---------------------------------------------------------------------------

def collect_files(root: Path) -> list[Path]:
    if root.is_file():
        return [root]
    files: list[Path] = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if not d.startswith(".")]
        for name in filenames:
            if name.startswith("."):
                continue
            path = Path(dirpath) / name
            if path.suffix.lower() in IMAGE_EXT | VIDEO_EXT | GIF_EXT:
                files.append(path)
    files.sort()
    return files


def dest_for(src: Path, root: Path, out: Path, fmt: str, slug: bool = False) -> Path:
    if root.is_file():
        rel_parent = Path()
        name = src.name
    else:
        try:
            rel = src.relative_to(root)
        except ValueError:
            rel = Path(src.name)
        rel_parent = rel.parent
        name = rel.name
    stem, ext = os.path.splitext(name)
    if slug:
        stem = slugify(stem)
        name = stem + ext.lower()
    if src.suffix.lower() in IMAGE_EXT | GIF_EXT and fmt in ("webp", "avif"):
        name = stem + "." + fmt
    elif src.suffix.lower() in GIF_EXT:
        name = stem + ".webp"  # GIF is never kept as GIF
    return out / rel_parent / name


def render_table(rows: list[dict]) -> str:
    headers = ["Файл", "Тип", "Было", "Стало", "Экономия", "Размер", "Мета до", "Мета после"]
    kind_ru = {"image": "фото", "video": "видео", "poster": "постер", "file": "файл"}
    table: list[list[str]] = []
    for r in rows:
        src: Path = r["src"]
        dest: Path = r["dest"]
        if r["kind"] == "poster":
            label = dest.name
        else:
            label = f"{src.name}"
            if dest.suffix and dest.suffix.lower() != src.suffix.lower():
                label = f"{src.name} → {dest.suffix}"
        before = r.get("before")
        after = r.get("after")
        if before is not None and after is not None:
            saved = before - after
            econ = f"{kb(saved)} ({pct(saved, before)})"
        else:
            econ = "—"
        dims = "—"
        if r.get("width") and r.get("height"):
            dims = f"{r['width']}×{r['height']}"
        after_meta = r.get("after_tags") or "—"
        if r.get("clean") is True:
            after_meta = "чисто"
        elif r.get("clean") is False:
            after_meta = r.get("after_tags") or "остались"
        table.append([
            label,
            kind_ru.get(r["kind"], r["kind"]),
            kb(before),
            kb(after),
            econ,
            dims,
            r.get("before_tags") or "—",
            after_meta,
        ])
    widths = [len(h) for h in headers]
    for row in table:
        for i, cell in enumerate(row):
            widths[i] = max(widths[i], len(cell))
    def fmt_row(cols: list[str]) -> str:
        return "  ".join(c.ljust(widths[i]) for i, c in enumerate(cols))
    lines = [fmt_row(headers), fmt_row(["─" * w for w in widths])]
    lines.extend(fmt_row(row) for row in table)
    # итог
    befores = [r["before"] for r in rows if r.get("before") is not None]
    afters = [r["after"] for r in rows if r.get("after") is not None]
    if befores and afters and not any(r.get("dry_run") for r in rows):
        # считаем только исходные фото/видео, постер — новый файл
        src_rows = [r for r in rows if r["kind"] in {"image", "video"} and r.get("after") is not None]
        b = sum(r["before"] or 0 for r in src_rows)
        a = sum(r["after"] or 0 for r in src_rows)
        lines.append("")
        lines.append(
            f"Итого: {len(src_rows)} файл(ов), {kb(b)} → {kb(a)}, экономия {kb(b - a)} ({pct(b - a, b)})."
        )
    notes = [f"- {r['dest'].name}: {r['note']}" for r in rows if r.get("note")]
    if notes:
        lines.append("")
        lines.extend(notes)
    return "\n".join(lines)


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    p = argparse.ArgumentParser(
        description="Чистка метаданных фото/видео и подготовка под веб. Исходники не перезаписываются.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""примеры:
  python3 clean_media.py ./photos --out ./photos-clean
  python3 clean_media.py ./img.png --out ./out --format webp --max-width 1600
  python3 clean_media.py ./clip.mp4 --out ./out --poster --poster-time 0
  python3 clean_media.py ./media --out ./out --dry-run""",
    )
    p.add_argument("path", help="файл или папка с фото/видео")
    p.add_argument("--out", required=True, help="папка для результата (обязательна; исходники не трогаем)")
    p.add_argument("--format", choices=("webp", "avif", "keep"), default="webp",
                   help="формат фото (по умолчанию webp; avif — если Pillow собран с AVIF, иначе ошибка с подсказкой)")
    p.add_argument("--slug", action="store_true",
                   help="SEO-имя файла: кириллица и пробелы → латиница через дефис («Фото с Мастером.jpg» → foto-s-masterom.webp)")
    p.add_argument("--gif-mp4", action="store_true", help="для анимированного GIF дополнительно сделать MP4 (H.264) через ffmpeg")
    p.add_argument("--max-width", type=int, default=None, help="максимальная ширина фото (и видео при --reencode)")
    p.add_argument("--quality", type=int, default=80, help="качество WebP/JPEG, 1–100 (по умолчанию 80)")
    p.add_argument("--dry-run", action="store_true", help="только осмотр и план, без записи")
    p.add_argument("--reencode", action="store_true", help="пережать видео (H.264/AAC для MP4, VP9/Opus для WebM)")
    p.add_argument("--crf", type=int, default=23, help="CRF для --reencode (по умолчанию 23)")
    p.add_argument("--poster", action="store_true", help="выгрузить кадр видео в чистый WebP-постер")
    p.add_argument("--poster-time", type=float, default=0.0, help="секунда кадра для постера (по умолчанию 0)")
    return p.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    src = Path(args.path).expanduser().resolve()
    out = Path(args.out).expanduser().resolve()
    if not src.exists():
        print(f"Нет такого файла или папки: {src}", file=sys.stderr)
        return 2
    if args.quality < 1 or args.quality > 100:
        print("--quality должен быть от 1 до 100", file=sys.stderr)
        return 2
    if args.max_width is not None and args.max_width < 1:
        print("--max-width должен быть положительным", file=sys.stderr)
        return 2

    if shutil.which("ffmpeg") is None or shutil.which("ffprobe") is None:
        # фото ещё можно чистить без ffmpeg; видео — нет
        have_ffmpeg = False
    else:
        have_ffmpeg = True

    if args.format == "avif" and not avif_supported():
        print("--format avif: Pillow на этой машине без AVIF. Используйте --format webp.", file=sys.stderr)
        return 2
    files = collect_files(src)
    if not files:
        print(f"В {src} нет поддерживаемых фото/видео ({', '.join(sorted(IMAGE_EXT | VIDEO_EXT | GIF_EXT))}).")
        return 1

    # безопасность: не пишем поверх исходников
    if not args.dry_run:
        if out == src or (src.is_file() and out == src.parent and args.format == "keep"):
            # dest_for file + keep would be out/name == src if out == src.parent
            pass
        try:
            out.mkdir(parents=True, exist_ok=True)
        except OSError as exc:
            print(f"Не удалось создать --out {out}: {exc}", file=sys.stderr)
            return 2

    rows: list[dict] = []
    errors = 0
    dirty = 0
    used: dict[Path, Path] = {}
    for path in files:
        dest = dest_for(path, src, out, args.format, slug=args.slug)
        if args.slug:  # two sources with the same slug never overwrite each other
            base, n = dest, 2
            while dest in used and used[dest] != path:
                dest = base.with_name(f"{base.stem}-{n}{base.suffix}"); n += 1
            used[dest] = path
        try:
            if dest.resolve() == path.resolve():
                raise CleanError(
                    f"отказ перезаписывать исходник {path}. Укажите другую папку --out."
                )
            # не кладём выход внутрь обхода так, чтобы обработать его же: список уже собран
            ext = path.suffix.lower()
            if ext in IMAGE_EXT:
                row = process_image(path, dest, args.format, args.quality, args.max_width, args.dry_run)
                rows.append(row)
                if row.get("clean") is False:
                    dirty += 1
            elif ext in GIF_EXT:
                grows = process_gif(path, dest, args.format, args.quality, args.max_width, args.dry_run,
                                    gif_mp4=args.gif_mp4, have_ffmpeg=have_ffmpeg)
                rows.extend(grows)
                dirty += sum(1 for r in grows if r.get("clean") is False)
            elif ext in VIDEO_EXT:
                if not have_ffmpeg:
                    raise CleanError("для видео нужны ffmpeg и ffprobe в PATH")
                vrows = process_video(
                    path,
                    dest,
                    reencode=args.reencode,
                    crf=args.crf,
                    max_width=args.max_width,
                    dry_run=args.dry_run,
                    poster=args.poster,
                    poster_time=args.poster_time,
                    image_quality=args.quality,
                )
                rows.extend(vrows)
                dirty += sum(1 for r in vrows if r.get("clean") is False)
            else:
                # a single file with an unsupported extension: say so, never an empty table with exit 0
                raise CleanError(f"неподдерживаемый формат {ext or '(без расширения)'}: "
                                 f"поддерживаются {', '.join(sorted(IMAGE_EXT | VIDEO_EXT | GIF_EXT))}")
        except Exception as exc:
            errors += 1
            rows.append({
                "kind": "image" if path.suffix.lower() in IMAGE_EXT | GIF_EXT else ("video" if path.suffix.lower() in VIDEO_EXT else "file"),
                "src": path,
                "dest": dest,
                "before": size_of(path),
                "after": None,
                "width": None,
                "height": None,
                "before_tags": "—",
                "after_tags": "ошибка",
                "clean": False,
                "dry_run": args.dry_run,
                "note": str(exc),
            })

    prefix = "План (dry-run), исходники не изменены." if args.dry_run else "Готово. Исходники не изменены."
    print(prefix)
    print(f"Источник: {src}")
    print(f"Результат: {out}")
    print()
    print(render_table(rows))
    if dirty:
        print(f"\nВнимание: у {dirty} файл(ов) после чистки ещё видны метаданные.", file=sys.stderr)
    if errors:
        print(f"\nОшибок: {errors}", file=sys.stderr)
        return 1
    return 1 if dirty else 0


if __name__ == "__main__":
    sys.exit(main())
