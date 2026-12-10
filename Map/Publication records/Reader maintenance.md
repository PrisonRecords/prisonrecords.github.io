# Maintaining a coherent public edition

## One reader entrance

The root README, English homepage and Spanish homepage share the maintained text in Map/reading-guide/README.en.md and README.es.md. Keep the two detention cases first. Add broader research to its case page and Map/comparative-studies; do not append a second introduction to the homepage.

## Publish one consistent edition

1. Refresh remote main and preserve parallel research. Keep case facts and their original sources together.
2. Rebuild Map/database/prison-records.sqlite using Map/database/build.py with --require-all, --source-commit and --source-tree. Regenerate Map/Source registers/map-source-links.csv in the same run.
3. Run Map/tools/refresh_reader.py against the public checkout. It checks the federal contract totals and Louisiana payment rows before rendering. If those rows change, revise the narrative and graphics together.
4. Use the existing native Knowledge facade for new or changed Legal notes. Keep native note IDs/revisions in the native index; the public index has its own schema.
5. Run Map/tools/rebuild_notebook.py after all public Markdown and note-index changes. It preserves existing note paths, repairs parents, and refreshes the search tree.
6. Run Map/tools/refresh_counts.py to regenerate publication-counts.json and the coverage page from the current database, graph and note index. Check the English/Spanish reading order, local links, mobile width, image loading, notebook search and an exact source link.
7. Publish through an isolated Git index from current main. Rebase any intervening changes without replacing another session’s research. Verify the deployed commit and changed live pages.

## Scope

Graph edges retain their relationship type. Financial rows retain their date, currency and accounting basis. Case figures come from their cited tables. The SQLite file is a generated index; the CSVs, original source documents and individual case records remain the maintained inputs.

## Visual sources

The reading graphics follow the selected case images and the author’s chronological explanation. The three article/profile screenshots in Map/reading-guide/assets were selected from the author’s legal pics folder and linked to the corresponding sourced studies. Native source images are unchanged.
