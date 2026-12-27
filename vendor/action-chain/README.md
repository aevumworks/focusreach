# Pinned local action-chain checkers

These two unmodified MIT-licensed modules are from the independently tested
public source revisions below; their original licenses are included next to
each module. The composition executes only the exact source bytes whose
SHA-256 values match the independently specified constants in
`action_chain_receipt.py`.

| Module | Upstream revision | SHA-256 |
| --- | --- | --- |
| `handoffcut/tool_owner_receipt.py` | [0723521a](https://github.com/aevumworks/handoffcut/blob/0723521a8c4cea73b577a948931f924d24a9941d/tool_owner_receipt.py) | `149ee2fccccf82361e43060b726508f639818da3bcd24a31103107cf4bc91712` |
| `cuetax/tool_argument_gate.py` | [50489593](https://github.com/aevumworks/cuetax/blob/504895933f842d3aa15b4adf019023d222b363d2/pilots/schema-format/tool_argument_gate.py) | `b7ccd809d7e862176e98b93212df9dbcb3603d710a8c38312916b6227368b1a5` |

The SDK and its dependencies are not vendored; this local command only
needs Python and jsonschema. Upstream changes do not automatically change
this snapshot. Update both the pinned source and its independent tests
deliberately.
