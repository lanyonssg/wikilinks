import contextlib
import io
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import wikilinks  # noqa: E402


def make_page(path, title=None, url=None):
    page = {"path": path, "url": url or "/" + path.replace(".md", ".html")}
    if title:
        page["title"] = title
    return page


def convert(content, *pages, path="index.md"):
    """Returns (converted content, what was printed)."""
    output = io.StringIO()
    with contextlib.redirect_stdout(output):
        result = wikilinks.link_pages(content, {"path": path}, {"pages": list(pages)})
    return content if result is None else result, output.getvalue()


ABOUT = make_page("about-us.md", "About us")
LINK = '<a href="/about-us.html">About us</a>'


class LinkTest(unittest.TestCase):
    def check(self, content, expected, *pages):
        self.assertEqual(convert(content, *(pages or [ABOUT])), (expected, ""))

    def test_links(self):
        self.check("See [[About-Us]], [[about us]].", f"See {LINK}, {LINK}.")

    def test_own_text(self):
        self.check("[[About-Us|who *we* are]]", '<a href="/about-us.html">who *we* are</a>')
        self.check(r"| [[About-Us\|us]] |", '| <a href="/about-us.html">us</a> |')

    def test_text_without_title(self):
        self.check("[[Setup]]", '<a href="/setup.html">Setup</a>', make_page("setup.md"))

    def test_title_and_url_are_escaped(self):
        self.check("[[x]]", '<a href="/a&amp;b">&lt;b&gt; &#42;a&#124;b&#42;</a>',
                   make_page("x.md", "<b> *a|b*", "/a&b"))

    def test_inside_html_block(self):
        self.check("<div>\n[[About-Us]]\n</div>", f"<div>\n{LINK}\n</div>")

    def test_not_links(self):
        for content in (
            "`[[About-Us]]`", "`` ` [[About-Us]] ``", "```\n[[About-Us]]\n```", "~~~ md\n\n[[About-Us]]\n~~~",
            "- ```\n  [[About-Us]]\n  ```", "```\n[[About-Us]]", "    [[About-Us]]", "text\n\n\t[[About-Us]]\n",
            "- item\n\n      [[About-Us]]", r"\[[About-Us]]", "<!-- [[About-Us]] -->",
            '<img alt="[[About-Us]]">', "<pre>[[About-Us]]</pre>", '<a href="/x">[[About-Us]]</a>',
            "[[About-Us]](https://example.com)", "![[About-Us]]", "[[]]", "[About-Us]",
        ):
            with self.subTest(content):
                self.check(content, content)

    def test_links_near_code(self):
        for content in (
            "a ` b [[About-Us]]", "```\nx\n```\n[[About-Us]]", "- item\n\n    [[About-Us]]",
            "1. one\n   - two\n\n     [[About-Us]]", "text\n    [[About-Us]]", "[^1]: note\n\n    [[About-Us]]",
            "`a`\n\n`b` [[About-Us]]",
        ):
            with self.subTest(content):
                self.check(content, content.replace("[[About-Us]]", LINK))

    def test_no_match(self):
        text, output = convert("[[Nowhere]] [[About-Us]]", ABOUT, path="docs/a.md")
        self.assertEqual(text, f"[[Nowhere]] {LINK}")
        self.assertEqual(output, "WARNING: wikilinks: docs/a.md: no page matches [[Nowhere]]\n")


class MatchTest(unittest.TestCase):
    def check(self, name, expected, *paths, path="index.md"):
        pages = [p if isinstance(p, dict) else make_page(p) for p in paths]
        text, output = convert(f"[[{name}|x]]", *pages, path=path)
        self.assertEqual(text, f'<a href="{expected}">x</a>' if expected else f"[[{name}|x]]")

    def test_title(self):
        self.check("Getting Started", "/a.html", make_page("a.md", "Getting started"))

    def test_punctuation(self):
        page = make_page("a.md", "What's new?")
        self.check("Whats-New", "/a.html", page)
        self.check("C++", None, make_page("c.md", "C"))
        self.check("v1.2", None, make_page("v12.md"))

    def test_exact_spelling_first(self):
        self.check("Page-Name", "/b/Page-Name.html", "page_name.md", "b/Page-Name.md")

    def test_filename_before_title(self):
        self.check("setup", "/z/setup.html", make_page("a.md", "setup"), "z/setup.md")

    def test_same_folder_then_shallowest(self):
        paths = ("a/b/setup.md", "c/setup.md", "d/e/setup.md")
        self.check("setup", "/d/e/setup.html", *paths, path="d/e/other.md")
        self.check("setup", "/c/setup.html", *paths)

    def test_paths(self):
        paths = ("setup.md", "docs/setup.md", "old/docs/setup.md")
        self.check("Docs/Setup", "/docs/setup.html", *paths)
        self.check("old/docs/setup.md", "/old/docs/setup.html", *paths)
        self.check("/setup", "/setup.html", *paths, path="docs/a.md")
        self.check("elsewhere/setup", None, *paths)

    def test_index_is_named_after_its_folder(self):
        self.check("Docs", "/docs/", make_page("docs/index.md", url="/docs/"))

    def test_assets_are_not_pages(self):
        self.check("style", None, "assets/style.css")

    def test_posts(self):
        self.check("Big-News", "/news.html", make_page("_posts/2026-12-29-big-news.md", url="/news.html"))
        post = make_page("_posts/a.md", "Post")
        site = {"pages": [ABOUT], "all_pages": [ABOUT, post]}
        self.assertIn("<a ", wikilinks.link_pages("[[Post]]", {}, site))

    def test_path_overridden_by_front_matter(self):
        for path in ("", None, 5, "/", "/x/y"):
            with self.subTest(path):
                self.check("About-Us", "/about-us.html", {"path": path, "url": "/z"}, ABOUT)

    def test_no_pages(self):
        self.assertEqual(wikilinks.link_pages("[[a]]", {}, {}), "[[a]]")


if __name__ == "__main__":
    unittest.main()
