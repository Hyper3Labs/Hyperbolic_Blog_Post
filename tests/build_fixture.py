"""Render a mixed-status curriculum in a temporary repository for QA."""
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from build import install_site, prepare
from content import dump, page_text, read_page, read_yaml
from new_post import create_post
from new_series import create_series
from validate_content import validate
from validate_site import verify

SLUG = "navigation-fixture"
ARTICLE_BODY = r"""
## A test equation {#equation}

$$
s(x) = x^2
$$ {#eq-fixture}

See @eq-fixture for the expression and [@fixture-reference] for the citation.

## Python {#python}

```{.python}
def square(value):
    return value ** 2
```

## References {#references}

::: {#refs}
:::
"""

REFERENCE = """@book{fixture-reference,
  author = {Example, Alex},
  title = {Browser fixture reference},
  year = {2020}
}
"""


def add_fixture(root):
    article = root / create_post(root, "Reference and equation fixture")
    meta, _ = read_page(article)
    meta.update(draft=False, authors=["hyper3labs"], date="2026-06-10",
                description="Temporary article used in automated checks.",
                categories=["Test category"], bibliography="references.bib",
                csl="../../../assets/citations/apa.csl")
    article.write_text(page_text(meta, ARTICLE_BODY), encoding="utf-8")
    article.with_name("references.bib").write_text(REFERENCE, encoding="utf-8")

    directory = create_series(root, SLUG, "Navigation fixture")
    descriptor = root / directory / "series.yml"
    guide = read_yaml(descriptor)
    guide.update(status="published", contributors=["hyper3labs"])
    descriptor.write_text(dump(guide), encoding="utf-8")
    for number, title, date in [
        (1, "Coordinate systems", "2026-06-10"),
        (2, "Unpublished chapter", None),
        (4, "Working with curvature", "2026-01-12"),
        (6, "Comparing models", "2026-02-03"),
    ]:
        path = root / create_post(root, title, series=SLUG, chapter=number)
        if date:
            meta, _ = read_page(path)
            meta.update(draft=False, authors=["hyper3labs"], date=date,
                        description="Temporary published chapter used in automated checks.")
            path.write_text(page_text(meta, "## Fixture explanation {#fixture-explanation}\n\nChapter navigation uses numbers.\n"),
                            encoding="utf-8")


if __name__ == "__main__":
    quarto = shutil.which("quarto")
    if not quarto:
        raise SystemExit("Quarto is required.")
    builds = ROOT / ".build"
    builds.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=builds) as temp:
        root = Path(temp)
        repo = root / "repo"
        stage = root / "project"
        stage.mkdir()
        shutil.copytree(ROOT, repo, ignore=shutil.ignore_patterns(
            ".git", ".build", "_site", "_site.lock", "node_modules", ".venv", "test-results", "__pycache__"))
        add_fixture(repo)
        problems = validate(repo)
        if problems:
            raise SystemExit("\n".join(problems))
        visible, excluded, base = prepare(repo, stage)
        subprocess.run([quarto, "render"], cwd=stage, check=True)
        verify(stage / "_site", visible, excluded, base)
        install_site(stage / "_site", builds / "browser-fixture")
