# Reuse identical geometric stages

The exact rectangle audit now reuses a union area whenever the complete
tuple of viewport/clip rectangles equals a previous stage. No approximate
geometry equivalence is inferred. For a fragmented target with no
intersecting covers, its uncovered area is exactly the clipped area.
The full report (including separate stage areas) remains unchanged.

A synthetic 256-fragment target, fully inside a 1,000 × 1,000 viewport,
with rectangles [i, i%100, i+100, i%100+100], i=0..255, had identical
complete old/new reports. Python 3.12 local median of 20 runs:
10.31 ms → 4.10 ms, about 2.5x. Real clipping/occlusion workloads may
still require separate unions; this is not a browser performance claim.
The exact independent cell oracle and added union-call test verify
both unchanged geometry and a genuinely smaller clipped area.
