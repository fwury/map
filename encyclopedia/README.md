# World encyclopedia

Every article of the world encyclopedia is a Markdown file in this folder. The
map viewer bundles them all: the encyclopedia sidebar lists and searches them,
and clicking a label or a point of interest on the map opens its article.

## Writing an article

```markdown
---
id: mountains-288s-0321w        # unique, never change it once others link to it
title: Mountains                # shown as the heading
type: Mountain range            # shown under the title and used for grouping
feature: mountains-288s-0321w   # optional: the map feature it describes
image: images/some-picture.jpg  # optional: header picture (else the map locator)
aliases: [Old name, Other name] # optional: extra search terms
---
Body text in Markdown.
```

* Link to another article with `[[id]]` or `[[id|link text]]`.
* Pictures go in `images/` and are used as `![caption](images/name.jpg)`.
* The fact box (area, length, climate ...) comes from the map data, so it
  stays right when the world is regenerated; the body text is yours.
* Use the **Edit** button on any article in the viewer to open its file here.

## Folders

* `world/` - the planet, its moons, the calendar and other overview articles.
* `geography/` - one article per named feature of the map. These started as
  generated stubs (`python -m worldgen.encyclopedia` adds stubs for new
  features and never overwrites an existing file). Rewrite them freely.
* `images/` - pictures used by articles.

The names are placeholders ("Mountains", "Desert") until the conlang names
exist; change `title:` when they do.
