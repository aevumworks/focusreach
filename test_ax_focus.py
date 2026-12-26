import unittest
from replay_ax_focus import verify


class AXFocusTest(unittest.TestCase):
    def test_observation_preserves_distinct_focus_and_ax_states(self):
        obs = {"boxes": {k: [120, 80] for k in ("start", "hidden", "inert", "end")},
               "forward": ["start", "hidden", "end"],
               "ax_before": {"start": True, "hidden": False, "inert": False, "end": True},
               "aria_hidden_after_focus": "true", "ax_hidden_while_focused": False}
        self.assertFalse(verify(obs)["hidden_while_focused_exposed"])
        obs["ax_hidden_while_focused"] = True
        self.assertTrue(verify(obs)["hidden_while_focused_exposed"])
        obs["forward"] = ["start", "end"]
        with self.assertRaises(ValueError):
            verify(obs)
