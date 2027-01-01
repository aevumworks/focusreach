# Keep the task output and disclosure control reachable on a small screen

[Linger #2103](https://github.com/simplexai-labs/linger/issues/2103)
requests mobile background-task detail collapse. The pinned web
implementation at commit 15c0f6c078246d839bd737df97bf9660f7b52630
uses the 110-pixel folded height and bottom Spoiler control in
`task-input-bubble.tsx` (blob 6b19832f1efe62322263a8a746b1e79d90ba21d7).
The mobile implementation is not present in this source checkout.

An independent synthetic browser fixture models those two web
layout decisions (not the Mantine component or a real mobile app).
Actual Chrome for Testing headless shell 159.0.8154.112 measured
four viewport widths (320/360/390/430) and three task text lengths
in two layouts: a 110px preview and bottom control versus a compact
40px sticky disclosure header. All twelve long/short paired checks
used real bounding boxes, scroll coordinates, programmatic button
activation and collapsed ARIA state in local HTML.

For all eight longer-task layouts the compact header brought the
progress block up by 110 pixels. The baseline toggle is not shown
for four short tasks and is outside the viewport when scrolled to
the middle of four longest tasks; it is visible in four intermediate
cases. The compact control remained reachable in all 12 checks;
after collapse the progress position and aria-expanded=false were
restored. There is a tradeoff: on the widest one-line case the
always-present header used 18 pixels more than the baseline.

This demonstrates layout options, not a production fix, accessibility
certification, physical touch/keyboard test or native mobile
measurement. No user account, real task or external page was used.

[Actual browser capture](task-disclosure-observed.json).
Replay using `python task_disclosure_native.py /path/to/chrome-headless-shell`
and review with `python -S -B task_disclosure_receipt.py task-disclosure-observed.json`.
