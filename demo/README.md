# Comi Playground

[Open the playground](https://ivenkoolab.github.io/desktop-pet/). The static page loads shipped PNGs on demand and plays the original clip durations at 75% speed. The working and approval scenarios are simulations. No analytics or desktop bridge is used.

From the repository root, run:

```sh
python3 tools/build_demo.py
python3 -m http.server --bind 127.0.0.1 --directory build/demo 8026
```

Open [localhost](http://127.0.0.1:8026/). Check the six moves in each tab, the language toggle, a copied link opened in a fresh tab, and a drag and release on a narrow viewport. A link such as [Black cat](https://ivenkoolab.github.io/desktop-pet/?lang=en#BLACK_CAT) records only the language and clip name.

GitHub Pages serves the root of the separate `gh-pages` branch. Publish the output of a clean build there after reviewing it. Keep the repository root and private working files out of that branch. When a packaged release changes, update both README download links and the download base in `player.js`.
