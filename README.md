# wikilinks

A [Lanyon](https://github.com/lanyonssg/lanyon) plugin for linking between
your pages wiki-style. Write `[[Page-Name]]` in a Markdown file, and it becomes
a link to the page with that name.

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
| `[[About-Us]]` | `about-us.md`, or a page titled "About us" |
| `[[About-Us\|who we are]]` | the same page, with "who we are" as the link's text |
| `[[docs/Setup]]` | `setup.md` in a `docs` folder |
| `[[/Setup]]` | `setup.md` at the top of the site |

Without its own text, a link shows the page's title, or the name as you wrote
it if the page has no title.

To write `[[About-Us]]` without making a link, put it in code or start it with
a backslash: `\[[About-Us]]`.

## How the page is chosen

The name is compared with the filename and `title` of every page, including
posts and other collections in versions of Lanyon that have them.
`docs/index.md` can also be called `docs`, and `2026-12-29-news.md` can be
called `news`. A page needs front matter to be found, even if it is empty.

If several pages match, the best one is chosen in this order:

1. The same name exactly, then the same name ignoring case and treating spaces,
   hyphens and underscores as equal, then also ignoring punctuation such as
   `'` and `?`.
2. A matching filename, then a matching title.
3. A page in the same folder as the one with the link.
4. The page in the fewest folders.

If nothing matches, the text is left as it is and the build prints a warning.

## Tests

```
python3 -m unittest discover tests
```
