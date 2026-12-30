"""Lanyon plugin: turn [[Page-Name]] in Markdown into a link to that page, and
[[Page-Name#heading]] into a link to a heading on it.

Runs on `.md` files before they are converted, and looks the name up in
the site's pages and posts. See README.md for how a page is chosen.
"""
import re
import unicodedata
from html import escape
from pathlib import PurePath, PurePosixPath
from urllib.parse import quote

from lanyon.builtin.text_case import kebab_case

# Pages that can be linked to. A theme's stylesheet can have front matter, and
# so be in site.pages, but [[Style]] shouldn't link to it.
PAGE_TYPES = {"", ".html", ".htm", ".xhtml", ".php", ".md", ".markdown"}

# The first alternatives match text where [[...]] is not a link: escaped
# characters, code, comments, HTML tags, and existing links.
_TOKEN = re.compile(
    r"""
      \\[^\w\s]
    | ^[ \t>]*(?:(?:[-*+]|\d+[.)])[ \t]+)?
        (?P<fence>`{3,}(?=[^`\n]*$)|~{3,}).*?
        (?:^[ \t>]*(?P=fence)[`~]*[ \t]*$|\Z)
    | (?P<ticks>`+)(?!`)(?:(?!\n[ \t]*\n).)+?(?<!`)(?P=ticks)(?!`)
    | `+
    | <!--.*?-->
    | <(?P<raw>a|pre|code|script|style|textarea)\b[^<>]*>.*?</(?P=raw)\s*>
    | </?[a-z][^<>]*>
    | (?<!!)\[\[(?P<name>[^\[\]|\n]+?)(?:\\?\|(?P<text>(?:(?!\]\])[^\n])+))?\]\](?![(\[])
    """,
    re.DOTALL | re.IGNORECASE | re.MULTILINE | re.VERBOSE,
)

_LIST_ITEM = re.compile(r"[ ]*(?:[-*+]|\d+[.)]|\[\^[^\]]+\]:)[ ]+(?=\S)")


def register(lanyon):
    for extension in (".md", ".markdown"):
        lanyon.file_type(extension, link_pages)


def link_pages(content, page, site):
    if "[[" not in content:
        return None
    # all_pages also has posts and other collections, which site.pages leaves out.
    index = _index(site.get("all_pages") or site.get("pages") or [])
    code = _indented_code(content)

    def replace(match):
        if match["name"] is None or any(start <= match.start() < end for start, end in code):
            return match[0]
        name = match["name"].strip()
        target, heading = _find(name, page, index), ""
        if target is None and "#" in name:  # looked up whole first, for titles like "C#"
            page_name, _, heading = (part.strip() for part in name.rpartition("#"))
            if heading and not page_name:  # a heading on this page
                return _link(f"#{_heading_id(heading, content)}", match["text"], heading)
            target = _find(page_name, page, index) if heading else None
        if target is None:
            print(f"WARNING: wikilinks: {page.get('path')}: no page matches [[{name}]]")
            return match[0]
        url = _with_baseurl(str(target["url"]), site) + (f"#{_heading_id(heading, target.get('content'))}" if heading else "")
        return _link(url, match["text"], str(target.get("title") or name))

    return _TOKEN.sub(replace, content)


def _with_baseurl(url, site):
    """The url of a page on a site that is served from a subfolder, such as /wiki."""
    folder = str(site.get("baseurl") or "").strip("/")
    return f"/{folder}{url}" if folder and url.startswith("/") else url


def _link(url, text, default_text):
    # HTML rather than a Markdown link, so that it also works inside HTML
    # blocks, where Markdown isn't converted.
    return f'<a href="{_literal(url)}">{(text or "").strip() or _literal(default_text)}</a>'


def _heading_id(heading, source):
    """The id, for use in a URL, of a heading named by its text or id.

    Plugins that add ids to headings use kebab_case too. An id written by hand
    in the page's source can be anything, so it is used as it is.
    """
    by_hand = re.search(rf"""<[^<>]*\sid\s*=\s*(["']?){re.escape(heading)}\1[\s/>]""", str(source or ""))
    return quote(heading if by_hand else kebab_case(heading) or "section")


def _literal(text):
    """Escape text for HTML, and so that Markdown doesn't format it."""
    return re.sub(r"[\\`*_\[\]|~]", lambda m: f"&#{ord(m[0])};", escape(text))


def _indented_code(content):
    """(start, end) of each line of code marked by indenting it four spaces."""
    ranges = []
    lists = [0]  # how far the text of each open list item is indented
    after_blank, in_code = True, False
    position = 0
    for raw in content.splitlines(keepends=True):
        start, position = position, position + len(raw)
        line = raw.expandtabs(4)
        if not line.strip():
            after_blank = True
            continue
        indent = len(line) - len(line.lstrip())
        if after_blank:
            while indent < lists[-1]:
                lists.pop()
        in_code = indent >= lists[-1] + 4 and (after_blank or in_code)
        after_blank = False
        if in_code:
            ranges.append((start, position))
        elif item := _LIST_ITEM.match(line):
            while indent < lists[-1]:
                lists.pop()
            # Footnotes continue at four spaces, however long their label is.
            lists.append(indent + 4 if "[^" in item[0] else item.end())
    return ranges


# --- Finding the page ---

def _spelling(name):
    """Ignore case, and treat spaces, hyphens and underscores as the same."""
    name = unicodedata.normalize("NFKC", name).casefold()
    return re.sub(r"[\s_-]+", "-", name).strip("-")


def _no_punctuation(name):
    """As _spelling, and ignore punctuation that filenames tend to leave out."""
    return _spelling(re.sub(r"""[.,](?!\w)|['"‘’“”:;!?()&]""", "", name))


# How names are compared, best match first.
_COMPARISONS = (str, _spelling, _no_punctuation)

_cache = (None, None)


def _index(pages):
    """(comparison, {name: [page, ...]}) pairs, in the order to search them.

    There is one per comparison for titles, then one per comparison for filenames.
    """
    global _cache
    if _cache[0] is not pages:  # otherwise this is another file in the same build
        titles, files = [[{} for _ in _COMPARISONS] for _ in range(2)]
        for page in pages:
            if not {PurePath(str(page[k])).suffix.lower() for k in ("path", "url")} & PAGE_TYPES:
                continue
            title = str(page.get("title") or "").strip()
            for tables, names in ((titles, [title]), (files, list(_file_names(str(page["path"]))))):
                for compare, found in zip(_COMPARISONS, tables):
                    # A set, as several of a page's names can compare the same.
                    for key in {compare(name) for name in names} - {""}:
                        found.setdefault(key, []).append(page)
        index = [*zip(_COMPARISONS, titles), *zip(_COMPARISONS, files)]
        _cache = (pages, index)
    return _cache[1]


def _file_names(path):
    """What a file can be called: for a/b.md, "b", "a/b", "/a/b", and the same with ".md"."""
    path = PurePosixPath(path.lstrip("/"))
    paths = [path, path.parent / path.stem]
    if undated := re.sub(r"^\d{4}-\d{1,2}-\d{1,2}-", "", path.stem):
        paths.append(path.parent / undated)  # 2026-12-29-news.md is also "news"
    if path.stem == "index" and len(path.parts) > 1:
        paths.append(path.parent)  # docs/index.md is also "docs"
    for p in paths:
        for i in range(len(p.parts)):
            yield "/".join(p.parts[i:])
        yield f"/{p}"


def _find(name, page, index):
    folder = PurePosixPath(str(page.get("path", ""))).parent

    def rank(target):
        path = PurePosixPath(str(target["path"]))
        return path.parent != folder, len(path.parts), str(path)

    for compare, found in index:
        if matches := found.get(compare(name)):
            return min(matches, key=rank)
    return None
