# A loaded font is not a delivered stage

A staged web UI may show text early, but use the wrong font, demand a
later font shard too soon, or display a button that does not do anything.
A complete package and `document.fonts.check()` are insufficient to
establish these distinct outcomes. The [CSS Font Loading specification](https://www.w3.org/TR/css-font-loading/#font-face-set-check)
allows a positive result when text can use fallback. This is documented
behavior, not a browser defect.

## Try the measured evidence offline

Extract the development source and run with Python 3.10+, without
installing a browser or third-party packages:

```sh
python -S -B staged_font_receipt.py staged-font-plan.json observed-staged-font.json --case good
python -S -B staged_font_receipt.py staged-font-plan.json observed-staged-font.json --case eager
python -S -B staged_font_receipt.py staged-font-plan.json observed-staged-font.json --case inert
```

Exit 0 means the selected observation meets the explicit plan; exit 1
means it differs (the latter two examples intentionally fail); exit 2
means the receipt is unavailable. The independent receipt ignores the
producer's `passed`, `expected_custom` and `check` flags. It checks the
captured face name and custom font indicator of the single-character DOM
probe, exact requested font names per stage, stage payload byte budget,
and the recorded action effect. Review the approved plan separately.

## Actual Chromium result

The [candidate native Actions run](https://github.com/aevumworks/focusreach/actions/runs/52696678013)
executed Chrome 159.0.8154.58. All six cases had three positive font checks.
Generated geometric fonts contained invented glyphs A, B, C (not external
font assets). A fresh browser context for each case intercepted the
fictional page and font responses locally. The synthetic plan permits
one intended font response per stage, up to 900 payload bytes, and a
successful first harbor button action.

| Control | Correct native faces | Cover font bytes | First action effect | Receipt |
| --- | ---: | ---: | --- | --- |
| Intended staged demand | 3/3 | 860 | yes | pass |
| Cover character assigned to harbor font | 2/3 | 904 | yes | fail |
| All three fonts demanded at cover | 3/3 | 2,588 | yes | fail |
| Visible button without handler | 3/3 | 860 | no | fail |
| Harbor character assigned to story font | 2/3 | 860 | yes | fail |
| Cover character absent from all custom faces | 2/3 | 0 | yes | fail |

The fallback-only case actually used Liberation Sans on this runner,
while the positive `document.fonts.check()` persisted. The eager case
used every expected font but exceeded the early payload budget. The
inert case met all font expectations but the ordinary click had no
recorded effect. Native face acquisition uses
[CDP `CSS.getPlatformFontsForNode`](https://chromedevtools.github.io/devtools-protocol/tot/CSS/#method-getPlatformFontsForNode).
The byte counts are intercepted synthetic font response sizes, not network
transfer timings or real application startup performance. The fixture
checks simple DOM text after font readiness and animation frames, not
screenshot pixels, canvas text, actual glyph appearance, full font-file
identity, or production performance. It does not test any external app.

## Repeat the actual native control

```sh
python -m pip install playwright==1.62.0 fonttools==4.61.1
python -B replay_staged_font.py --chrome /path/to/chrome > observed-new.json
python -S -B -m unittest test_staged_font_receipt
```

Use a locally installed Chromium-compatible browser. Browser version and
fallback face can differ, but the explicit receipt must classify the six
controls. The native workflow independently evaluates fresh observations
against the checked-in plan, rather than comparing version strings.
