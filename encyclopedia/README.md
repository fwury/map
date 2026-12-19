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

* Link to another article with `[[id]]`. The link shows the article's current
  title, so **renaming an article renames every link to it**: only the `title:`
  changes, never the `id:`.
  * Capitals follow the sentence: a link that starts a sentence, heading, list
    item or table cell gets a capital. Common nouns (species and creatures, or
    any article with `common: true`) are lower case mid-sentence, so
    `[[humans]]` reads "Humans" or "humans" as needed (species with native
    names, such as Gulikhē, keep their capital).
    Names ("Floodland Empire") keep their capitals.
  * Lower-case letters straight after a link join it, for plurals:
    `[[lily-sea]]s` reads "Lily Seas".
  * `[[Some Title]]` works too (by title or alias); the editor's Publish turns
    it into `[[id]]` so it survives a later rename.
  * `[[id|other words]]` shows those words instead. Use it only when the text
    isn't the article's name, because it won't change on a rename.
* Pictures go in `images/` and are used as `![caption](images/name.jpg)`.
* The fact box (area, length, climate ...) comes from the map data, so it
  stays right when the world is regenerated; the body text is yours.
* Use the **Edit** button on any article in the viewer to open its file here.

## Adding new entries from the map

In **Editing mode** the map has an **Add** tool:

1. Pick **Add**, then click the map where the thing is.
2. Choose a template and type a name:
   * **Settlements:** city, town, village, port, fortress, outpost.
   * **Sacred places:** temple, shrine, monastery, holy site.
   * **History:** ruin, battlefield, tomb, monument.
   * **Magical places:** godfall, magical place, bright spring.
   * **Natural features:** mountain, cave, spring, waterfall, lake, forest, other.
   * **Routes:** road, trade route, sea route, trail, pilgrim route, border.
3. A point entry appears on the map at once. For a route, keep clicking along
   its course and press **Finish** (or Enter). Clicking a settlement or site
   makes the route pass through it and records it as a stop. Backspace undoes
   the last point and Escape cancels.

**New entry…** under the Editing mode switch starts an entry with no place on
the map: a person, a people, a realm, a faith, an event, or a plain article.

A new entry is a **draft**, kept in your browser only. Its article page has
**Save to GitHub**, which opens the new file in the right folder, already
filled in: the front matter with its place, blank fact fields, and the
template's headings. Write as much as you like and commit it. After the site
rebuilds the entry is on the map for everyone, and the draft goes away by
itself. **Discard** throws a draft away.

The front matter of such an entry:

```markdown
---
id: amberhold
title: Amberhold
type: City
template: city                  # see viewer/src/wiki/templates.ts
lat: 12.3450                    # a point entry ...
lon: -45.6780
path: [[-45.678, 12.345], [-44.1, 13.0]]   # ... or a route: [lon, lat] points
stops: [amberhold, saltmere]    # routes: the places it links
population: 40,000              # template fields: filled ones show in the fact box
founded:
---
```

To move a place, edit its `lat:`/`lon:` (or a route's `path:`). The map
readout at the bottom shows the coordinates under the pointer.

## Folders

* `world/` - the planet, its moons, the calendar and other overview articles.
* `peoples/species/` - the sapient species, one article each, with their
  subspecies and peoples inside it. The world's species overview and table are
  in `world/the-world.md`.
* `geography/` - one article per named feature of the map. These started as
  generated stubs (`python -m worldgen.encyclopedia` adds stubs for new
  features and never overwrites an existing file). Rewrite them freely.
* `places/` - settlements, sacred and historic sites, magical and natural
  places added from the map (in `settlements/`, `sacred/`, `history/`,
  `magical/`, `natural/`, `other/`).
* `routes/` - roads, trade and sea routes, trails, pilgrim routes, borders.
* `people/`, `peoples/`, `realms/`, `faiths/`, `history/`, `other/` - entries
  with no place on the map.
* `images/` - pictures used by articles.
* `trash/` - articles taken off the map. A feature whose article is in here
  disappears from the map labels and the encyclopedia, but the file keeps its
  text. Move it back out to the same folder to bring it back. From `pipeline/`:
  `python -m worldgen.encyclopedia trash <id>` and `... restore <id>`, or
  `... trash --kind island --below 50000` for everything of a kind under a size.

## Editing mode

The map shows only the places whose `title:` has been changed from the
placeholder ("Mountains", "Desert"...). Turn on **Editing mode** in the map
settings to see the unnamed ones too: they are marked *unnamed* in the lists
and drawn slightly dimmer on the map. Renaming an article (its `title:`)
renames its label on the map.

The names are placeholders ("Mountains", "Desert") until the conlang names
exist; change `title:` when they do.
