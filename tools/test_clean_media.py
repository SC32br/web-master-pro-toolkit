#!/usr/bin/env python3
"""Регрессии clean_media.py (2-й этап боевой проверки 01.12.2026): --slug, GIF, AVIF, неподдерживаемые файлы."""
from __future__ import annotations

import io
import shutil
import sys
import tempfile
import unittest
from contextlib import redirect_stdout, redirect_stderr
from pathlib import Path

from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import clean_media as cm  # noqa: E402


def run(argv):
    o, e = io.StringIO(), io.StringIO()
    with redirect_stdout(o), redirect_stderr(e):
        rc = cm.main(argv)
    return rc, o.getvalue(), e.getvalue()


class TestSlug(unittest.TestCase):
    def test_slugify(self):
        self.assertEqual(cm.slugify("Фото с Мастером"), "foto-s-masterom")
        self.assertEqual(cm.slugify("IMG 0001 (1)"), "img-0001-1")
        self.assertEqual(cm.slugify("Диван «Гефест» — серый"), "divan-gefest-seryy")
        self.assertEqual(cm.slugify("!!!"), "file")

    def test_slug_cli_and_collision(self):
        with tempfile.TemporaryDirectory() as t:
            td = Path(t); src = td / "src"; src.mkdir()
            im = Image.new("RGB", (40, 30), (200, 10, 10)); ex = im.getexif(); ex[0x0110] = "Canon EOS 600D"
            im.save(src / "Фото с Мастером.jpg", exif=ex)
            im.save(src / "фото с мастером.png")
            rc, out, err = run([str(src), "--out", str(td / "out"), "--slug"])
            self.assertEqual(rc, 0, out + err)
            names = sorted(p.name for p in (td / "out").iterdir())
            self.assertEqual(names, ["foto-s-masterom-2.webp", "foto-s-masterom.webp"])
            info = cm.inspect_image(td / "out" / "foto-s-masterom.webp")
            self.assertTrue(cm.image_is_clean(info))

    def test_without_slug_name_kept(self):
        with tempfile.TemporaryDirectory() as t:
            td = Path(t)
            Image.new("RGB", (10, 10)).save(td / "Фото 1.jpg")
            rc, _, _ = run([str(td / "Фото 1.jpg"), "--out", str(td / "out")])
            self.assertEqual(rc, 0)
            self.assertTrue((td / "out" / "Фото 1.webp").exists())


class TestGif(unittest.TestCase):
    def _anim(self, path: Path, n=5):
        fr = [Image.new("RGB", (48, 32), (i * 50, 0, 255 - i * 50)) for i in range(n)]
        fr[0].save(path, save_all=True, append_images=fr[1:], duration=80, loop=0)

    def test_animated_gif_is_not_silent(self):
        with tempfile.TemporaryDirectory() as t:
            td = Path(t); self._anim(td / "anim.gif")
            rc, out, err = run([str(td / "anim.gif"), "--out", str(td / "out")])
            self.assertEqual(rc, 0, out + err)
            self.assertIn("анимированный GIF (5 кадр.)", out)
            w = Image.open(td / "out" / "anim.webp")
            self.assertTrue(getattr(w, "is_animated", False))
            self.assertEqual(w.n_frames, 5)

    def test_static_gif(self):
        with tempfile.TemporaryDirectory() as t:
            td = Path(t); Image.new("P", (16, 16), 3).save(td / "s.gif")
            rc, out, _ = run([str(td / "s.gif"), "--out", str(td / "out")])
            self.assertEqual(rc, 0)
            self.assertIn("статичный GIF", out)
            self.assertTrue((td / "out" / "s.webp").exists())

    @unittest.skipUnless(shutil.which("ffmpeg"), "нет ffmpeg")
    def test_gif_mp4(self):
        with tempfile.TemporaryDirectory() as t:
            td = Path(t); self._anim(td / "anim.gif")
            rc, out, err = run([str(td / "anim.gif"), "--out", str(td / "out"), "--gif-mp4"])
            self.assertEqual(rc, 0, out + err)
            self.assertTrue((td / "out" / "anim.mp4").stat().st_size > 0)

    def test_gif_in_folder_is_collected(self):
        with tempfile.TemporaryDirectory() as t:
            td = Path(t); self._anim(td / "a.gif")
            self.assertEqual([p.name for p in cm.collect_files(td)], ["a.gif"])

    def test_unsupported_single_file_fails_loudly(self):
        with tempfile.TemporaryDirectory() as t:
            td = Path(t); (td / "x.bmp").write_bytes(b"BM")
            rc, out, err = run([str(td / "x.bmp"), "--out", str(td / "out")])
            self.assertEqual(rc, 1)
            self.assertIn("неподдерживаемый формат .bmp", out)


class TestAvif(unittest.TestCase):
    def test_avif_flag(self):
        with tempfile.TemporaryDirectory() as t:
            td = Path(t); Image.new("RGB", (40, 30), (1, 2, 3)).save(td / "a.jpg")
            rc, out, err = run([str(td / "a.jpg"), "--out", str(td / "out"), "--format", "avif"])
            if cm.avif_supported():
                self.assertEqual(rc, 0, out + err)
                self.assertTrue((td / "out" / "a.avif").exists())
            else:
                self.assertEqual(rc, 2)
                self.assertIn("без AVIF", err)


if __name__ == "__main__":
    raise SystemExit(unittest.main(verbosity=2))
