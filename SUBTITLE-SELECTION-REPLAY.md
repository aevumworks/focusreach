# A selected track and a delivered subtitle request are different identities

[Jellyfin #19088](https://github.com/jellyfin/jellyfin/issues/19088)
reports stale subtitle selection during overlapping requests. The
reporter already has a proposed patch; this is an independent
source-level browser witness rather than a competing upstream PR.

The reviewed Jellyfin Web master source at commit
039ea518c7ab7bb0b24f69316fcf089ea7af7369, plugin.js blob
36fbd4cb2b99e4519541545002b2d3f098b069e0, provides the exact
`setTrackForDisplay` and `renderSubtitlesWithCustomElement` bodies.
The replay extracts only those checked methods into a synthetic
class and real local DOM; other methods are small explicit stubs
for primary track rendering, clearing and deferred fetch responses.
No actual media, server, network subtitle transfer, native track
path, TV or real Jellyfin client is tested.

Actual Chrome for Testing headless 159.0.8154.112 ran ten paired
synthetic schedules: A→B both completion orders, A→B→A all six
orders, select then off, and one selection. The source-level
baseline gave six wrong final visible subtitle request owners
despite the selected track state being correct. A scoped generation
check at callback admission (not an upstream patch) produced the
correct owner and element count for all ten. A repeated track ID
must not make an earlier request equivalent to the current request.

[Actual DOM and callback observations](subtitle-selection-observed.json).
The offline receipt reviews paired expected and actual request
identities and final subtitle element count; it neither performs
subtitles requests nor changes an application.

Replay with the exact pinned source file and local Chrome:
`python subtitle_selection_native.py /path/to/plugin.js /path/to/chrome-headless-shell`.
