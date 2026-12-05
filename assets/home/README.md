# Homepage map previews

The three PNGs are browser screenshots of the project’s own interactive map. Each image links to the same selected record on the English and Spanish homepages. The Spanish captions describe the records in Spanish. The original map labels appear in English.

| File | Interactive view | Selected record |
|---|---|---|
| [map-catahoula.png](map-catahoula.png) | [Catahoula and neighboring records](https://prisonrecords.github.io/map.html#view=local&id=public-card-0012&center=public-card-0012) | Catahoula Parish Sheriff / Correctional Center |
| [map-phones.png](map-phones.png) | [Phones and commissary](https://prisonrecords.github.io/map.html#view=Phones+%26+commissary&id=public-card-0048&center=public-card-0048) | Correct Solutions Group |
| [map-winn.png](map-winn.png) | [Winn contribution](https://prisonrecords.github.io/map.html#view=Winn+contribution&id=r-victory&center=r-victory) | Higgins Victory Committee |

## Refresh after a map update

From the repository root, run the following in a Python environment with Playwright and its Chromium browser installed. To use a local Chromium binary, pass its path with `--chromium`.

```sh
python tools/capture_home_maps.py
```

The script opens each view from the local checkout, checks the active record and captures the map area at a 1190 × 815 CSS-pixel viewport with a 1.45 device scale factor. Fonts and browser versions can change rasterization. Verify each image against its linked map before publishing it.
