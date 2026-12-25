# A pointer hit is not a painted pixel

In four local, authored static scenes, the same green rectangular button is either clear, covered by black with pointer-events disabled, covered by a transparent pointer-intercepting rectangle, or covered by opaque black with pointer interception.

Run with an installed Chromium-based browser and the optional Pillow decoder:

```sh
python -m pip install Pillow==13.0.0
python -B replay_paint_hit.py --browser google-chrome
```

The replay independently opens the local fixture using headless DOM dump and screenshot capture. It requires device-pixel ratio 1, checks two coordinate calibration pixels, and samples the center of each button. It does not perform a click or contact an external webpage.

Actual Google Chrome 159.0.8154.58 measurements from [hosted CI](https://github.com/aevumworks/focusreach/actions/runs/51766629253), job 160034022224, committed fixture a5f97ad75c07a8339a2fdf16bcd8b5863a876e3f:

| Scene | Center coordinate | Hit target? | Actual screenshot pixel (RGB) |
|---|---|---|---|
| Clear | 100,80 | yes | 0,128,0 |
| Opaque, pointer-events none | 260,80 | yes | 0,0,0 |
| Transparent, pointer-events auto | 420,80 | no | 0,128,0 |
| Opaque, pointer-events auto | 580,80 | no | 0,0,0 |

All 21 local geometry/pixel-oracle tests passed in the same job, followed by actual browser measurements. The two mixed cases prove that in this static fixture, center hit and center color are distinct observations. Each can be positive while the other is negative. The sampled pixels are not a whole-element paint area measurement or a proof of human visual perception, keyboard focus accessibility, click success or WCAG conformance. The result illustrates why a QA report should keep input-targeting and visual evidence separate rather than substituting one for the other.
