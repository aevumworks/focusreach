# Wait for the correct operation, not a fixed delay

The local synthetic page holds a visible, enabled fictitious **Apply**
button constant while an asynchronous operation changes an input's live
IDL `value`. Updating this property need not change the HTML `value`
attribute or trigger an attribute MutationObserver. In an integrated
application the explicit operation-ready event carries a generation;
a gate waits for the current generation and checks the live record
before allowing a real local pointer action. This gate is a test
pattern, not a general browser agent or permission override.

Six controls have independently specified expected action decisions:

| Local scenario | Event-based gate |
| --- | --- |
| Current generation, fast update | Apply to R17 |
| Current generation, slow update | Apply to R17 |
| Silent IDL update, no event | No action |
| Stale generation followed by current | Wait for current; apply to R17 |
| Current generation, wrong record | No action |
| No update | No action |

The native replay compares this to a deliberately blind fixed 500 ms
wait. The slow update is scheduled after 1300 ms; the fixed strategy
should click the old record before the update. Timing is measured on
the actual artificial page, not a claim about speed on external sites.
The fixture has no navigation or service-side effect and blocks network
requests. The script records actual trusted click events, live value,
attribute, mutation count, elapsed time and monotonically sequenced
observations; it does not claim settlement of a remote operation.

```sh
python -B -m unittest test_operation_ready_receipt -v
python -m pip install playwright==1.62.0
python -B replay_operation_ready.py --chrome /path/to/chrome
```

The independent receipt requires the approved generation and record,
a matching readiness observation preceding the trusted bound action,
and no duplicate/unintended click. Expectation and observation case
rosters must match; an empty click list is meaningful only for an
explicitly captured case, not an absent or incomplete record. No action
is invoked by the receipt itself.

```sh
python -B operation_ready_receipt.py approved.json observed.json \
  --require-approved-sha256 APPROVED_SHA256
```

Approved rows: `{"case":"x","generation":"current","record":"R17","action":true}`.
Observed rows: `{"case":"x","decision":"ready","events":[{"seq":1,"generation":"current","record":"R17"}],"clicks":[{"seq":2,"record":"R17","trusted":true}]}`.
The report uses ordinals, counts and verdicts rather than data values.
A receipt for one UI observation does not prove remote server settlement.
A third-party page may not expose an authoritative readiness event;
the example deliberately abstains in that situation.

At initial development, local standard-library positive and negative
controls passed. The cloud shell's installed Chromium launcher lacked
its executable and the Playwright browser download was blocked.
The native hosted workflow is the real browser validation gate; no
native timing measurement is claimed until that replay completes.
