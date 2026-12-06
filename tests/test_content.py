import math
from pathlib import Path
import shutil
import sys
from tempfile import TemporaryDirectory
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from build import prepare
from content import ContentError, page_text, read_page
from draw_disk import RADIUS, arc
from new_post import create_post
from new_series import create_series
from validate_content import validate


class ContentTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name) / "repo"
        self.stage = Path(temp.name) / "staged"
        self.stage.mkdir()
        shutil.copytree(ROOT, self.root, ignore=shutil.ignore_patterns(
            ".git", ".build", "_site", "_site.lock", "node_modules", ".venv", "test-results", "__pycache__"))

    def published_post(self):
        path = create_post(self.root, "Standalone publication fixture")
        meta, _ = read_page(self.root / path)
        meta.update(draft=False, authors=["hyper3labs"], date="2026-06-10")
        (self.root / path).write_text(page_text(meta, "Temporary test content.\n"), encoding="utf-8")
        return path

    def test_prepares_only_public_content(self):
        series = create_series(self.root, "draft-fixture", "Draft series")
        chapter = create_post(self.root, "Draft chapter", series="draft-fixture", chapter=1)
        post = self.published_post()
        self.assertEqual(validate(self.root), [])
        visible, excluded, _ = prepare(self.root, self.stage)
        self.assertTrue({series / "index.qmd", chapter}.issubset(excluded))
        self.assertIn(post, visible)
        self.assertFalse(any((self.stage / path).exists() for path in excluded))
        self.assertFalse((self.stage / "templates").exists())
        self.assertTrue((self.stage / "demos/poincare-ball/code/radial-distance.ipynb").is_file())

    def test_preview_has_drafts(self):
        series = create_series(self.root, "draft-fixture", "Draft series")
        chapter = create_post(self.root, "Draft chapter", series="draft-fixture", chapter=1)
        visible, excluded, _ = prepare(self.root, self.stage, preview=True)
        self.assertFalse(excluded)
        self.assertIn(chapter, visible)
        guide = (self.stage / series / "index.qmd").read_text(encoding="utf-8")
        self.assertIn("Draft chapter (draft)", guide)

    def test_scaffolding_preserves_authored_files(self):
        directory = create_series(self.root, "hyperbolic-optimization", "Hyperbolic Optimization")
        chapter = create_post(self.root, "A curved space", series="hyperbolic-optimization", chapter=2)
        self.assertTrue(read_page(self.root / chapter)[0]["draft"])
        with self.assertRaises(ContentError):
            create_post(self.root, "Other text", series="hyperbolic-optimization", chapter=2)
        with self.assertRaises(FileExistsError):
            create_series(self.root, "hyperbolic-optimization", "Replacement")
        self.assertTrue((self.root / directory / "references.bib").is_file())
        self.assertEqual(validate(self.root), [])

    def test_invalid_metadata_and_public_draft_link(self):
        chapter = self.root / create_post(self.root, "Internal-only article fixture")
        post = self.root / self.published_post()
        meta, body = read_page(post)
        meta.update(authors=["unknown"], date="2026-02-30", bibliography="missing.bib")
        body += "\n[Hidden](/" + chapter.relative_to(self.root).as_posix() + ")\n"
        post.write_text(page_text(meta, body), encoding="utf-8")
        errors = "\n".join(validate(self.root))
        for issue in ("unknown ID in authors", "invalid date", "missing local bibliography", "unpublished page"):
            self.assertIn(issue, errors)

    def test_disk_arc_is_orthogonal(self):
        delta = math.pi / 4
        d = RADIUS / math.cos(delta)
        r = RADIUS * math.tan(delta)
        self.assertAlmostEqual(d * d, RADIUS * RADIUS + r * r)
        self.assertIn("A200.00 200.00 0 0 0", arc(0, 2 * delta))


if __name__ == "__main__":
    unittest.main()
