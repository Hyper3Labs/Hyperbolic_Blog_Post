"""Check generated page paths, fragments, search, sitemap and RSS."""
from html.parser import HTMLParser
from pathlib import Path, PurePosixPath
import json
import posixpath
from urllib.parse import unquote, urlsplit
from xml.etree import ElementTree as ET

from content import ContentError, output_path


class Document(HTMLParser):
    def __init__(self, source):
        super().__init__()
        self.ids = set()
        self.links = []
        self.feed(source)

    def handle_starttag(self, tag, attrs):
        for name, value in attrs:
            if name == "id" and value:
                self.ids.add(value)
            if value and name in ("href", "src", "poster"):
                self.links.append(value)


def verify(site, visible, excluded, base=None):
    expected = {output_path(path) for path in visible} | {"404.html"}
    banned_paths = {output_path(path) for path in excluded}
    documents = {path.relative_to(site).as_posix(): Document(path.read_text(encoding="utf-8"))
                 for path in site.rglob("*.html")}
    errors = []
    missing = expected - documents.keys()
    if missing:
        errors.append(f"Missing rendered pages: {', '.join(sorted(missing))}")
    unexpected = documents.keys() - expected
    if unexpected:
        errors.append(f"Unexpected rendered pages: {', '.join(sorted(unexpected))}")

    base_url = urlsplit(base or "")
    prefix = base_url.path or "/"

    def resolve(page, url):
        target = urlsplit(url)
        if target.scheme or target.netloc:
            if not base or target.netloc != base_url.netloc:
                return None, None
        path = unquote(target.path)
        if not path:
            return page, unquote(target.fragment)
        if path.startswith("/"):
            if not path.startswith(prefix):
                raise ValueError("root-relative URL bypasses the Pages subpath")
            path = path[len(prefix):]
        else:
            path = posixpath.join(posixpath.dirname(page), path)
        path = posixpath.normpath(path)
        if path == "." or path.endswith("/") or (site / path).is_dir():
            path = posixpath.join(path, "index.html")
        if path == ".." or path.startswith("../") or PurePosixPath(path).is_absolute():
            raise ValueError("URL leaves the site")
        return path, unquote(target.fragment)

    def check(page, url):
        try:
            target, fragment = resolve(page, url)
        except ValueError as exc:
            errors.append(f"{page}: {url} ({exc})")
            return
        if target is None:
            return
        if target in banned_paths or not (site / target).is_file():
            errors.append(f"{page}: missing or unpublished {url}")
        elif fragment and target in documents and fragment not in documents[target].ids:
            errors.append(f"{page}: missing anchor {url}")

    for page, document in documents.items():
        for url in document.links:
            check(page, url)

    search = site / "search.json"
    if not search.is_file():
        errors.append("Search index is missing.")
    else:
        for entry in json.loads(search.read_text(encoding="utf-8")):
            check("index.html", entry["href"])

    listings = site / "listings.json"
    if listings.is_file():
        for listing in json.loads(listings.read_text(encoding="utf-8")):
            for value in [listing["listing"], *listing["items"]]:
                check("index.html", value.lstrip("/"))

    if base:
        for name in ("feed.xml", "sitemap.xml"):
            if not (site / name).is_file():
                errors.append(f"{name} is missing.")
                continue
            for element in ET.parse(site / name).getroot().iter():
                if element.tag.rsplit("}", 1)[-1] in {"loc", "link"} and element.text:
                    check("index.html", element.text)
    for file in site.rglob("*"):
        if file.is_file() and (file.suffix in (".qmd", ".md", ".py", ".bib", ".csl", ".yml", ".scss")
                               or any(part in {"scripts", "templates", "config", "tests", "_freeze"} for part in file.relative_to(site).parts)):
            errors.append(f"Private source in artifact: {file.relative_to(site)}")
    if errors:
        raise ContentError("\n".join(dict.fromkeys(errors)))
