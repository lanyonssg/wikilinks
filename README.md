# wikilinks

A [Lanyon](https://github.com/lanyonssg/lanyon) plugin for linking between
your pages wiki-style. Write `[[Page title]]` in a Markdown file, and it becomes
a link to the page with that title.

## Setup

In your site's `_config.yml`, along with a plugin that converts Markdown:

```yaml
plugins:
  - https://github.com/lanyonssg/markdown-mistune.git
  - https://github.com/lanyonssg/wikilinks.git
```

The order doesn't matter. Links are added before the Markdown is converted.

## Writing links

| Markdown | Links to |
| --- | --- |
| `[[About-Us]]` | the page titled "About us", or `about-us.md` |
| `[[About-Us\|who we are]]` | the same page, with "who we are" as the link's text |
| `[[About-Us#our-team]]` | the heading "Our team" on that page |
| `[[#our-team]]` | the heading "Our team" on the same page |
| `[[docs/Setup]]` | `setup.md` in a `docs` folder |
| `[[/Setup]]` | `setup.md` at the top of the site |

If the site is in a subfolder of its domain, set `baseurl` in `_config.yml`, and
the links include it.

Without its own text, a link shows the page's title, or the name as you wrote
it if the page has no title.

Headings of any level work, written as their id (`our-team`) or their text
(`Our team`). If two headings on a page have the same text, the second one's id
ends in `-1`. The headings need ids for this, which
[markdown-mistune](https://github.com/lanyonssg/markdown-mistune) adds. The
build doesn't check that the heading exists.

To write `[[About-Us]]` without making a link, put it in code or start it with
a backslash: `\[[About-Us]]`.

## How the page is chosen

The name is compared with the `title` and filename of every page, including
posts and other collections.
`docs/index.md` can also be called `docs`, and `2026-12-29-news.md` can be
called `news`. A file without front matter isn't a page to Lanyon, so it isn't
found, unless the Markdown plugin is set to render those too.

If several pages match, the best one is chosen in this order:

1. A matching title, then a matching filename.
2. The same name exactly, then the same name ignoring case and treating spaces,
   hyphens and underscores as equal, then also ignoring punctuation such as
   `'` and `?`.
3. A page in the same folder as the one with the link.
4. The page in the fewest folders.

If nothing matches, the text is left as it is and the build prints a warning.

## Tests

These need Lanyon installed (`pip install -e path/to/lanyon`).

```
python3 -m unittest discover tests
```
