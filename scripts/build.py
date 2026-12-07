"""Stage reviewed content and render an isolated Quarto website."""
import argparse
from datetime import datetime, time, timezone
from email.utils import format_datetime
from html import escape
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
from urllib.parse import urljoin, urlsplit
from xml.etree import ElementTree as ET

from content import ROOT, SECTIONS, ContentError, discover, dump, output_path, page_text, parse_date, public_chapter, read_page, read_yaml
from validate_content import local_target, site_url, validate
from validate_site import verify

MARKER = re.compile(r"<!-- platform:([a-z-]+) -->")
PUBLIC_ASSETS = {".avif", ".gif", ".jpeg", ".jpg", ".png", ".svg", ".webp", ".mp4", ".webm", ".vtt"}
ASSET_DIRECTORIES = {"assets", "images"}
PUBLIC_DATA = {".ipynb", ".csv", ".tsv", ".json", ".pdf", ".zip"}
HUBS = [Path(name) for name in ("index.qmd", "about.qmd", "contributors.qmd",
        "series/index.qmd", "demos/index.qmd", *(f"{section}/index.qmd" for section in SECTIONS))]


def relative(source, target):
    return os.path.relpath(target, source.parent).replace(os.sep, "/")


def href(source, target):
    return escape(relative(source, target), quote=True)


def copy(root, stage, path):
    target = stage / path
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(root / path, target)


def author_label(authors, identifier):
    person = authors[identifier]
    name = escape(person["name"])
    if "url" in person:
        return f'<a href="{escape(person["url"], quote=True)}">{name}</a>'
    return name


def post_list(source, posts, empty):
    if not posts:
        return f'<p class="index-empty">{escape(empty)}</p>'
    rows = []
    for path, meta in posts:
        kind = SECTIONS[path.parts[0]]
        if "Technical demonstration" in meta["categories"]:
            kind = "Technical demonstration"
        details = " · ".join([kind, parse_date(meta["date"]).strftime("%d %b %Y"), f'{meta["reading-minutes"]} min'])
        rows.append(f'<li><a href="{href(source, path)}">{escape(meta["title"])}</a>'
                    f'<p>{escape(meta["description"])}</p>'
                    f'<span class="list-meta">{escape(details)}</span></li>')
    return '<ul class="editorial-list">\n' + "\n".join(rows) + "\n</ul>"


def series_list(root, source, series, chapters):
    if not series:
        return '<p class="index-empty">Educational series will appear here as chapters are published.</p>'
    rows = []
    for slug, meta in series.items():
        path = Path("series") / slug / "index.qmd"
        total = sum(chapter["reading-minutes"] for _, chapter in chapters[slug])
        count = len(chapters[slug])
        length = f'{count} {"chapter" if count == 1 else "chapters"} · {total} min'
        cover = ""
        if "cover" in meta:
            asset = local_target(root, path, meta["cover"])
            if asset is not None:
                cover = f'<img class="series-cover" src="{href(source, asset)}" alt="{escape(meta["cover-alt"], quote=True)}" loading="lazy">'
        rows.append(f'<li>{cover}<a href="{href(source, path)}">{escape(meta["title"])}</a>'
                    f'<p>{escape(meta["description"])}</p>'
                    f'<span class="list-meta">{escape(meta["difficulty"])} · {length}</span></li>')
    return '<ul class="editorial-list">\n' + "\n".join(rows) + "\n</ul>"


def chapter_list(chapters):
    if not chapters:
        return '<p class="index-empty">This series has no chapters yet.</p>'
    rows = []
    for path, meta in chapters:
        label = escape(meta["title"]) + (" (draft)" if meta["draft"] else "")
        rows.append(f'<li value="{meta["chapter"]}"><a href="{href(Path("index.qmd"), Path(*path.parts[2:]))}">{label}</a>'
                    f' <span class="list-meta">· {meta["reading-minutes"]} min</span></li>')
    return '<ol class="chapter-list">\n' + "\n".join(rows) + "\n</ol>"


def series_intro(source, meta, authors, path):
    details = [("Audience", escape(meta["audience"])), ("Difficulty", escape(meta["difficulty"]))]
    for field in ("prerequisites", "objectives"):
        items = "".join(f"<li>{escape(item)}</li>" for item in meta[field])
        details.append(("Learning objectives" if field == "objectives" else "Prerequisites", f"<ul>{items}</ul>"))
    if meta["contributors"]:
        details.append(("Contributors", ", ".join(author_label(authors, author) for author in meta["contributors"])))
    if meta["status"] == "draft":
        details.append(("Status", "Draft curriculum"))
    cover = ""
    if "cover" in meta:
        cover = f'<p><img src="{escape(meta["cover"], quote=True)}" alt="{escape(meta["cover-alt"], quote=True)}"></p>\n'
    references = source / path.with_name("references.bib")
    if re.search(r"(?m)^\s*@\w+\s*[{(]", references.read_text(encoding="utf-8")):
        details.append(("References", "Source citations are linked from the chapters."))
    html = "\n".join(f"<dt>{name}</dt><dd>{value}</dd>" for name, value in details)
    return f'<div class="series-overview">\n{cover}<dl>\n{html}\n</dl>\n</div>'


def chapter_footer(path, items, overview):
    related = [(target, meta) for target, meta in items if target != path]
    related.sort(key=lambda item: abs(item[1]["chapter"] - next(m["chapter"] for p, m in items if p == path)))
    links = " · ".join(f'<a href="{href(path, target)}">{escape(meta["title"])}</a>'
                       for target, meta in related[:2])
    return ('\n\n<div class="chapter-extra">\n'
            + (f'<p><strong>Related chapters</strong> · {links}</p>\n' if links else '\n')
            + f'<p><a href="{href(path, overview)}">Back to the series overview</a></p>\n</div>\n')


def write_feed(target, settings, recent, base):
    rss = ET.Element("rss", {"version": "2.0"})
    channel = ET.SubElement(rss, "channel")
    for key, value in {"title": settings["name"] + " Research and Learning",
                       "description": settings["description"], "link": base}.items():
        ET.SubElement(channel, key).text = value
    for path, meta in recent:
        item = ET.SubElement(channel, "item")
        url = urljoin(base, output_path(path))
        published = datetime.combine(parse_date(meta["date"]), time.min, timezone.utc)
        for key, value in {"title": meta["title"], "description": meta["description"], "link": url,
                           "guid": url, "pubDate": format_datetime(published, usegmt=True)}.items():
            ET.SubElement(item, key).text = value
        for category in meta["categories"]:
            ET.SubElement(item, "category").text = category
    ET.ElementTree(rss).write(target, encoding="utf-8", xml_declaration=True)


def prepare(root, stage, *, preview=False, base=None):
    series, metadata = discover(root)
    config = read_yaml(root / "_quarto.yml")
    settings = read_yaml(root / "config/site.yml")
    authors = read_yaml(root / "config/authors.yml")
    base = base or settings.get("public_url") or None
    if base and not site_url(base):
        raise ContentError("The public site URL must be an HTTPS base URL without a query or fragment.")
    if base:
        base = base.rstrip("/") + "/"
    if preview:
        base = None

    chapters = {
        slug: sorted(((path, meta) for path, (meta, _) in metadata.items()
                      if path.parts[:2] == ("series", slug) and (preview or public_chapter(meta, guide))),
                     key=lambda item: item[1]["chapter"])
        for slug, guide in series.items()
    }
    public_series = {slug: meta for slug, meta in series.items() if preview or chapters[slug]}
    posts = {path: meta for path, (meta, _) in metadata.items() if path.parts[0] in SECTIONS and
             (preview or not meta["draft"])}
    published = sorted(((path, meta) for path, meta in posts.items() if not meta["draft"]),
                       key=lambda item: (parse_date(item[1]["date"]), item[0]), reverse=True)
    recent = published[:10]
    demos = {path.relative_to(root): read_page(path) for path in (root / "demos").glob("*/index.qmd")}
    demo_pages = {path for path, (meta, _) in demos.items() if preview or not meta.get("draft")}
    visible = set(HUBS) | demo_pages
    visible.update(posts)
    visible.update(Path("series") / slug / "index.qmd" for slug in public_series)
    visible.update(path for items in chapters.values() for path, _ in items)

    resources = set()
    for folder in ("assets", "styles"):
        for path in (root / folder).rglob("*"):
            if not path.is_file() or path.is_symlink() or any(part.startswith(".") for part in path.relative_to(root).parts):
                continue
            resource = path.relative_to(root)
            copy(root, stage, resource)
            if resource.suffix not in (".scss", ".csl"):
                resources.add(resource.as_posix())

    website = config["website"]
    website.update(title=settings["name"], description=settings["description"])
    site_links = [{"text": text, "href": settings[key]} for key, text in
                  (("website", "Hyper3Labs"), ("github", "GitHub"), ("huggingface", "Hugging Face"))]
    website["page-footer"] = {"left": settings["name"] + " · Research and learning",
                              "right": site_links + ([{"text": "RSS", "href": base + "feed.xml"}] if base else [])}
    sidebar = []
    for slug, guide in public_series.items():
        overview = f"series/{slug}/index.qmd"
        sidebar.append({"id": slug, "title": guide["title"], "style": "docked",
                        "collapse-level": 2, "contents": [
                            {"text": "Series overview", "href": overview},
                            {"section": "Chapters", "contents": [
                                {"text": f'{meta["chapter"]}. {meta["title"]}' + (" (draft)" if meta["draft"] else ""),
                                 "href": path.as_posix()} for path, meta in chapters[slug]]},
                        ]})
    if sidebar:
        website["sidebar"] = sidebar
    if base:
        website.update({"site-url": base, "open-graph": True, "twitter-card": True,
                        "image": "assets/diagrams/social-preview.png",
                        "image-alt": "Poincaré disk geodesics and concentric radial distance rings"})
        write_feed(stage / "feed.xml", settings, published[:20], base)
        resources.add("feed.xml")

    for path in sorted(visible):
        meta, body = metadata[path] if path in metadata else read_page(root / path)
        meta = dict(meta)
        markers = {}
        if path == Path("index.qmd"):
            markers.update(latest=post_list(path, recent, "New publications will appear here."),
                           featured=series_list(root, path, public_series, chapters),
                           **{"official-home": f'<a href="{escape(settings["website"])}">Visit the official website</a>'})
        if path == Path("series/index.qmd"):
            markers["series"] = series_list(root, path, public_series, chapters)
        if path == Path("about.qmd"):
            markers["official-about"] = f'Visit the [Hyper3Labs website]({settings["website"]}) and read [The Geometry Mistake Behind Modern Embedding Models]({settings["official_article"]}).'
        if path == Path("contributors.qmd"):
            markers["contributors"] = "\n".join(
                "- " + author_label(authors, identifier) for identifier in sorted(authors))
        if path.as_posix() in [f"{section}/index.qmd" for section in SECTIONS]:
            section = path.parts[0]
            items = [(target, item) for target, item in published if target.parts[0] == section]
            if preview:
                items += [(target, {**item, "title": item["title"] + " (draft)", "date": item.get("date") or "1970-01-01"})
                          for target, item in posts.items() if target.parts[0] == section and item["draft"]]
            if items:
                meta["listing"] = {"contents": [relative(path, target) for target, _ in items],
                                   "type": "default", "fields": ["title", "description", "date", "categories"],
                                   "categories": True, "sort": "date desc"}
                markers[section] = '<h2 class="visually-hidden">Publication index</h2>'
            else:
                markers[section] = '<p class="index-empty">No publications in this section yet.</p>'

        if path.parts[0] == "series" and len(path.parts) == 3:
            slug = path.parts[1]
            guide = public_series[slug]
            meta.update(title=guide["title"], description=guide["description"], sidebar=slug)
            markers.update({"series-intro": series_intro(root, guide, authors, path),
                            "chapters": chapter_list(chapters[slug])})
        if meta.pop("draft", False):
            body = '::: {.callout-warning title="Draft · local preview"}\nThis material is under editorial development.\n:::\n\n' + body
        if path in metadata:
            people = meta.pop("authors")
            if people:
                meta["author"] = [authors[identifier] for identifier in people]
            minutes = f'{meta["reading-minutes"]} min read'
            context = escape(minutes + " · " + meta["difficulty"])
            if path.parts[0] == "series":
                slug = path.parts[1]
                guide = series[slug]
                overview = Path("series") / slug / "index.qmd"
                meta.update(sidebar=slug, toc=True, **{"number-sections": True})
                context = f'<a href="{href(path, overview)}">{escape(guide["title"])}</a> · Chapter {meta["chapter"]} · {context}'
                bibliography = overview.with_name("references.bib")
                if "bibliography" not in meta and re.search(r"(?m)^\s*@\w+\s*[{(]", (root / bibliography).read_text(encoding="utf-8")):
                    meta["bibliography"] = relative(path, bibliography)
                body += chapter_footer(path, chapters[slug], overview)
            body = f'<p class="chapter-context">{context}</p>\n\n' + body
            acknowledgments = meta.get("acknowledgments", [])
            if acknowledgments:
                body += "\n\n## Acknowledgments {#acknowledgments}\n\n" + ", ".join(
                    author_label(authors, identifier) for identifier in acknowledgments) + ".\n"

        for glance in ("bibliography", "csl", "image"):
            values = meta.get(glance, [])
            for value in [values] if isinstance(values, str) else values:
                resource = local_target(root, path, value)
                if resource is not None and (root / resource).is_file():
                    copy(root, stage, resource)
                    if glance == "image":
                        resources.add(resource.as_posix())
        for value in meta.pop("downloads", []):
            resource = local_target(root, path, value)
            if resource is not None and resource.suffix.lower() in PUBLIC_DATA:
                copy(root, stage, resource)
                resources.add(resource.as_posix())
        if path in metadata or path in demo_pages or (path.parts[0] == "series" and len(path.parts) == 3):
            for folder in ASSET_DIRECTORIES:
                for file in (root / path.parent / folder).rglob("*"):
                    if file.is_file() and not file.is_symlink() and file.suffix.lower() in PUBLIC_ASSETS:
                        resource = file.relative_to(root)
                        copy(root, stage, resource)
                        resources.add(resource.as_posix())

        body = MARKER.sub(lambda match: markers[match[1]], body)
        if path in metadata or meta.get("toc") or meta.get("listing"):
            module = href(path, Path("assets/js/reading.js"))
            body += f'\n\n<script type="module" src="{module}"></script>\n'
        if base:
            meta.setdefault("image", relative(path, Path("assets/diagrams/social-preview.png")))
            meta.setdefault("image-alt", website["image-alt"])
            page_url = escape(urljoin(base, output_path(path)), quote=True)
            extras = {"text": f'<link rel="canonical" href="{page_url}">\n'
                      f'<link rel="alternate" type="application/rss+xml" title="Latest publications" href="{escape(base, quote=True)}feed.xml">'}
            head = meta.get("include-in-header", [])
            head = head if isinstance(head, list) else [head]
            meta["include-in-header"] = head + [extras]
        target = stage / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(page_text(meta, body), encoding="utf-8")

    for path in [Path("_metadata.yml"), *(Path(section) / "posts/_metadata.yml" for section in SECTIONS)]:
        if (stage / path.parent).is_dir():
            copy(root, stage, path)
    (stage / "404.html").write_text((root / "404.html").read_text(encoding="utf-8").replace(
        "__SITE_HOME__", escape(urlsplit(base).path if base else "/", quote=True)), encoding="utf-8")
    resources.add("404.html")
    config["project"].update(render=[path.as_posix() for path in sorted(visible)], resources=sorted(resources))
    (stage / "_quarto.yml").write_text(dump(config), encoding="utf-8")
    excluded = set(metadata) | set(demos) | {Path("series") / slug / "index.qmd" for slug in series}
    return visible, excluded - visible, base


def install_site(source, destination):
    """Replace a successful artifact while preserving a previous build on failure."""
    lock = destination.with_name(destination.name + ".lock")
    try:
        lock.mkdir()
    except FileExistsError as exc:
        raise ContentError(f"Another build is installing {destination}.") from exc
    backup = source.with_name("previous-site")
    try:
        if destination.exists():
            destination.rename(backup)
        try:
            source.rename(destination)
        except OSError:
            if backup.exists():
                backup.rename(destination)
            raise
    finally:
        lock.rmdir()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--preview", action="store_true", help="Serve a local snapshot, including drafts.")
    parser.add_argument("--port", type=int, default=4200)
    parser.add_argument("--site-url", default=os.environ.get("PAGES_SITE_URL"))
    args = parser.parse_args()

    issues = validate()
    if issues:
        raise ContentError("\n".join(issues))
    quarto = shutil.which("quarto")
    if not quarto:
        raise ContentError("Install Quarto and add it to PATH.")
    builds = ROOT / ".build"
    builds.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=builds, ignore_cleanup_errors=args.preview) as directory:
        stage = Path(directory)
        visible, excluded, base = prepare(ROOT, stage, preview=args.preview, base=args.site_url)
        command = ["preview", "--host", "127.0.0.1", "--port", str(args.port), "--no-browser"] if args.preview else ["render"]
        subprocess.run([quarto, *command], cwd=stage, check=True)
        if not args.preview:
            artifact = stage / "_site"
            verify(artifact, visible, excluded, base)
            install_site(artifact, ROOT / "_site")
            print(f"Validated {len(visible)} pages. Production output is in _site/.")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("Build stopped.")
    except (ContentError, OSError, subprocess.CalledProcessError) as exc:
        raise SystemExit(str(exc))
