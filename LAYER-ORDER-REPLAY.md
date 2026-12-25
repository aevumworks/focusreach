# Equal changed-pixel counts can hide exactly reversed paint order

A controlled scene has two overlapping halves of a semi-transparent
highlight and one opaque rectangle. The correct render places the far
half behind the rectangle and the near half in front. Swapping those
layers produces the same number of modified pixels and the same RGB
histogram. Neither aggregate statistic can distinguish them.

Run the authored 16 × 5 SVG control through actual **Inkscape 1.4**
and Pillow 13.0.0 (temporary PNGs only):

```sh
python -m pip install Pillow==13.0.0
python layer_order_replay.py
```

| Actual rasterized variant | Changed pixels vs effect-off | Five-probe result |
| --- | ---: | --- |
| Intended order | 10 | match |
| Reversed order | 10 | differs |
| Always in front | 14 | differs |
| Always behind | 6 | differs |
| Effect missing | 0 | differs |
| Intended order, HUD changed | 11 | differs |

The expected probes are fixed before inspection: both exposed shoulders
must change, the far overlap must not change, the near overlap must
change, and the unrelated HUD reference must not change. The exact RGB
histograms agree for the intended and reversed controls, but the
locations of the changed pixels differ. No game, browser or real
customer screenshot was used. This demonstrates a narrow paint-order
test, not a general visibility or accessibility classifier.

## Check your own aligned screenshots

Save the effect-off and effect-on frame at the same viewport,
resolution, scene, and time. Declare independent expected changed-pixel
counts for each selected half-open pixel rectangle. For example:

```json
{"delta":0,"probes":[
  {"id":"far","box":[5,2,6,3],"min_changed":0,"max_changed":0},
  {"id":"near","box":[10,2,11,3],"min_changed":1,"max_changed":1}
]}
```

```sh
python pixel_probe_receipt.py effect-off.png effect-on.png approved-probes.json
```

A pixel changes when any RGB channel differs by **strictly more**
than the declared integer delta. Exit 0 means every probe's changed
count is within its inclusive bounds; 1 means a mismatch; 2 means
invalid or unavailable. The report includes whole-frame count and
probe IDs/counts, not image content. It reads equal-size opaque
single-frame RGB(A) PNGs, up to 4 million pixels each, with up to
256 probes. It compares decoded RGB values, not color-managed
appearance, and does not align, scale, threshold automatically or
infer occluder depth. It requires independently chosen patches and
a calibrated delta for the intended renderer; do not reuse the
synthetic coordinates in a real scene. A matching receipt proves
only the declared pixel constraints; the rest may be wrong.

```sh
python -m unittest test_layer_order_replay -v
```
