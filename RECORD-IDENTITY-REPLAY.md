# The first matching action can change record without any visual change

A browser agent often encounters repeated "Preview report" buttons. A
role/name match, an unchanged screenshot, and equivalent rectangles do not
establish which record an unscoped action will operate on.

The local invented fixture contains two groups, Record R17 and Record R71.
Their CSS grid rows stay fixed. One control reverses the sections in DOM
order; their visible position, text, pixel output and computed button names
are unchanged. Clicking only appends a fictional record ID to a local
array; there is no report export, network, account, or external effect.

| Native control | Ordered DOM | Reversed DOM |
| --- | --- | --- |
| Screenshot RGB digest / keyed rectangles | Equal | Equal |
| Accessible name of both buttons | Preview report | Preview report |
| Center hit at each keyed rectangle | Same | Same |
| First actual Tab | R17 | R71 |
| Actual click on first matching button | R17 | R71 |
| Actual click scoped to Record R17 | R17 | R17 |

Native Chrome for Testing 151.0.7922.34 with Playwright also rejected the
ambiguous unscoped role/name locator before any click in both cases.
Explicitly choosing its first match allowed the intended fixture error
after reorder; the unique context-scoped role locator still activated R17.
This is expected [Playwright locator strictness](https://playwright.dev/docs/locators),
not a Playwright bug. The Selenium path checks the underlying DOM-first
and context-scoped actions (not Playwright strictness).

**Practical use:** retain the relevant record identity and the action name,
check that the selected context and target are unique, and verify the
actual outcome against that identity. A first-match override is not a
safety mechanism. An application may lack a trustworthy record key, and
the exercise does not establish external side-effect settlement, permission
to click, universal keyboard behavior or accessibility conformance.

## Reproduce the local test

```sh
python -m pip install Pillow==13.0.0 selenium==4.37.0
python -B replay_record_identity.py
python -B -m unittest test_record_identity -v
```

With an explicitly selected local Chrome executable and a local Playwright
installation (sandbox remains enabled in this path):

```sh
python -B replay_record_identity.py --playwright --browser /path/to/chrome-headless-shell
```

The [recorded observation](observed-record-identity.json) is the actual
Playwright native run. The live Selenium CI replay independently verifies
same-renderer pixel equality, computed accessibility names, keyed hit
geometry, keyboard order and delivered fictional record IDs. Tests do not
compare absolute pixel hashes between separate platforms or browser
versions. Neither driver is pointed at a real site.

If the record can change asynchronously, see the separate
[operation-scoped readiness replay](OPERATION-READY-REPLAY.md) for
generation and record observations preceding actual local clicks.
