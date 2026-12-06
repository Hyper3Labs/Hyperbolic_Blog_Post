"""Validate authoring metadata and links before running Quarto."""
from collections import Counter
from pathlib import Path
import re
from urllib.parse import unquote, urlsplit

from content import (
    DIFFICULTIES, ROOT, ContentError, discover, is_slug, parse_date,
    public_chapter, read_page, read_yaml,
)

INLINE_LINK = re.compile(r"\[[^\]\n]*\]\(\s*<?([^\s)>]+)")
REF_LINK = re.compile(r"^\s*\[(?!\^)[^\]\n]+\]:\s*<?([^\s>]+)", re.MULTILINE)
HTML_LINK = re.compile(r"""(?:href|src)=["']([^"']+)["']""")
CODE_BLOCK = re.compile(r"^ {0,3}(\x60{3,}|~{3,})[^\n]*\n.*?^ {0,3}\1[ \t]*(?:\n|\Z)", re.M | re.S)
INLINE_CODE = re.compile(r"(\x60+)[^\n]*?\1")
EXTRA_FILES = {"bibliography", "csl", "image"}
COVER_TYPES = {'.avif', '.gif', '.jpeg', '.jpg', '.png', '.svg', '.webp'}
PUBLIC_DOWNLOADS = {".ipynb", ".csv", ".tsv", ".json", ".pdf", ".zip"}


def valid_text(value):
    return isinstance(value, str) and bool(value.strip()) and "\n" not in value


def valid_list(value):
    return isinstance(value, list) and all(valid_text(item) for item in value)


def https(value):
    if not valid_text(value):
        return False
    try:
        url = urlsplit(value)
        return url.scheme == "https" and bool(url.hostname) and not url.username
    except ValueError:
        return False


def site_url(value):
    return https(value) and not urlsplit(value).query and not urlsplit(value).fragment


def local_target(root, source, value):
    url = urlsplit(value)
    if url.scheme or url.netloc or not url.path:
        return None
    path = unquote(url.path)
    origin = root if path.startswith("/") else root / source.parent
    target = (origin / path.lstrip("/")).resolve()
    if not target.is_relative_to(root.resolve()):
        raise ValueError(f"Path leaves the repository: {value}")
    if target.is_dir():
        target = target / "index.qmd"
    if not target.is_file() and target.suffix == ".html":
        qmd = target.with_suffix(".qmd")
        if qmd.is_file():
            target = qmd
    return target.relative_to(root.resolve())


def link_targets(body):
    body = INLINE_CODE.sub("", CODE_BLOCK.sub("", body))
    for pattern in (INLINE_LINK, REF_LINK, HTML_LINK):
        yield from pattern.findall(body)


def validate(root=ROOT):
    errors = []
    series, pages = discover(root)
    authors = read_yaml(root / "config/authors.yml")
    settings = read_yaml(root / "config/site.yml")
    for key in ("name", "description"):
        if not valid_text(settings.get(key)):
            errors.append(f"config/site.yml: required value {key}")
    for key in ("website", "github", "huggingface", "official_article"):
        if not https(settings.get(key)):
            errors.append(f"config/site.yml: {key} must be an HTTPS URL")
    if settings.get("public_url") and not site_url(settings["public_url"]):
        errors.append("config/site.yml: public_url must be a site base URL")
    for identifier, author in authors.items():
        if not is_slug(identifier) or not isinstance(author, dict) or not valid_text(author.get("name")):
            errors.append(f"config/authors.yml: invalid author {identifier}")
            continue
        if author.get("url") and not https(author["url"]):
            errors.append(f"config/authors.yml: invalid profile URL for {identifier}")
        if "orcid" in author and not re.fullmatch(r"(?:\d{4}-){3}\d{3}[\dX]", str(author["orcid"])):
            errors.append(f"config/authors.yml: invalid ORCID for {identifier}")
        affiliations = author.get("affiliations", [])
        if not isinstance(affiliations, list) or any(
            not isinstance(item, dict) or not valid_text(item.get("name"))
            or ("url" in item and not https(item["url"])) for item in affiliations
        ):
            errors.append(f"config/authors.yml: invalid affiliations for {identifier}")

    def check_people(value, path, field, required=False):
        if not valid_list(value) or (required and not value):
            errors.append(f"{path}: {field} requires a list of contributor IDs")
        elif len(set(value)) != len(value) or any(identifier not in authors for identifier in value):
            errors.append(f"{path}: duplicate or unknown ID in {field}")

    identifiers = set()
    for slug, series_meta in series.items():
        path = Path("series") / slug / "series.yml"
        identifier = series_meta.get("id")
        if not is_slug(slug) or identifier != slug or slug in identifiers:
            errors.append(f"{path}: series ID must uniquely match its directory slug")
        identifiers.add(slug)
        for field in ("title", "description", "audience"):
            if not valid_text(series_meta.get(field)):
                errors.append(f"{path}: {field} is required")
        for field in ("objectives", "prerequisites"):
            value = series_meta.get(field)
            if not valid_list(value) or not value:
                errors.append(f"{path}: provide one or more {field}")
        if series_meta.get("difficulty") not in sorted(DIFFICULTIES):
            errors.append(f"{path}: invalid difficulty")
        if series_meta.get("status") not in ("draft", "published"):
            errors.append(f"{path}: status must be draft or published")
        check_people(series_meta.get("contributors"), path, "contributors",
                     series_meta.get("status") == "published")
        required = [path.with_name("index.qmd"), path.with_name("references.bib")]
        for resource in required:
            if not (root / resource).is_file():
                errors.append(f"{path}: missing {resource.name}")
        if "cover" in series_meta:
            if not valid_text(series_meta.get("cover-alt")):
                errors.append(f"{path}: cover-alt is required with a cover")
            cover = series_meta["cover"]
            try:
                target = local_target(root, path, cover)
                if target is None or not (root / target).is_file():
                    errors.append(f"{path}: missing local cover {cover}")
                elif target.suffix.lower() not in COVER_TYPES or not (target.is_relative_to('assets') or target.is_relative_to(path.parent / 'assets')):
                    errors.append(f"{path}: put the cover in the global or series assets directory")
            except (ValueError, TypeError, AttributeError):
                errors.append(f"{path}: invalid cover {cover}")

    blocked = set()
    published_ids = set()
    numbers = Counter()
    public_series = set()
    for path, (meta, _) in pages.items():
        for key in ("title", "description"):
            if not valid_text(meta.get(key)):
                errors.append(f"{path}: {key} is required")
        if type(meta.get("draft")) is not bool:
            errors.append(f"{path}: draft must be true or false")
        draft = meta.get("draft") is not False
        if draft:
            blocked.add(path)
        check_people(meta.get("authors"), path, "authors", required=not draft)
        check_people(meta.get("acknowledgments", []), path, "acknowledgments")
        if not valid_list(meta.get("categories")) or not meta["categories"]:
            errors.append(f"{path}: categories must contain one or more names")
        if meta.get("difficulty") not in sorted(DIFFICULTIES):
            errors.append(f"{path}: invalid difficulty")
        if type(meta.get("reading-minutes")) is not int or meta["reading-minutes"] < 1:
            errors.append(f"{path}: reading-minutes must be a positive integer")
        dates = {}
        for field in ("date", "date-modified"):
            if field in meta or (field == "date" and not draft):
                try:
                    dates[field] = parse_date(meta.get(field))
                except ValueError:
                    errors.append(f"{path}: invalid {field}")
        if "date-modified" in dates and ("date" not in dates or dates["date-modified"] < dates["date"]):
            errors.append(f"{path}: date-modified must be on or after date")
        namespace = path.parts[:2] if path.parts[0] == "series" else path.parts[:1]
        identifier = meta.get("id", "-".join((*namespace, path.parent.name)))
        if not is_slug(identifier) or identifier in published_ids or identifier in identifiers:
            errors.append(f"{path}: invalid or duplicate document ID")
        if is_slug(identifier):
            published_ids.add(identifier)
        if not is_slug(path.parent.name):
            errors.append(f"{path}: document directory must be a URL slug")
        if path.parts[0] == "series":
            slug = path.parts[1]
            if meta.get("series") != slug or slug not in series:
                errors.append(f"{path}: series must match the containing series")
            number = meta.get("chapter")
            if type(number) is not int or number < 1:
                errors.append(f"{path}: chapter must be a positive integer")
            else:
                numbers[slug, number] += 1
            if public_chapter(meta, series[slug]):
                public_series.add(slug)
            else:
                blocked.add(path)
        elif "series" in meta or "chapter" in meta:
            errors.append(f"{path}: series and chapter are for series chapters")

        for key in EXTRA_FILES | {"downloads"}:
            if key not in meta:
                continue
            value = meta[key]
            values = [value] if isinstance(value, str) and key != "downloads" else value
            if not valid_list(values) or not values or (key in {"csl", "image"} and len(values) != 1):
                errors.append(f"{path}: invalid {key}")
                continue
            for value in values:
                try:
                    target = local_target(root, path, value)
                    if target is None or not (root / target).is_file():
                        errors.append(f"{path}: missing local {key} file {value}")
                    elif key == "downloads" and (target.suffix.lower() not in PUBLIC_DOWNLOADS
                                                 or not target.is_relative_to(path.parent)):
                        errors.append(f"{path}: unsupported download {value}")
                except ValueError as exc:
                    errors.append(f"{path}: {exc}")
        if "image" in meta and not valid_text(meta.get("image-alt")):
            errors.append(f"{path}: image-alt is required with a preview image")

    for (slug, number), count in numbers.items():
        if count > 1:
            errors.append(f"series/{slug}: duplicate chapter {number}")
    for slug in series.keys() - public_series:
        blocked.add(Path("series") / slug / "index.qmd")

    static_pages = [Path(name) for name in ("index.qmd", "about.qmd", "contributors.qmd")]
    for directory in ("series", "demos", "articles", "paper-reviews", "tutorials"):
        static_pages.extend(path.relative_to(root) for path in (root / directory).glob("index.qmd"))
    for source in (root / "demos").glob("*/index.qmd"):
        demo_path = source.relative_to(root)
        static_pages.append(demo_path)
        demo_meta, _ = read_page(source)
        if demo_meta.get("draft") is True:
            blocked.add(demo_path)
        if "draft" in demo_meta and type(demo_meta["draft"]) is not bool:
            errors.append(f"{demo_path}: draft must be true or false")
    static_pages.extend(Path("series") / slug / "index.qmd" for slug in series)
    public_downloads = set()
    for path in (*static_pages, *pages):
        if not (root / path).is_file():
            continue
        meta, body = pages[path] if path in pages else read_page(root / path)
        if path not in blocked and valid_list(meta.get("downloads", [])):
            for value in meta.get("downloads", []):
                try:
                    target = local_target(root, path, value)
                    if target is None or not (root / target).is_file() or not target.is_relative_to(path.parent) or target.suffix.lower() not in PUBLIC_DOWNLOADS:
                        errors.append(f"{path}: invalid download {value}")
                    else:
                        public_downloads.add(target)
                except ValueError as exc:
                    errors.append(f"{path}: {exc}")
        for value in link_targets(body):
            try:
                target = local_target(root, path, value)
                if target is not None and not (root / target).is_file():
                    errors.append(f"{path}: broken link or image {value}")
                if path not in blocked and target in blocked:
                    errors.append(f"{path}: public link points to an unpublished page {value}")
                if path not in blocked and target and target.suffix.lower() == ".ipynb" and target not in public_downloads:
                    errors.append(f"{path}: declare the notebook as a download {value}")
            except ValueError as exc:
                errors.append(f"{path}: {exc}")
    return errors


if __name__ == "__main__":
    try:
        issues = validate()
    except (ContentError, OSError) as exc:
        raise SystemExit(str(exc))
    if issues:
        raise SystemExit("\n".join(issues))
    print("Content metadata and source links passed.")
