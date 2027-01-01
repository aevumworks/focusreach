# Find a fully hidden line inside a partly visible element

The union area is still the right measure of aggregate geometry. But
a partly visible multi-line reference may have one completely covered
fragment and another clear fragment. A single aggregate classification
does not locate that difference.

```sh
python -S -B reach.py fragments-example.json --per-fragment
```

The existing default report is unchanged. With `--per-fragment`, each
scene additionally returns a `fragment_diagnostics` list in supplied
fragment order (zero-based `fragment_index`). Each row gives the same
exact area fields and classification as a single-target audit. These
separate rows can overlap and **must not be added** to obtain the scene
union area. They are observations of the supplied geometry, not stable
semantic identities or proof of actual pixels, accessibility or hit
behavior. All fragments use the same explicitly declared viewport,
clipping region and opaque-cover roster as the aggregate.

A synthetic reference with a 100 px² fully covered first fragment and a
1,600 px² clear second fragment reports overall
`partially_covered`, plus per-fragment `fully_covered` and
`geometrically_clear`. Overlap, clipping and numeric-zero cases are
tested independently; the aggregate result is bit-for-bit unchanged
apart from the optional list.

```sh
python -S -B -m unittest test_fragment_diagnostics test_fragments test_reach
```

The existing authored Chromium fixture's fully covered, one-covered and
clear controls also have a dedicated CI assertion against their observed
fragment-center hits, only for those known opaque aligned covers. This
is not a general inference from a single sample point.

The implementation retains the current two-union exact aggregate
algorithm. A direct dual-layer sweep experiment had no reliable
advantage and was not substituted for the existing behavior.
