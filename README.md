# FocusReach

**A focused button can be inside the viewport and still entirely hidden.**

FocusReach audits the geometric part of that problem with exact rectangles.
It separates viewport overlap, clipping by declared ancestors, and the
*union* of declared opaque covers. It does not infer paint from a single
hit-test point or call an in-viewport element visible.

```sh
python3 -B -m unittest -q
printf '%s\n' '{"target":[0,0,10,10],"viewport":[0,0,20,20],"occluders":[[0,0,6,10],[2,0,8,10]]}' | python3 -B reach.py
```

Rectangles are `[left,top,right,bottom]` in one common CSS coordinate space.
Use integers or exact rational/decimal strings for subpixels. Optional
`clips` are already measured clipping edges and `occluders` are known
opaque, above-target rectangles. Intersect viewport and clip rectangles
first. Partition the remainder at all overlay vertical edges (x
boundaries) and union vertical spans before counting area. A shared
edge alone covers no area. The report distinguishes outside viewport,
clipped out, fully or partially covered, and clear within the clipped
part. `clip_loss_area` is loss inside the viewport, separate from the
part that was outside it.

## Counterexamples

- Two 60 px² overlays overlap on a 100 px² target. Subtracting both areas
  would clamp the remainder to zero. The real rectangular union may be
  80 px² or 100 px², even when *both* put the same opaque color over the
  center. Only the full union separates the two results.
- Conversely, leaving just the center exposed can hide 96% of the target.
  A good result at that point is not proof that everything is visible.
- Hit testing answers input targeting, not paint. An opaque
  `pointer-events:none` overlay can hide a target but let hit testing see
  through, while a fully transparent overlay can intercept hits without
  hiding pixels. Geometry and hit sample are separate evidence.

## Interpretation and limits

Use this as a comparison of *known* axis-aligned rectangles, never as an
automated accessibility conformance check. It does not derive stacking
order, opacity, transforms, clip-paths, scroll clipping, visual viewport
scaling, shadow, rounded corners or anti-aliased pixel visibility. Positive
subpixel area does not guarantee a painted device pixel. This diagnostic
does not measure keyboard navigation, accessibility names, or focus-ring
contrast. It treats absence of sufficient input as lack of evidence,
not proof that an unknown overlay is absent.

[WCAG 2.4.11 guidance](https://www.w3.org/WAI/WCAG22/Understanding/focus-not-obscured-minimum.html)
and the [W3C sticky-header technique example](https://www.w3.org/WAI/WCAG22/Techniques/failures/F110)
motivate the test. Partial cover alone is not a failure of Focus Not
Obscured (Minimum); the criterion includes qualifications for user-opened
content and initial positions. A vanished focus indicator is a separate
question. An existing criterion/example is not a new research claim.

## Measured W3C keyboard playback

In a Chrome session on the [published W3C F110 demonstration](https://www.w3.org/WAI/WCAG22/working-examples/sticky-elements-hiding-focused-elements/sticky-header.html),
Tab down to Example 26, then Shift+Tab back to Example 17. With that link
still focused, scroll up until the link is below the fixed header without
changing focus. The [stored observation](measured-w3c.json) was taken in
a 1348 × 936 CSS-pixel viewport. Exact numbers can differ with zoom,
font rendering, viewport and page revision.

The same link had the same **3422.25 CSS px²** inside the viewport in both
observations. Under the fixed opaque header the rectangular remainder
was 0; after scrolling it was the full 3422.25 CSS px². Hit testing the
center independently changed from the header to the link. The evidence
is the measured DOM rectangles, focus and sampled center; it does not
claim pixel-perfect paint detection. See the
[pin for the published source example](https://github.com/w3c/wcag/blob/7df299429a84352f991d6bc7a2beba33d389a9bf/working-examples/sticky-elements-hiding-focused-elements/sticky-header.html)
for background; the live observation was made at the W3C URL above.

```sh
python3 -B calibration.py | diff -u observed-calibration.json -
python3 -B replay_w3c.py | diff -u observed-w3c.json -
```

The optional `focus-fixture.html` generates six authored controls locally:
open it in a regular browser and read its `#report`. It uses
programmatic focus, not real Tab events. Its script was checked, but
these extra DOM control outcomes were not measured in the cloud browser.
See [CSSOM View hit-testing notes](https://drafts.csswg.org/cssom-view/#dom-document-elementfrompoint)
for why hit testing and drawing should not be treated as the same thing.
