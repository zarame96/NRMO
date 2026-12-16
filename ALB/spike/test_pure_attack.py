"""Regression tests for the ALB research simulator."""
import unittest
from unittest.mock import patch

import numpy as np
import orchestra as O
from conductor import draw_world
from entry_eval import BASE, SE
from pure_attack import choose


def plan(edge, left=1, goal=None):
    return choose([edge, -.006], [0, 0], [-.005, -.004],
                  dict(slide=[], search=[], flip=[]), .03, left, goal=goal)


class TestAttack(unittest.TestCase):
    def test_stake_range_and_objective(self):
        self.assertEqual(plan(.02).fraction, 1.)
        self.assertEqual(plan(-.002).fraction, 0.)
        self.assertTrue(0 < plan(.0002).fraction < 1)
        self.assertEqual(plan(-.002, goal=1.2).fraction, 1.)

    def test_horizon_changes_budget(self):
        self.assertEqual(plan(-.002, 1).spend, 0.)
        self.assertGreater(plan(-.002, 100).spend, 0.)
        self.assertNotEqual(plan(-.002, 100).steps, plan(-.002, 400).steps)

    def test_final_work_and_replay(self):
        rng = np.random.default_rng(71)
        worlds = [draw_world(rng, O.KINDS[int(rng.integers(len(O.KINDS)))]) for _ in range(80)]
        with patch.multiple(O, **{**BASE, **SE, "STRICT": True, "FIXRNG": True}):
            for T in (1, 25, 26, 27, 400):
                for i, w in enumerate(worlds):
                    with patch.object(O, "TRACE", []) as trace:
                        O.run("orchestra", w, 7100000 + i, T)
                        self.assertIsNone(trace[-1][1])
            for w in worlds[:5]:
                for goal in (None, 1.2):
                    plans = []
                    O.run("pure_attack", w, 7, 26, goal=goal, plans=plans)
                    self.assertEqual(len(plans), 26)
                    self.assertIsNone(plans[-1].work)
                    self.assertTrue(all(0 <= a.fraction <= 1 for a in plans))
                    replay = []
                    with patch.multiple(O, BUDGET=0., SPEND_BASE=0., FLIP_BUD=0.,
                                        XP=0., XCAP=0., SWITCH=10., EST="oracle", H=1):
                        O.run("pure_attack", w, 7, 26, goal=goal, plans=replay)
                    self.assertEqual(plans, replay)

    def test_no_hidden_truth_in_initial_choice(self):
        w = draw_world(np.random.default_rng(17), "hidden")
        plans = []
        other = []
        O.run("pure_attack", w, 4, 3, plans=plans)
        O.run("pure_attack", dict(w, kind="rich", hid_mu=.9, q=1., shift=1.), 4, 3, plans=other)
        self.assertEqual(plans[0], other[0])


if __name__ == "__main__":
    unittest.main()
