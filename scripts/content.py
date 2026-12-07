"""Read the repository's explicit publishing metadata."""
from datetime import date
from pathlib import Path
import re

import yaml


ROOT = Path(__file__).resolve().parents[1]
SECTIONS = {
    "articles": "Article",
    "paper-reviews": "Paper review",
    "tutorials": "Tutorial",
}
SLUG = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*\Z")
FRONT = re.compile(r"\A---[ \t]*\n(.*?)\n---[ \t]*\n", re.DOTALL)
DIFFICULTIES = {"Beginner", "Intermediate", "Advanced"}


class ContentError(ValueError):
    pass


def read_yaml(path):
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
    except (OSError, yaml.YAMLError) as exc:
        raise ContentError(f"{path}: {exc}") from exc
    if not isinstance(data, dict):
        raise ContentError(f"{path}: expected a YAML mapping")
    return data


def read_page(path):
    text = path.read_text(encoding="utf-8")
    front = FRONT.match(text)
    if not front:
        raise ContentError(f"{path}: expected a YAML front matter block")
    try:
        meta = yaml.safe_load(front[1])
    except yaml.YAMLError as exc:
        raise ContentError(f"{path}: {exc}") from exc
    if not isinstance(meta, dict):
        raise ContentError(f"{path}: expected a YAML mapping")
    return meta, text[front.end():]


def dump(data):
    return yaml.safe_dump(data, allow_unicode=True, sort_keys=False, width=100)


def page_text(meta, body):
    return f"---\n{dump(meta)}---\n{body.lstrip(chr(10))}"


def is_slug(value):
    return isinstance(value, str) and SLUG.fullmatch(value) is not None


def slugify(title):
    import unicodedata

    ascii_text = unicodedata.normalize("NFKD", title).encode("ascii", "ignore").decode()
    slug = re.sub(r"[^a-z0-9]+", "-", ascii_text.lower()).strip("-")
    if not slug:
        raise ContentError("Supply a slug or a title with letters or numbers.")
    return slug


def parse_date(value):
    if type(value) is date:
        return value
    if isinstance(value, str) and re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
        return date.fromisoformat(value)
    raise ValueError("Expected an ISO date (YYYY-MM-DD).")


def output_path(source):
    return source.with_suffix(".html").as_posix()


def public_chapter(meta, series):
    return meta.get("draft") is False and series.get("status") == "published"


def discover(root):
    series = {}
    for directory in sorted((root / "series").iterdir()):
        if directory.is_dir() and not directory.name.startswith("."):
            series[directory.name] = read_yaml(directory / "series.yml")

    pages = {}
    for path in sorted(
        list((root / "series").glob("*/chapters/*/index.qmd"))
        + [p for section in SECTIONS for p in (root / section).glob("posts/*/index.qmd")]
    ):
        pages[path.relative_to(root)] = read_page(path)

    return series, pages
