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

## Excluding unrelated covers for fragmented targets

If the nonempty clipped fragments lie in a bounding rectangle B, then
T minus O is exactly T minus (O intersect B). Crop each cover to B
before evaluating the two union areas. Importantly, B is never used
as a replacement for the target union. Covers in gaps inside B still
participate, and their contribution cancels between the union terms.
When all target fragments are clipped out, coverage is exactly zero.

Compared with `a7598fc`, three local synthetic workloads at the
256-fragment and 256-cover limit produced identical complete reports
(ten alternating runs per implementation, Python 3.12):

| Workload | Prior median | New median |
| --- | ---: | ---: |
| Covers far outside fragment bounds | 14.41 ms | 6.41 ms |
| Dense overlapping fragments and covers | 7.83 ms | 6.88 ms |
| All fragments clipped out | 10.47 ms | 4.94 ms |

For the first and third scenes the viewport is 2,000 square, fragments
are [i,i%100,i+100,i%100+100], and covers are
[1000+i,1000+i%121,1010+i,1010+i%121], i=0..255. The third scene
adds clip [500,500,2000,2000]. Dense input is the maximum-count
test in test_fragments.py. These are geometry calculation times,
not browser action speed or proof of actual paint/hit behavior.
The exact cell and bitset oracle tests still pass, including an
explicit case with clipped-away fragments, distant covers, partial
coverage and a cover touching a target edge.
