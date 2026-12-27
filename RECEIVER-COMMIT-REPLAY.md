# A correct browser click and HTTP response do not establish settlement

This cross-project experiment uses an original fictional local browser UI,
an ephemeral **127.0.0.1-only** test endpoint, a real temporary SQLite ledger
and the [existing HandoffCut receipt reducer](https://github.com/aevumworks/handoffcut/blob/fc7522483f5ab585bd54572269b37c3779fb44fb/study/receipt-summary/README.md).
No account, real workflow, external request, uploaded file or live action
is involved.

The button records a fictional review of R17, revision v2. Actual Chrome
151.0.7922.34 delivers the click and JavaScript records the real HTTP
status. The closed receiver commits or rolls back a concrete SQLite 3.55.0
transaction. Once the endpoint stops, a separate connection reads all
settled effects, including wrong record IDs, and the pinned HandoffCut CLI
evaluates an independently defined obligation.

| Fixture | Clicks / received requests | Actual HTTP | Committed / matching effects | Complete exact / at least |
| --- | --- | --- | --- | --- |
| Correct | 1 / 1 | 200 | 1 / 1 | yes / yes |
| Rolled back despite response | 1 / 1 | 200 | 0 / 0 | no / no |
| Wrong record committed | 1 / 1 | 200 | 1 / 0 | no / no |
| Correct commit before error | 1 / 1 | 503 | 1 / 1 | yes / yes |
| Two deliberate clicks | 2 / 2 | 200, 200 | 2 / 2 | no / yes |

These are deliberately constructed failure controls, not measurements of
an actual service's reliability. The UI reports accepted on HTTP 200, so
the first three cases have the same client-visible status but different
receiver outcomes. The 503 control has a committed effect even though
the UI reports failure. The second click in the last control is deliberate
fixture input, **not** a retry policy or a recommendation to retry a real
request. With incomplete coverage, one correct observed effect yields
unknown exactly-once even when at-least-once is yes; an independent trusted
receiver or other settlement evidence remains necessary.

## Reproduce

Obtain the pinned public [HandoffCut source ZIP](https://github.com/aevumworks/handoffcut/archive/fc7522483f5ab585bd54572269b37c3779fb44fb.zip)
and extract it locally. The replay checks the SHA-256 of the four required
JavaScript modules, copies only those exact bytes to a fresh temporary
directory and executes the offline receipt command there. Use trusted local
Node 24, a local browser and matching test driver.

```sh
python -m pip install selenium==4.37.0
python -B replay_receiver_commit.py --handoffcut-root /path/to/handoffcut-source
python -B -m unittest test_receiver_commit -v
```

Alternatively, with local Playwright and a local Chrome executable
(the test keeps the browser sandbox enabled):

```sh
python -B replay_receiver_commit.py --handoffcut-root /path/to/handoffcut-source --playwright --browser /path/to/chrome-headless-shell
```

The [retained report](observed-receiver-commit.json) records both complete
and incomplete verdicts and independent counts. The real browser uses only
a randomly scoped local synthetic endpoint which shuts down before the
SQLite evidence is read; every fixture and copied companion file is removed.
This demonstrates distinct client, receiver and coverage evidence on
one closed fixture, not an exactly-once service, general browser safety
guarantee, retry authority or a live provider adapter. No secrets or user
files are read, no real external side effects occur, and there is no
public listener.
