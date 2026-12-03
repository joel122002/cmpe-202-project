# The Founders story board

This GitHub Pages branch hosts a public, read-only copy of the CMPE 202 story board. The cards are grouped by sprint and show the status recorded in `stories.json`.

To refresh the board, copy `docs/stories.json` from the project workspace, remove the `commits` field from every story, and publish the resulting `stories.json` on this branch. For a local preview, serve this directory over HTTP and open `index.html`.

The board uses [jKanban 1.3.1](https://github.com/riktar/jkanban). Its distribution files and license are in `vendor/`. The board integration code is licensed under Apache-2.0.
