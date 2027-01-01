# FocusReach

[Staged font and actionable-screen replay](STAGED-FONT-REPLAY.md): six native Chrome controls distinguish actual DOM font identity, per-stage font demand, and a successful first action.

**A focused button can be inside the viewport and still entirely hidden.**

FocusReach audits the geometric part of that problem with exact rectangles.
It separates viewport overlap, clipping by declared ancestors, and the
*union* of declared opaque covers. It does not infer paint from a single
hit-test point or call an in-viewport element visible.

**For AI agents or browser automation:** [try the combined action-chain receipt](#reuse-the-combined-receipt-on-your-own-local-observations) to check the approved form intent, selected streamed tool owner, exact parsed arguments and request association with one local command. No SDK or live provider required.

[![Eight fictional control scenarios, one all-matching and seven independent receipt differences; no tool invocations. The same results are available in the text table below.](action-chain-demo/evidence.svg)](#one-offline-workflow-with-three-independent-action-receipts)

[Per-fragment geometry diagnostics](FRAGMENT-DIAGNOSTICS.md) identifies a completely covered line in a partly visible element without changing its union report.
## Try it in a minute

Use Python 3.8+ (standard library only). Download and extract the repository
ZIP or clone it, then run this inside the repository folder. On Windows,
replace `python3` with `py -3` if needed.

```sh
python3 -B reach.py example.json
```

The first case says `partially_covered`: two overlapping covers hide 80 of
100 CSS px², not 120. Look for `"uncovered_area": "20"`. The second says
`clipped_out`: the target is inside the viewport, but all 5,760 CSS px²
are outside its scroll container. Inspect the scroll container before
changing the overlay.

**Use your own data.** Copy [example.json](example.json) and replace its
coordinates. Accepts one scene or an array; results retain input order and
optional `id` labels. To collect six local demo scenes, open
[focus-fixture.html](focus-fixture.html) in a browser from disk, click
**Download all six cases as JSON**, then run
`python3 -B reach.py "path/to/focus-cases.json"`. No page URL is required.
Alternatively pipe the same JSON to `python3 -B reach.py` on stdin.

Rectangles are `[left,top,right,bottom]` in one common CSS coordinate space.
Use integers, JSON decimals or quoted fractions like `"1/3"`. The CLI
reads decimal tokens exactly as written. For direct Python `audit()` calls,
use strings or `Fraction` instead of floats. Areas are exact strings in
JSON. A legacy single `clip` rectangle works too; do not supply both
`clip` and `clips`. Optional
`clips` are already measured clipping edges and `occluders` are known
opaque, above-target rectangles. Intersect viewport and clip rectangles
first. Partition the remainder at all overlay vertical edges (x
boundaries) and union vertical spans before counting area. A shared
edge alone covers no area. The report distinguishes outside viewport,
clipped out, fully or partially covered, and clear within the clipped
part. `clip_loss_area` is loss inside the viewport, separate from the
part that was outside it.

[Filter wrap receipt](FILTER-WRAP-RECEIPT.md): real browser layouts show why eliminating scroll width alone does not prove filter labels fit.

[Scrub frame replay](SCRUB-FRAME-REPLAY.md): source-level controls preserve terminal gesture identity while coalescing intermediate moves.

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

### When DOM ancestry is not the clip chain

Open [top-layer-fixture.html](top-layer-fixture.html) from disk and use
**Download three scenes**, then run `python3 -B reach.py focus-top-layer-cases.json`.
All three scenes keep the same focused 40 × 20 CSS-pixel button in the same
position. The ordinary panel is clipped by its outer ancestor (0 CSS px²
uncovered). The native open popover escapes that outer clip (800). A clip
inside the popover still applies (400). DOM ancestry alone would call all
three clipped out; discarding all clips on the popover would miss the last
case. See [CSS Positioned Layout §3.1](https://drafts.csswg.org/css-position-4/#top-layer-styling).

Verified end to end in headless Chromium 158 at a 900 × 700 viewport:
point hits were neither, both, and upper only, respectively. The fixture
records rectangles, active element, popover state and the two hits. It exports only if those controls agree. The hit samples are
not a paint measurement, and the clip selection is specific to these
authored scenes; it is not a general DOM collector or a WCAG verdict.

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
python3 -B -m unittest -q
python3 -B calibration.py | diff -u observed-calibration.json -
python3 -B replay_w3c.py | diff -u observed-w3c.json -
```

The optional `focus-fixture.html` generates six authored controls locally:
open it in a regular browser and read its `#report`. It uses
programmatic focus, not real Tab events. Its script was checked, but
these extra DOM control outcomes were not measured in the cloud browser.
See [CSSOM View hit-testing notes](https://drafts.csswg.org/cssom-view/#dom-document-elementfrompoint)
for why hit testing and drawing should not be treated as the same thing.

## Fragmented target geometry: the empty bounding-box gap is not the target

An inline control or link can occupy several rectangles, for example
after wrapping across lines. The [CSSOM View getClientRects()
definition](https://drafts.csswg.org/cssom-view/#dom-element-getclientrects)
distinguishes that list from its bounding rectangle. Supply the measured
rectangles as `fragments` (one to 256), **instead of** `target`. They
must share the same coordinate space and the declared clip chain.
Overlapping fragments are unioned, not added. Viewport, clip and
occluder semantics are unchanged.

```sh
python3 -B reach.py fragments-example.json
```

These are three synthetic geometry controls with identical bounding
rectangle and identical two opaque covers:

| Known target geometry | Uncovered CSS px² | Classification |
| --- | ---: | --- |
| Entire bounding rectangle | 1,200 | partially covered |
| Two actual fragments | 0 | fully covered |
| Two fragments plus third exposed fragment | 400 | partially covered |

The geometry is deliberately authored, not measured from a live browser.
The area calculation uses the union of clipped fragments minus the
opaque-cover union, via |T ∪ O| − |O|. It does not count empty gaps
inside a bounding box as visible content. It cannot identify the correct
fragments, per-fragment clipping/paint order, actual pixel visibility,
or whether an accessibility requirement is violated; those require
additional evidence. The test suite checks 512 seeded cases with
overlaps, degenerate rectangles and half-pixel coordinates against an
independent cell-set oracle. The earlier single-rectangle calibration
and measured W3C replay outputs remain byte-identical.

### Scaling the rectangle union

The source now uses a standard x-event sweep and coordinate-compressed
segment tree for the exact y-union length. The previous slab implementation
rescanned every rectangle at every x edge. Both operate on the same
`Fraction` coordinates and return the same rectangle-area contract;
this is an implementation improvement, not a new union algorithm.

In a local Python 3.12.16 synthetic comparison (seed 42, overlapping
rectangles with distinct x edges, up to 256 fragments and 256 covers),
we alternated the old pinned implementation and the new sweep in the
same Python process, three times each per size. Every audit field,
including classification and all six areas, matched exactly in all 12
paired runs. Wall-clock medians:

| Fragments and covers each | Uncovered CSS px² | Old seconds | New seconds |
| --- | ---: | ---: | ---: |
| 32 | 4,604 | 0.135 | 0.026 |
| 64 | 1,916 | 0.372 | 0.045 |
| 128 | 2,595 | 1.292 | 0.055 |
| 256 | 2,667 | 10.359 | 0.202 |

The old 256-case trials ranged from 9.257 to 10.793 seconds; the new
from 0.150 to 0.232. This supersedes the initial single non-isolated
measurement. Old code is pinned at
[e302950](https://github.com/aevumworks/focusreach/tree/e3029500940aea25c86a3f045439e3587209788e).

Replay either revision with this bounded scene generator:

```python
import random, time
from reach import audit
for n in (32, 64, 128, 256):
    rng = random.Random(42)
    def boxes(offset):
        return [[2*i+offset, rng.randrange(100), 1024+2*i+offset,
                 1000+rng.randrange(100)] for i in range(n)]
    scene = {"viewport": [0, 0, 2048, 2048],
             "fragments": boxes(0), "occluders": boxes(1)}
    start = time.perf_counter()
    result = audit(scene)
    print(n, result["uncovered_area"], time.perf_counter()-start)
```

These are local wall-clock observations, not a guaranteed speedup or
browser-frame measurement. Exact synthetic half-grid oracle checks and
the analytic 256-fragment/256-cover overlap control pass. Eight additional
dense scenes, from 32 to 256 fragments and covers on grids scaled by 1/3
or 1/7, match an independent integer bitset oracle on every field; that
oracle never uses the sweep. Prior calibration/W3C observations are
unchanged. The original local browser attempt lacked a runnable executable. The
separate hosted replay below now measures the fragment case.

### Measured wrapped-link controls in Chrome

Run `python3 -B replay_browser_fragments.py --browser google-chrome`
with a locally installed Chrome, or open [the authored fixture](fragment-browser-fixture.html)
from disk and inspect its JSON output. This is programmatic focus on one
wrapping inline link, not a general page crawler.

[GitHub Actions run 51709019039](https://github.com/aevumworks/focusreach/actions/runs/51709019039)
measured Chrome 159.0.8154.58 with a 900 × 613 CSS-pixel viewport.
The two measured inline rectangles occupy 867 and 2,023.125 CSS px²;
their bounding rectangle occupies 8,743 CSS px². Covering both leaves
a 5,852.875 CSS px² gap **inside the bounding box but outside the link**.

| Measured geometry and cover control | Uncovered CSS px² |
| --- | ---: |
| Bounding rectangle, both fragments covered | 5,852.875 |
| Actual fragments, both covered | 0 |
| Actual fragments, first covered | 2,023.125 |
| Actual fragments, neither covered | 2,890.125 |

The actual active element remains the link. The two fragment-center
hit samples are neither, second only, then both. All 20 existing
geometry tests and the browser replay passed. The measured coordinates
and hit results are in the job log; exact areas also agree with direct
arithmetic on the disjoint rectangles. Font metrics, viewport and
browser version can change the values. This controlled geometry/hit
test does not measure painted pixels, a visible focus ring, keyboard
navigation, or accessibility conformance.

### Pixel witnesses for paint order

[The layer-order replay](LAYER-ORDER-REPLAY.md) renders original SVG
controls with Inkscape and shows why equal changed-pixel counts and
color histograms are insufficient. Explicit regional pixel constraints
distinguish a reversed overlap, a missing effect, and unrelated changes.
This is a separate raster QA helper, not a geometric accessibility verdict.

### Clipping shapes can leave the same layout rectangles

[CSS Masking section 5](https://www.w3.org/TR/css-masking-1/#clipping)
distinguishes intrinsic geometry from clipped drawing. The new
[local authored fixture](clip-path-fixture.html) compares three
120 × 80 CSS-pixel controls: clear, triangular clip, and fully clipped.
A layout-box-only calculation returns 9,600 CSS px² for all three.
The replay is designed to independently check programmatic focus,
two interior hit samples and corresponding screenshot pixels, with
coordinate calibration markers.

```sh
python3 -B replay_clip_path.py --browser google-chrome
```

Actual [Chrome 159.0.8154.58 measurement in hosted CI](https://github.com/aevumworks/focusreach/actions/runs/51832274324)
confirmed all three programmatic focus states and 120 × 80 CSS-pixel
layout boxes. The two interior sample positions gave:

| Authored clip | Box-only area (CSS px²) | First sample | Second sample |
| --- | ---: | --- | --- |
| None | 9,600 | green, target hit | green, target hit |
| Triangle | 9,600 | green, target hit | white, scene hit |
| Fully clipped | 9,600 | white, scene hit | white, scene hit |

All 25 geometry/observation tests and the hosted browser step passed.
The exact area engine does not model general CSS clip-paths, so a
box-only result here is deliberately unqualified input, not the true
clipped output area. The replay avoids using sampled pixels as a claim
about all pixels, focus indicator contrast or accessibility conformance.

### Programmatic focus, layout, pointer hit, and visible paint are different observations

The authored [focus-state fixture](focus-state-fixture.html) keeps five
button layout rectangles the same and changes only control state: ordinary,
disabled, an inert ancestor, negative tabindex, and transparent paint.
The local verifier has independent expected values for requested
programmatic focus, center hit testing and calibrated screenshot color.
Run it with an installed Chrome and Pillow:

```sh
python3 -B replay_focus_state.py --browser google-chrome
```

The geometry unit test checks the observation validator using invented
pixels; it is not a browser measurement. The independent actual
[Chrome 159.0.8154.58 hosted replay](https://github.com/aevumworks/focusreach/actions/runs/51848120200)
confirmed the following observations (calibrated center pixels):

| Control state | Box-only area (CSS px²) | Requested focus reached | Center hit target | Center RGB |
| --- | ---: | --- | --- | --- |
| Ordinary | 9,600 | yes | yes | 0,128,0 |
| Disabled | 9,600 | no | yes | 0,128,0 |
| Inert ancestor | 9,600 | no | no | 0,128,0 |
| tabindex -1 | 9,600 | yes | yes | 0,128,0 |
| opacity 0 | 9,600 | yes | yes | 255,255,255 |

All 26 geometry/observation tests and the actual browser step passed.
In this fixture, a disabled target still occupies painted and hit-test
space but refuses focus; a transparent target is still focusable and
hit-testable even though the sampled backing pixel is white. Keeping
each observation separate is necessary.
The experiment has no network interaction or click side effects. It
measures requested programmatic focus, not sequential Tab navigation,
activation, human perception, accessibility-tree exposure or WCAG
conformance. It does not change the exact rectangle engine's narrow
coverage contract.

### Visual order is not a sequential keyboard-focus receipt

`tab-order-fixture.html` defines seven equal-size controls in a flex
row reordered with CSS `order`: the actual visual geometry and focus
sequence are checked independently. The test also distinguishes
negative tabindex (programmatic focus allowed but skipped in sequential
navigation), disabled controls, and an opacity-zero control.

`replay_tab_order.py` uses a local Chrome/ChromeDriver pair through
Selenium WebDriver, pressing actual Tab and Shift+Tab keys after
focusing the designated start control. It requires the documented
fixture order and does not synthesize DOM keyboard events. Run:

```sh
python -m pip install selenium==4.37.0
python replay_tab_order.py --browser google-chrome --driver chromedriver
```

The [actual hosted replay](https://github.com/aevumworks/focusreach/actions/runs/51859608768/job/160331256138) used Chrome 159.0.8154.58 with ChromeDriver 159.0.8154.59 and verified visual order
start → last → negative → transparent → disabled → first → end,
while forward keyboard traversal is start → first → transparent →
last → end. All seven boxes are 90×65 CSS pixels. The workflow
also verified reverse traversal last → transparent → first → start and\nnegative programmatic focus. The small offline unit test
checks its observation verifier only. This is a bounded fixture,
not an accessibility certification, an arbitrary page checker,
or evidence of focus-ring visibility.


### Initial accessibility-tree exposure is not a keyboard-focus receipt

The local [AX fixture](ax-focus-fixture.html) contains four 120 × 80 CSS
pixel controls, including an aria-hidden ancestor and an inert ancestor.
The [Chrome replay](replay_ax_focus.py) separately captures equal box
sizes, initial AX exposure via the browser's DevTools Accessibility
domain, actual Tab traversal, and exposure of the aria-hidden control
while focused. It deliberately records (rather than assumes) whether
Chrome exposes the aria-hidden descendant after focus changes.

```sh
python replay_ax_focus.py --browser google-chrome --driver chromedriver
```

Requires the documented local Selenium, Chrome and matching ChromeDriver.
The verifier expects initial exposure to differ from keyboard
reachability on these authored controls; it does not treat ARIA DOM
attributes as a proxy for the actual accessibility tree. No general
WCAG verdict, screen-reader behavior, or arbitrary-page diagnosis is
inferred. The unit test checks the two possible focused observations
and rejects a mismatched traversal. The [native hosted replay](https://github.com/aevumworks/focusreach/actions/runs/51871319365/job/160368956667)
ran Chrome 159.0.8154.58 and passed the actual browser step. All four
boxes measured 9,600 CSS px². With the start control focused,
the AX tree exposed start/end but ignored both aria-hidden and inert
descendants. Actual Tab traversal was start → hidden → end (inert
skipped). On reaching the hidden button, Chrome exposed it in the AX
tree despite its ancestor's aria-hidden attribute still reading true.
This is a time-specific browser observation: a pre-focus AX snapshot
does not prove exposure while focused, and an aria-hidden attribute
is not a guarantee that keyboard users cannot reach its descendants.
All 28 unit tests also passed.

### Recheck reachability after focus changes the scroll position

The authored [scroll-container fixture](scroll-focus-fixture.html)
keeps one 120×60 control initially below a 130-pixel nested scrollport.
Its entire layout box is within the outer page viewport, yet clipped
by the nested overflow container. The replay separates active element,
outer-viewport box overlap, scrollport rectangle overlap, scroll offset
and center hit testing.

```sh
python -m pip install selenium==4.37.0
python -B replay_scroll_focus.py --browser google-chrome --driver chromedriver
```

The predeclared five-stage fixture contract is:

| Stage | Active target | Outer viewport area | Scrollport intersection | Center target hit |
| --- | --- | ---: | ---: | --- |
| Initial | no | 7,200 | 0 | no |
| focus({preventScroll:true}) | yes | 7,200 | 0 | no |
| Explicit scroll while focused | yes | 7,200 | 7,200 | yes |
| Reset | no | 7,200 | 0 | no |
| Default focus() | yes | 7,200 | 7,200 | yes |

The verifier checks actual Chrome readings against this contract and
reports observed scroll offsets rather than assuming exact values.
The offline test checks invented observations, **not** native browser
behavior. This fixture has no click, upload, page network request or
user data. It checks a simple rectangular scrollport whose scrollbar
space lies outside the target horizontal span; it does not model
all CSS overflow, paint, keyboard navigation, focus indicators or
accessibility conformance. Recheck live geometry before interacting
rather than using pre-focus coordinates as proof of pointer reachability.


The [actual hosted Chrome 159.0.8154.58 run](https://github.com/aevumworks/focusreach/actions/runs/51940019230/job/160588221687)
confirmed all five predeclared stages at an outer viewport of 900×507
CSS px. The nested scroll offsets were 0, 0, 265, 0 and 265 CSS px.
The target rectangle moved from (44,324,164,384) to (44,59,164,119);
the scrollport remained (24,24,284,154), and outer page scroll remained 0.
Both focus with preventScroll and default focus reached the target,
but only default focus exposed the button immediately in this fixture.
The explicit scroll while focused also made the center hit target.
All 29 unit tests and the required native browser step passed.
[Recorded observations](observed-scroll-focus.json) are rechecked by
the offline verifier. This is one observed renderer and fixture, not a
claim about exact offsets in every browser or interaction.

### Shadow DOM: document hit and focus do not always name the inner target

The authored [shadow fixture](shadow-focus-fixture.html) has three same-size
buttons: a light DOM button, one inside two open shadow roots, and one
inside a closed shadow root. A native Chrome/ChromeDriver replay checks
document-level hit testing, recursive public open-root hit/focus chains,
a fixture-local observation of the actual target, and real WebDriver
coordinate-click delivery to each authored control.

```sh
python -m pip install selenium==4.37.0
python -B replay_shadow_focus.py
```

Predeclared fixture contract (the actual browser execution is separate):

| Control | Public hit and focus chain | Fixture-local target | Pointer event delivered |
| --- | --- | --- | --- |
| Light DOM | plain | yes | yes |
| Nested open | outer → inner → open-target | yes | yes |
| Closed root | closed-host | yes | yes |

A host-only document result is not proof of a blocked pointer, nor is
it proof that an arbitrary inner target was hit. Public recursion stops
at a closed root; only this authored test fixture reports its own
internal state. Do not infer or bypass unknown closed-root internals.
The offline contract test uses synthetic observations; browser results
are checked separately by the required native replay.

The [actual hosted Chrome 159.0.8154.58 run](https://github.com/aevumworks/focusreach/actions/runs/51961728319/job/160656289227)
confirmed all three predeclared chains and all three WebDriver pointer
events. Each 120×60 CSS-pixel control received exactly one click,
with no other fixture control incrementing during that action.
The document reported the outer host for the nested open roots and
the closed host for the closed root; only the public open traversal
named the nested button. [Recorded native observations](observed-shadow-focus.json)
are replayed by the offline validation. This is evidence for these
authored, visible, unobscured fixture controls in one Chrome version,
not a promise of successful automation or closed-root target inspection.

### Associated label hit is not a receipt for control activation

An HTML label's associated control can differ from the actual pointer target.
The authored [fixture](label-activation-fixture.html) compares four
same-size clickable label areas: an ordinary checkbox label, a disabled
checkbox label, a label containing its own interactive link, and one
whose click default is cancelled.

```sh
python -B replay_label_activation.py
```

The native Chrome/ChromeDriver experiment records the hit element, actual
`label.control` association, checkbox checked state, click/change events,
and the child link's click count before and after a coordinate click.
In the [actual hosted Chrome 159.0.8154.58 replay](https://github.com/aevumworks/focusreach/actions/runs/51972312921/job/160689777423),
all four label areas measured 160 × 48 CSS pixels. None had a direct
hit on the associated checkbox. The native pointer results were:

| Clicked area | Checkbox click/change | Checked after click | Link clicks |
| --- | --- | --- | ---: |
| Ordinary label | 1 / 1 | yes | 0 |
| Label for disabled control | 0 / 0 | no | 0 |
| Interactive link inside label | 0 / 0 | no | 1 |
| Label with cancelled default | 0 / 0 | no | 0 |

[Recorded native observations](observed-label-activation.json) retain the
before/after states. Association, pointer hit and actual control state
transition are different measurements; use the state transition when
checking whether an intended action succeeded. This is an authored fixture, not an assertion that
arbitrary website actions or disabled controls can be bypassed.

### A direct native button click is not a form-submission receipt

The [closed local form fixture](form-activation-fixture.html) defines five
same-size buttons with identical text. A native W3C pointer click is
measured separately from a required-field constraint event and a form
submit event. Every submit handler prevents navigation, so this does not
send any request or alter external state.

```sh
python -B replay_form_activation.py
python -B -m unittest test_form_activation -v
```

The predeclared oracle expects each actual button click to be delivered;
a valid normal submit and an explicitly authored no-validation control
dispatch submit, the empty required normal form emits invalid, and a
non-submit button or cancelled click does not dispatch submit. A
submitter identity is required if the event occurs. This fixture
investigates authored controls; it is not authorization to bypass
validation or a demonstration that any remote form submission succeeded.
Native browser evidence is collected by the CI replay; the local Python
test only validates the oracle.

The [actual hosted Chrome 159.0.8154.58 run](https://github.com/aevumworks/focusreach/actions/runs/52002948039/job/160787230168)
confirmed all five local 160 × 48 CSS-pixel button hits:

| Authored control | Click events | Invalid events | Submit events | Submitter |
| --- | ---: | ---: | ---: | --- |
| valid | 1 | 0 | 1 | valid-button |
| invalid | 1 | 1 | 0 | — |
| authored | 1 | 0 | 1 | authored-button |
| non_submit | 1 | 0 | 0 | — |
| cancelled | 1 | 0 | 0 | — |

All five clicks reached their intended target, but only two dispatched a
submit event. The [recorded native observations](observed-form-activation.json)
retain the before/after event counters and are rechecked by the offline
unit test. All 36 original unit tests and the required native step passed.
The authored fixture cancels every submit event to keep this experiment
local; even a submit event is not a receipt for delivery to a server.

### Native dialog and inertness qualification

The [HTML modal-dialog rules](https://html.spec.whatwg.org/multipage/interaction.html#modal-dialogs-and-inert-subtrees)
distinguish native modal interaction blocking from an ordinary open
dialog. The [fixed-rectangle local fixture](dialog-inert-fixture.html)
predeclares the following five expectations before browser measurement:

| Case | Inside reachable | Outside reachable |
| --- | --- | --- |
| Nonmodal | yes | yes |
| Nonmodal, inert wrapper | no | yes |
| Modal | yes | no |
| Modal, inert wrapper | yes | no |
| Modal, inert dialog itself | no | no |

Run the local fixture with matching native Chrome/ChromeDriver and
Selenium 4.37.0:

```sh
python -B replay_dialog_inert.py
```

Each focus and pointer observation starts from a fresh local document.
The verifier checks unchanged/nonoverlapping target rectangles,
explicit focus attempts after blur, point hits, and separately counted
trusted W3C coordinate clicks. The table is the specification-derived
oracle; the native JSON printed by the replay is the evidence.
The last intentionally flawed modal is confined to the closed local
fixture and torn down between observations. This is not a general
accessibility audit or a claim that pixels remain identical.

**Measured result:** The [hosted Chrome run](https://github.com/aevumworks/focusreach/actions/runs/52027159497)
executed the fixture with native Chrome 159.0.8154.58. All five cases
matched the predeclared focus, direct hit and trusted click expectations.
The actual inside rectangle was `[332,60,160,48]`, outside
`[40,60,160,48]` in all observations. The modal blocked outside
clicks while the inside button remained reachable despite an inert
ancestor; making the dialog itself inert blocked both. Across ten
target/case combinations, five received a trusted click and five did
not. An ordinary open dialog did not block the outside button.
See the [recorded native JSON](observed-dialog-inert.json), not just
the expectation table. No pixel-equality comparison was performed.

### A visible label is not necessarily the accessible action name

The [native accessible-name replay](ACCESSIBLE-NAME-REPLAY.md) measures five local controls with identical screenshot pixels, geometry, center hit and actual Tab focus. Three nevertheless expose a different browser accessibility-tree name through wrong or hidden references and a duplicate ID. This is not a screen reader or general accessibility compliance test.

### Bind repeated action buttons to record identity

The [native record-identity replay](RECORD-IDENTITY-REPLAY.md) keeps pixels, per-record geometry, center hit and two computed button names unchanged while reversing DOM order. First Tab and first matching click move from R17 to R71; explicit R17 context keeps the action attached to R17. The local Playwright strict locator refuses the ambiguous unscoped action before any click. Only fictional events are recorded.

### A correct record click is not a settled effect

The [native browser + closed SQLite receiver replay](RECEIVER-COMMIT-REPLAY.md) uses actual local browser events and HTTP responses, independent committed effects, and the pinned HandoffCut reducer. A 200 can accompany rollback or a wrong record, while an error response can follow a correct commit. The five synthetic cases distinguish exactly/at-least-once under complete and incomplete evidence. No provider, external action or retry authority is involved.

### Visual button order does not identify the implicit keyboard action

The [new local fixture](implicit-submit-fixture.html) holds the apparent
Draft/Preview order, labels, dimensions and pointer hit targets constant
and swaps only the submit buttons' DOM order. It also includes disabled
default and non-submit controls. The
[HTML implicit submission algorithm](https://html.spec.whatwg.org/multipage/form-control-infrastructure.html#implicit-submission)
uses the first submit button associated with a form in tree order; CSS
order does not change this rule. If the default button is disabled,
implicit submission does not choose the next enabled button.

The required Chrome replay checks the following independently specified
expectations, using a new document for each real Enter and pointer gesture:

| Fixture | Enter in text input | Direct Draft | Direct Preview |
| --- | --- | --- | --- |
| Approved source order | Draft | Draft | Preview |
| Swapped DOM, same visual order | Preview | Draft | Preview |
| Disabled first submitter | none | none | Preview |
| First button type=button | Preview | none | Preview |

```sh
python -B replay_implicit_submit.py
python -B -m unittest test_implicit_submit
```

The first command requires actual Chrome/ChromeDriver and records the
native submit event's submitter plus FormData with and without the
submitter argument. The fixture prevents all navigation and form
submission (also via local CSP); it never contacts a server. The second
command checks synthetic oracle controls only, not browser observations.
The table was confirmed by all twelve real gestures in hosted Chrome
159.0.8154.58 ([native CI](https://github.com/aevumworks/focusreach/actions/runs/52125280249),
[actual observed event archive](observed-implicit-submit.json)). Only
ordered button geometry, labels and pointer hits were compared; there is
no screenshot-identical or server delivery claim. The archived run captures
submitter and selected FormData values; the current replay additionally
records the full ordered with- and without-submitter entry lists.

### Compare independently approved form intent and ordered FormData

Use [form_intent_receipt.py](form_intent_receipt.py) to compare an
independently approved gesture-to-submit contract with separately observed
native submit events. Unlike a click-only receipt, an absent observation
is not proof of no submission. No-event and an event with a null submitter
are also distinct. One expected event must have the exact submitter
identity and ordered text entries, including repeated names.

Example approved JSON:

```json
[
  {"case":"enter","submit":{"submitter":"draft","entries":[["title","Demo"],["intent","draft"]]}},
  {"case":"blocked","submit":null}
]
```

Example observed JSON:

```json
[
  {"case":"enter","events":[{"submitter":"draft","entries":[["title","Demo"],["intent","draft"]]}]},
  {"case":"blocked","events":[]}
]
```

```sh
python -B form_intent_receipt.py approved.json observed.json
# Optional independently recorded approval digest:
python -B form_intent_receipt.py approved.json observed.json --require-approved-sha256 APPROVED_SHA256
```

Exit 0 means the declared observations agree; 1 mismatch, 2 invalid
evidence. The JSON reports case ordinals, event counts, identity and
ordered-entry verdicts, not form fields or case IDs. Duplicate JSON
members and duplicate cases are refused. This narrowly assumes a trusted
capture for each named gesture, at most one approved submit event, and
text values only. It does not invoke a button or infer whether an
unobserved server delivered anything. The updated native implicit-submit
fixture sends its actual ordered FormData entries through this independent
receipt, with all real navigation prevented.

### One offline workflow with three independent action receipts

The [fully ordered archived Chrome159 observation](observed-implicit-submit-intent.json)
contains twelve actual gestures, nine submit events and three explicit
no-event observations. The independent form intent receipt matched all
twelve in [hosted CI](https://github.com/aevumworks/focusreach/actions/runs/52125861913).

The [integrated replay](replay_agent_intent_chain.py) combines this exact
pinned browser archive with a native OpenAI Python SDK mock-only stream
and two independently pinned open-source tools: HandoffCut's stream
ownership receipt and CueTax's exact argument gate. An invented draft
operation has an independently fixed form intent, approved arguments,
and two explicitly separate choice/tool owners. No tool is invoked.
Only the approved control matches all three receipts:

| Changed evidence | Form intent | Raw/parsed argument | Stream ownership |
| --- | --- | --- | --- |
| Approved | pass | pass | pass |
| Same visual order, wrong submitter | fail | pass | pass |
| Schema-valid wrong tool intent | pass | pass | fail |
| Parsed large integer rounded | pass | fail | pass |
| Swapped choice owners | pass | pass | fail |
| Missing choice finish | pass | pass | fail |
| Missing form observation | fail | pass | pass |
| Duplicate form observation | fail | pass | pass |

For independent replication, obtain these pinned public checkouts
using ordinary Git or ZIP downloads: [HandoffCut](https://github.com/aevumworks/handoffcut/tree/0723521a8c4cea73b577a948931f924d24a9941d)
and [CueTax](https://github.com/aevumworks/cuetax/tree/504895933f842d3aa15b4adf019023d222b363d2).
The integration verifies the exact source hashes before loading them.

```sh
python -m pip install openai==3.76.1 httpx2==2.18.2 jsonschema==4.26.0
python -B replay_agent_intent_chain.py --handoffcut-root /path/to/handoffcut --cuetax-root /path/to/cuetax
```

The [generated evidence figure](action-chain-demo/evidence.svg) is derived
from the frozen JSON, not illustrative estimates. Regenerate with
`python -B render_action_chain_evidence.py` and verify with `--check`.
The [frozen observations](observed-agent-intent-chain.json) contain eight
actual SDK mock streams and independent gate verdicts. Browser observations
are the archived native fixture, not a fresh browser run in this script;
the mock tool arguments and failure modes are invented. There is no live
API, real account credential, remote submission, tool dispatch, or
inference. Passing three evidence checks is not authorization to act,
a security sandbox, or a receiver settlement guarantee.

### Reuse the combined receipt on your own local observations

The [combined action-chain CLI](action_chain_receipt.py) accepts an
independently approved manifest, a separately captured observation bundle,
and pinned schema bytes. It assembles the original argument text **only**
from the selected approved stream slot; the caller cannot substitute an
unbound duplicate raw-argument field. Four independently reported gates
check request identification, form intent, streamed ownership, and
raw-versus-parsed argument fidelity. Passing is evidence agreement,
not authorization or permission to dispatch.

From just this source checkout (or its downloaded source ZIP):

```sh
python -m pip install jsonschema==4.26.0
python -B action_chain_receipt.py action-chain-demo/approved.json action-chain-demo/observed.json action-chain-demo/schema.json
```

The two pinned, unmodified MIT-licensed modules and their licenses are
included under [vendor/action-chain](vendor/action-chain/README.md).
The CLI verifies and compiles their exact source bytes. It also accepts
both optional `--handoffcut-root` and `--cuetax-root` arguments to
independently verify the same pinned original sources. Both modes produce
the same seven CLI control receipts. In a clean Python environment
containing jsonschema and its dependencies, neither OpenAI SDK nor
Pydantic was installed; the default command and all seven controls
worked without either checkout or a provider connection. This is a
source quickstart, not a published package or security sandbox.

The three example files describe a fictional request. The form capture
comes from the archived local Chrome fixture and the stream/parsed
arguments are invented. The CLI itself needs no SDK. It verifies and
compiles the exact bytes of the two pinned local checker modules.

The approved manifest has exactly `request_key`, `form`
(the form intent plan), `tool_plan` (the call-ownership plan),
`selected` (one approved `choice` and `tool`) and
`schema_sha256` (the independently approved schema bytes). The
observation has exactly `request_key`, `form`, `stream`,
and `parsed` (original parsed JSON text, kept as a string).
A separately supplied raw-arguments field is refused. The output
reports four gate booleans and redacted mismatch counts, never
request IDs, call IDs, field values or raw arguments. Exit 0 agreement,
1 mismatch, 2 unavailable/unsupported evidence. The request key is
a declared association, not cryptographic proof of source identity;
the caller remains responsible for approval and trusted capture.

Native CLI regression:
```sh
python -B replay_action_chain_cli.py
```
The [seven fictional CLI controls](observed-action-chain-cli.json)
include another request with three otherwise matching gates, parsed
arguments from a different valid owner, schema pin mismatch, unknown
selected slot, raw override and duplicate plan member. No tool execution
or real provider use is involved.

### A native form POST may deliver a different ordered field list

The [HTML entry-list algorithm](https://html.spec.whatwg.org/multipage/form-control-infrastructure.html#constructing-the-entry-list)
uses control eligibility, tree order and the actual submitter. The
[local native replay](replay_form_payload.py) uses seven authored form
variants, each with the same visible record value, observed control
geometry, button text and direct button hit. Each performs exactly one
actual native URL-encoded form POST to a fictional loopback receiver,
which sends the same success page. The independently approved ordered
fields are record R17, version v2 and action save.

| Case | Receiver's ordered-record evidence | Full field receipt |
| --- | --- | --- |
| Normal | R17 | pass |
| Readonly | R17 | pass |
| Disabled | omitted | fail |
| Unnamed | omitted | fail |
| Duplicate before | R71, R17 | fail (last-value view matches) |
| Duplicate after | R17, R71 | fail (first-value view matches) |
| Unnamed submitter | R17, action omitted | fail |

This is actual synthetic browser traffic to a local fixture, not a
remote action, authorization decision, screenshot-equality claim, or
proof of business effects. A repeated name may be intentional; the
receipt compares with the approved ordered pairs, not a blanket
prohibition on repeating names.

```sh
python -B replay_form_payload.py
python -B -m unittest test_form_payload_receipt
```

ChromeDriver/Selenium is used by hosted CI, Playwright can be selected
with `--playwright --browser /path/to/chrome`. The retained
[local Chrome 151 observations](observed-form-payload.json) keep the
literal fictional controls. The [independent ChromeDriver/Selenium replay](observed-form-payload-selenium.json) returned the same seven verified results. The fictional server intentionally delays its response by 200 ms: the controller waits for the receiver page after one click, never repeats the submission. This corrects the original hosted Selenium observation that could return from click before the receiver page was visible. A developer can use the dependency-free
receipt on independently approved and receiver-observed ordered
string-pair JSON arrays, e.g. `[["record","R17"],["version","v2"],["action","save"]]`:

```sh
python -B form_payload_receipt.py approved.json receiver.json
```

Exit 0 means exact ordered pair match, 1 means mismatch, 2 unavailable.
The result returns pair counts and first/last-value projection equality
without printing names or values. Supply the receiver's actual evidence;
the tool does not operate a live website, collect credentials or request
retries. Multipart files, request routing and committed business effects
are outside its scope.

### Extend approved action evidence to an independent receiver settlement

Even all four action-chain checks passing does not establish a final
business effect. The new offline `action_settlement_receipt.py` composes
the existing pinned form/stream/argument gate with HandoffCut's
[pinned delivery gate](https://github.com/aevumworks/handoffcut/blob/ca1deb2e1eb59256cfbfce93ee851706ac0f74a4/delivery-gate.mjs).
It requires an independently approved receiver contract whose operation
equals the approved request key and whose exact payload digest matches
the independently approved selected tool-argument digest.

Try the fictional bundled action and settled receiver without a provider
or browser:

```sh
python -m pip install jsonschema==4.26.0
python -B action_settlement_receipt.py action-chain-demo/settlement-approved.json action-chain-demo/observed.json action-chain-demo/schema.json action-chain-demo/settlement-receiver.json
```

The combined approval nests the existing action plan plus the receiver
authority, operation, target and payloadSha256. The actual receiver
export must be independently generated from settled effects and declare
its coverage, not be inferred from preflight success. Optionally apply
`--require-approved-sha256` to the exact combined approval bytes.
The bridge copies three exact pinned HandoffCut source files into a
fresh temporary directory before invoking Node, and compares the
existing action guard with its embedded source checks.

The [native SQLite receiver experiment](test_action_settlement_receipt.py)
uses a separate settled reader after an authored transaction; the received
effect is the exact approved raw argument payload in this deliberately
bounded fixture. Actual seven CLI outcomes distinguish exact effect,
no commit, wrong destination, wrong bytes, duplicate effect, incomplete
coverage and a wrong preaction request with an otherwise correct effect.
Three mismatched-contract/pin controls are unavailable. Only a matching
action and exactly-once matching receiver evidence return 0; mismatch or
unknown returns 1, unavailable evidence returns 2. No tool calls or
external network requests occur. This is not a real-world transaction
guarantee, dispatch authorization or retry instruction. The receiver
must independently establish admission, immutable effect identity,
payload mapping and scope; arbitrary transformed business payloads
require a separately specified binding.

### Native form gesture through independently settled receiver

Run `python -B -m unittest -v test_native_action_settlement` for the local HTTP/SQLite controls.
With Chrome, ChromeDriver, Selenium, Node and jsonschema installed, run
`python -B replay_native_action_settlement.py` for the native browser replay.
The fixed synthetic stream is deliberately held constant; the browser's native submitter
and ordered FormData are observed after an actual Enter or Preview click. The independent
receiver is a closed loopback SQLite database. All six expected responses are HTTP 200:
only the exact committed effect should pass. Rollback, JavaScript Number rounding of
a large identifier, wrong target, duplicate commit and unexpected Preview are controls.
This is a fictional integration fixture, not a live model or a real dispatch capability.

### A FormData preview may change native submission

A separate [native Chromium loopback fixture](observed-formdata-preflight.json)
keeps the visible title, button and gesture fixed. Its fictional
`formdata` listener appends a sequence field. Both the constructor and
native submission construct an entry list, as specified in the
[HTML standard](https://html.spec.whatwg.org/multipage/form-control-infrastructure.html#constructing-the-entry-list).

| Observation before submission | Events | HTTP requests | Receiver sample |
|---|---:|---:|---|
| None | 1 | 1 | 1 |
| Passive DOM fields | 1 | 1 | 1 |
| FormData constructor | 2 | 1 | 2 |
| Constructor in uncancelled submit listener | 2 | 1 | 2 |
| Constructor only | 1 | 0 | absent |
| Cancelled submit, no constructor | 0 | 0 | absent |

The preflight projection itself matches the independently chosen sample=1
contract, but the actual receiver payload does not. Apply the existing
ordered-pair receipt to independently observed receiver fields, not a
second entry-list construction. This is a stateful fictional page,
not a claim that observing arbitrary sites changes their submissions;
it makes no real dispatch, network retry, or business-effect guarantee.

```sh
python -B -m unittest test_formdata_preflight
python -B replay_formdata_preflight.py
# Or a local Chromium with Playwright installed:
python -B replay_formdata_preflight.py --playwright-chromium /path/to/chromium
```

### Preserve reading anchors across continuous page zoom and resize

Motivated by [Linger #2025](https://github.com/simplexai-labs/linger/issues/2025),
a bounded native browser fixture uses 100 fictional variable-height page
slots. It compares restoring the old scrollTop against capturing the
page ID and fractional position under a fixed viewport reading line,
then restoring that position after relayout. The marker and actual
element hit are measured independently of the restore calculation.

| Native Chromium 143 control | Old pixel offset error | Page-anchor error |
|---|---:|---:|
| Zoom in | 9,187.5 CSS px | 0.5 px |
| Zoom out | 13,781.75 CSS px | 0.75 px |
| Viewport resize | 175 px | 0 px |

The top and bottom boundary controls explicitly report clamping when
the marker cannot be centered, not successful restoration. In all ten
cases every visible slot has a canvas and the exact active page window
equals visible pages plus one-page overscan, with at most six tiny
placeholder canvases mounted out of 100 slots. An independent receipt
checks page identity, marker tolerance and exact visible/active roster;
equal canvas count with a wrong page is rejected.

```sh
python -B -m unittest test_reader_anchor_receipt
python -B replay_reader_anchor.py
# or use local Playwright with a known Chromium binary:
python -B replay_reader_anchor.py --playwright-chromium /path/to/chromium
```

Only the three normal page-anchor controls qualify; neither clamped
case nor raw saved pixel offsets qualify. This is a fictional page-slot
geometry and mounting prototype. It does not render PDF.js pages,
measure actual PDF raster memory, implement a whole reader or patch
Linger. Gaps without a page are unqualified rather than assigned an
arbitrary page. [Measured native observations](observed-reader-anchor.json).

### Actual PDF.js raster completion is not current page/zoom ownership

The earlier page-slot geometry fixture is independent of PDF rendering.
This new experiment runs **actual PDF.js 5.4.624** and its worker in a
local Chromium page, rendering an original deterministic 100-page PDF
with alternating solid red/blue pages and two aspect ratios. It delays
only publication of a completed old raster, not PDF.js's internal
scheduler; no claim about a PDF.js defect or production Linger race.

| Control | Blind late publication | Generation-checked publication |
|---|---|---|
| Current page 2, old page 1 completes publication late | red page 1, 120×160 | blue page 2, 160×120 |
| Current page 1 at 2× zoom, old 1× publication late | red, 120×160 | red, 240×320 |

The final canvas center RGB and dimensions are read from actual rendered
pixels, independently of its claimed page label. The second experiment
replaces a five-page render window (48–52 → 88–92); all ten real page
rasters have expected colors/dimensions and five peak mounted canvases
out of 100 pages. This is mounted DOM count, not total PDF.js/worker
memory or cancellation performance. A host integration must bind
publication to a generation and the requested page/scale, not infer
ownership from a finished render task.

Native replay requires local Chrome/ChromeDriver and Selenium, or
Playwright with a chosen Chromium executable. Fetch the pinned public
npm archive and verify its SHA-256 (script also checks both build files):
```sh
npm pack pdfjs-dist@5.4.624 --ignore-scripts
echo "5c387457cd03cc2e7b9c9b1ed642e8148d1ba44c3b8e5b5b771526feb24b61b9  pdfjs-dist-5.4.624.tgz" | sha256sum -c -
tar -xzf pdfjs-dist-5.4.624.tgz package/build/pdf.mjs package/build/pdf.worker.mjs
python -B replay_pdfjs_window.py package/build
python -B -m unittest test_pdfjs_window
```

No user PDF, external viewer, account or provider API is accessed.
[Observed PDF.js raster controls](observed-pdfjs-window.json).

### Continuous reader integrated prototype with real PDF.js pages

The [local fixture](pdfjs-reader-fixture.html) combines the page-anchor and
generation fence ideas with the same 100-page original PDF and actual
PDF.js worker. The scroll container uses page-sized slots; a single render
pump coalesces changes, cancels the previous task and publishes only
the current generation. A toolbar has previous/next and zoom controls,
and ordinary wheel scrolling updates the displayed page. It is an
experimental reader, not a production PDF editor or Linger patch.

Six native interaction stages verify page identity at the actual
viewport hit, quarter-page anchor across zoom/resize, next-page
navigation, rapid jump (a real interrupted render), and actual browser
wheel navigation. Each settled canvas has the expected sampled RGB,
bitmap dimensions, and exact visible+overscan membership. The prototype
keeps at most six mounted canvases and one in-flight scratch render in
these cases. This does not measure PDF.js worker memory, arbitrary
document support, or frame rate. It intentionally loads page metadata
for the 100-page fixture and bounds only the raster window.

Using the same pinned PDF.js build files as above:
```sh
python -B replay_pdfjs_reader.py package/build
python -B -m unittest test_pdfjs_reader
```
See [recorded interactions](observed-pdfjs-reader.json).

### Exact integer grids for dense rectangle audits

The coordinate-compressed sweep uses a bounded common denominator per
axis where one exists. Scaling each coordinate to an integer preserves
edge ordering and multiplicity; divide the final integer area by the
product of the two scales. If an axis's LCM exceeds 2²⁴, the original
exact Fraction sweep remains in use. No snapping, float conversion
or CSS visibility assumption changes.

```sh
python -S -B benchmark_rational_grid.py
```

One direct previous/current source run on 24 invented dense scenes
(256 fragments and 256 covers per scene, independent denominators
3 and 5) returned identical full reports. The measured elapsed time
was 2.538 to 0.663 seconds on Python 3.12.16. The optional replay
compares the rational and grid paths with the same fixture, and the
tests retain independent integer-cell and bitset oracles, large
absolute offsets, and a large-denominator fallback case. Timings
are local observations, not browser-measured render speed.
