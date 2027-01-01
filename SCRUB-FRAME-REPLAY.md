# Coalesced drag frames without losing the release target

An intermediate drag update may be expensive, but dropping events must not
drop the final user-selected position. This standalone frame scheduler
keeps down/up synchronous, delivers only the latest movement per pending
asynchronous animation frame, and invalidates scheduled callbacks on release
and cancellation. Cancellation is a caller-provided hook; do not use it to
pretend the original component already supports pointercancel. A new gesture
gets a distinct token even if a canceled callback later fires. Hover behavior,
hit testing, layout-change invalidation, touch/pointer capture and async API
result ordering remain the host's responsibility.

## Native controlled source replay

[Immich issue 34641](https://github.com/immich-app/immich/issues/34641)
reports timeline drag stalls. The
[v4.0.1 Scrubber handler](https://github.com/immich-app/immich/blob/276e3c4d6ad2090ae82fbd530a3cef6912ecae1a/web/src/lib/components/timeline/Scrubber.svelte#L318-L354)
is extracted from the exact Git blob 932b01a4a612de142fbba9ea8e72d466d36a6956
and runs in Node 24. Svelte reactive state, geometry and callback effects are
controlled mocks. There is no server, network, actual DOM or real drag
latency measurement. Native source inspection shows two onScrub calls
during initial drag start; this experiment leaves them unchanged.

Each of 16 synthetic sessions (1/17/1000/4096 intermediate moves;
1/4/16/64 moves per scheduled frame) preserved the exact original terminal
stop target and one stop event. No stale callback delivered after release.
For 4096 moves in groups of 64, the original handler made 4098 mock
geometry reads and scrub calls; coalescing made 66 of each, about 62×
fewer calls. These are deterministic invocation counts, not elapsed time,
browser layout measurements or an upstream fix. A production implementation
must also validate the actual stop callback semantics and responsiveness.

```sh
curl -fL https://raw.githubusercontent.com/immich-app/immich/276e3c4d6ad2090ae82fbd530a3cef6912ecae1a/web/src/lib/components/timeline/Scrubber.svelte -o Scrubber.svelte
node scrub_source_replay.mjs Scrubber.svelte
node --test test_scrub_frame_coalescer.mjs
```

The [observed native counts](observed-scrub-frame.json) are reproducible.
The helper is independent of Immich. It is not a proposed PR or a claim
that the original app's rendering stall has been resolved.

## Real browser component experiment

The source-level count was extended to actual native DOM layouts, without
claiming an installed Immich fix. The exact three pinned helpers execute
against 204 synthetic four-CSS-pixel month segments in Chrome for Testing
159.0.8154.112. The original getActive and findElementBestY call actual
document.elementsFromPoint and element.getBoundingClientRect. We instrument
only those calls and callback counts; the host's Svelte state and scrolling
effects are still simplified. Native requestAnimationFrame is used for the
coalescer. No real server, images, network requests, GPU comparison, trusted
device-input events, or full framework rendering benchmark was involved.

Six paired trials (1,024 intermediate moves, 16 or 64 moves per synthetic
frame pacing, 3 alternating original/control repetitions each) all reached the
independently calculated release: month 132, scroll fraction 530/816,
month-local fraction 0.5. No later gesture callback fired.

| Moves per frame | Original hit tests | Coalesced hit tests | Original rect reads | Coalesced rect reads |
|---|---:|---:|---:|---:|
| 16 | 1,026 | 66 | 2,052 | 132 |
| 64 | 1,026 | 18 | 2,052 | 36 |

Observed cumulative time inside the instrumented handlers, median of three
pairs: 52.4 → 15.4 ms and 40.4 → 2.7 ms respectively. Paced total elapsed
times include frame waits and do not show a corresponding speedup. These
timings are specific to the synthetic fixture, browser and machine,
not the reporter's hardware or an actual 50,000-image timeline.

```sh
python -m pip install playwright==1.62.0
python -B scrub_browser_native.py Scrubber.svelte --chrome /path/to/chrome
```

The [six real-browser observations](observed-scrub-browser.json) include
both count and timing evidence. CI checks counts and the independently
predicted terminal target, not machine-dependent timings.
