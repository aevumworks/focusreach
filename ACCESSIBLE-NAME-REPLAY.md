# A screenshot and successful keyboard focus do not attest the button name

The invented local fixture has one visible button reading **Export report**,
a visible decoy label **Preview report** and a hidden **Archive report** label.
Only ARIA references or a hidden element's ID change. No action sends data or
operates a real application.

Native Chrome for Testing 151.0.7922.34 measured five cases using actual
DevTools Accessibility tree names/roles, a full pre-focus screenshot,
DOM geometry and a real keyboard Tab press:

| Case | Button pixels and geometry | Center hit and Tab focus | Browser AX name |
| --- | --- | --- | --- |
| Correct reference | same | target / target | Export report |
| Wrong existing target | same | target / target | Preview report |
| Hidden referenced label | same | target / target | Archive report |
| Missing reference | same | target / target | Export report |
| Duplicate ID with hidden first match | same | target / target | Archive report |

The screenshot RGB SHA-256 is equal in all five cases within this native run
and the same 240 × 56 button is directly hittable and focusable. Three
computed accessible names differ; the missing reference falls back to
button text in this fixture, so merely looking for an invalid reference
would overstate the actual name difference. A referenced hidden label is
not inherently invalid: the [Accessible Name and Description Computation](https://www.w3.org/TR/accname-1.2/)
describes hidden referenced text. A meaningful independent criterion is
the intended action name, not an assumption that visible and accessible
names must always be identical. The duplicate ID deliberately violates
unique-ID practice, and the observation is browser-specific.

No real user or agent task, screen reader speech, WCAG conformance, provider
action or successful export is measured. This is a local accessibility-tree
control, not a general accessibility oracle. The [DevTools Accessibility API](https://chromedevtools.github.io/devtools-protocol/tot/Accessibility/)
reports the computed name for the chosen DOM node in this context.

## Reproduce

From the source folder, with local Chrome and matching ChromeDriver:

```sh
python -m pip install Pillow==13.0.0 selenium==4.37.0
python -B replay_accessible_name.py
python -B -m unittest test_accessible_name -v
```

Or with the separately tested Playwright driver and a local Chrome binary
(the sandbox remains enabled in this path):

```sh
python -B replay_accessible_name.py --playwright --browser /path/to/chrome-headless-shell
```

The [native observation](observed-accessible-name.json) records the actual
geometry, hit identity, focus, references and rendered RGB hashes. Tests
reject a changed name even if geometry and screenshot metrics stay equal;
the live CI replay evaluates the actual browser rather than trusting the
retained JSON alone. A separate renderer may produce a different screenshot
hash; the comparison is within a renderer, not across OS or browser builds.
