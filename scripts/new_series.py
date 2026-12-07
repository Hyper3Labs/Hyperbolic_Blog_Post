"""Create an independent series without replacing existing content."""
import argparse

from content import ROOT, ContentError, dump, is_slug, read_yaml


def create_series(root, slug, title):
    if not is_slug(slug):
        raise ContentError("Use lowercase letters, digits, and single hyphens for --slug.")
    if not title.strip() or "\n" in title:
        raise ContentError("Supply a nonempty, single-line title.")
    templates = root / "templates"
    meta = read_yaml(templates / "series.yml")
    meta.update(id=slug, title=title.strip())
    landing = (templates / "series.qmd").read_text(encoding="utf-8")
    directory = root / "series" / slug
    directory.mkdir(parents=False, exist_ok=False)
    (directory / "series.yml").write_text(dump(meta), encoding="utf-8")
    (directory / "index.qmd").write_text(landing, encoding="utf-8")
    (directory / "references.bib").write_text("% Add verified sources cited by the series.\n", encoding="utf-8")
    (directory / "chapters").mkdir()
    (directory / "chapters" / ".gitkeep").touch()
    return directory.relative_to(root)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--slug", required=True)
    parser.add_argument("--title", required=True)
    args = parser.parse_args()
    try:
        print(create_series(ROOT, args.slug, args.title))
    except (ContentError, OSError) as exc:
        parser.exit(1, f"{exc}\n")
