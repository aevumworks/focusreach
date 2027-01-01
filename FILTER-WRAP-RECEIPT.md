# Verify that filter labels fit within a horizontal layout

A flex container can have no horizontal scrollbar but still place a required
button outside its left edge. This receipt distinguishes missing or reordered
identities, measured left/right spill, zero-sized controls and horizontal
scroll width. The expected list is the independent approved ID roster; the
geometry is a capture of the component and its declared content container,
in the same CSS coordinate space. A half-pixel tolerance is used. An
intentionally hidden breakpoint is unassessed, never counted as pass.
This is horizontal geometry, not paint, keyboard, vertical overflow,
accessible name, or hit-target verification.

```sh
python -S -B filter_wrap_receipt.py observed-filter-wrap.json
```

Exit 1 means at least one scene needs review; exit 2 means unassessed or
invalid evidence when no known review result took precedence; exit 0 means
all supplied scenes passed. The bundled original-plus-control dataset
intentionally has failures and hidden breakpoints. Geometry captures contain
only synthetic numeric identities.

## Actual browser study

[Calibre-Web issue 3827](https://github.com/janeczku/calibre-web/issues/3827)
reports an overflowing index/filter bar in 0.6.28. We used the exact public
[0.6.28 source](https://github.com/janeczku/calibre-web/tree/c9b2e581bca0dc0825241fdfc46221fd941d9d35)
Bootstrap, style and standard CSS; and confirmed the component classes from
its list template. The replay provides synthetic component markup and label
rosters, not a full Calibre-Web page or actual library. All network requests
are blocked and no HTTP(S) request was observed. Local headless Chrome 159,
five viewports (360,800,1000,1200,1440), short/Latin/CJK mixed rosters.

Original desktop cases: 7 pass and 5 need review. A scoped wrap/max-width and
overflow-visible adjustment eliminates observed right spill/scroll, but all
five wrapping cases still have a 1px left spill because the joined-button
margins persist when items wrap to a new line. A second control that also
resets their left margin passed all 12 desktop cases. All six narrow hidden
cases are unassessed. This is a test control, not a production design or
proposed upstream fix; responsive layout, button styling and full user
interaction still require review. Other fonts and browsers may differ.

The captured data:
- [Original and complete control geometry](observed-filter-wrap.json) (30 scenes)
- [Naive wrap control geometry](observed-filter-wrap-naive.json) (15 scenes)

To reproduce the source-derived component experiment on an installed Chromium:
```sh
python -m pip install playwright==1.62.0
curl -fL https://codeload.github.com/janeczku/calibre-web/zip/c9b2e581bca0dc0825241fdfc46221fd941d9d35 -o source.zip
unzip source.zip
python -B filter_wrap_native.py calibre-web-c9b2e581bca0dc0825241fdfc46221fd941d9d35 --chrome /path/to/chrome > capture.json
python -S -B filter_wrap_receipt.py capture.json
```
Pass --naive-control to omit the margin reset. The browser experiment pins
four source files by SHA-256; it never loads an external page.
