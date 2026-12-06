"""Scaffold a draft chapter, article, paper review, or tutorial."""
import argparse

from content import ROOT, SECTIONS, ContentError, dump, is_slug, read_page, read_yaml, slugify


TEMPLATES = {"articles": "article", "paper-reviews": "paper-review", "tutorials": "tutorial"}


def create_post(root, title, *, series=None, chapter=None, kind="articles", slug=None):
    if not title.strip() or "\n" in title:
        raise ContentError("Supply a nonempty, single-line title.")
    slug = slug or slugify(title)
    if not is_slug(slug):
        raise ContentError("Use lowercase letters, digits, and single hyphens for --slug.")

    meta = {
        "title": title.strip(), "description": "Draft description for editorial review.",
        "authors": [], "difficulty": "Intermediate", "categories": ["Draft"],
        "reading-minutes": 1, "draft": True,
    }
    if series is not None:
        if not is_slug(series) or type(chapter) is not int or chapter < 1:
            raise ContentError("Supply a valid --series and a positive --chapter.")
        parent = root / "series" / series / "chapters"
        series_meta = read_yaml(parent.parent / "series.yml")
        for path in parent.glob("*/index.qmd"):
            if read_page(path)[0].get("chapter") == chapter:
                raise ContentError(f"Chapter {chapter} already exists for {series}.")
        meta.update(series=series, chapter=chapter, difficulty=series_meta["difficulty"],
                    categories=["Geometry"] if series == "hyperbolic-geometry" else ["Machine Learning"])
        directory = parent / f"{chapter:02d}-{slug}"
        template_name = "chapter"
    else:
        if chapter is not None or kind not in SECTIONS:
            raise ContentError("Use --type for standalone posts or --series and --chapter together.")
        directory = root / kind / "posts" / slug
        template_name = TEMPLATES[kind]

    template = (root / "templates" / f"{template_name}.qmd").read_text(encoding="utf-8")
    directory.mkdir(parents=False, exist_ok=False)
    (directory / "index.qmd").write_text(template.replace("{{metadata}}", dump(meta).rstrip()), encoding="utf-8")
    for folder in ("images", "code", "data"):
        (directory / folder).mkdir()
        (directory / folder / ".gitkeep").touch()
    return (directory / "index.qmd").relative_to(root)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--title", required=True)
    parser.add_argument("--slug")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--series")
    group.add_argument("--type", dest="kind", choices=SECTIONS, default="articles")
    parser.add_argument("--chapter", type=int)
    args = parser.parse_args()
    try:
        print(create_post(ROOT, **vars(args)))
    except (ContentError, OSError) as exc:
        parser.exit(1, f"{exc}\n")
