"""Tests for coord.py. Run: python -m unittest -v"""
import multiprocessing
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import coord  # noqa: E402


class Clock:
    def __init__(self, t=1_000_000.0):
        self.t = t

    def __call__(self):
        return self.t


def _try_claim(args):
    folder, name = args
    ok, _ = coord.claim(folder, "service:payments restart", name, minutes=5)
    return name if ok else None


class Claims(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="coord-")
        self.clock = Clock()

    def test_a_free_resource_is_granted(self):
        ok, c = coord.claim(self.dir, "repo:shop/billing", "alpha", 10, "refactor", self.clock)
        self.assertTrue(ok)
        self.assertEqual((c["by"], c["until"]), ("alpha", self.clock.t + 600))

    def test_a_held_resource_is_refused_with_its_holder(self):
        coord.claim(self.dir, "repo:shop/billing", "alpha", 10, "refactor", self.clock)
        ok, holder = coord.claim(self.dir, "repo:shop/billing", "beta", clock=self.clock)
        self.assertFalse(ok)
        self.assertEqual((holder["by"], holder["note"]), ("alpha", "refactor"))

    def test_the_holder_renews_its_own_claim(self):
        coord.claim(self.dir, "db:migrations", "alpha", 10, clock=self.clock)
        self.clock.t += 300
        ok, c = coord.claim(self.dir, "db:migrations", "alpha", 10, clock=self.clock)
        self.assertTrue(ok)
        self.assertEqual(c["until"], self.clock.t + 600)
        self.assertEqual(c["since"], self.clock.t - 300)

    def test_an_expired_claim_frees_the_resource(self):
        coord.claim(self.dir, "db:migrations", "alpha", 1, clock=self.clock)
        self.clock.t += 61
        ok, c = coord.claim(self.dir, "db:migrations", "beta", clock=self.clock)
        self.assertTrue(ok)
        self.assertEqual(c["by"], "beta")

    def test_only_the_holder_can_release(self):
        coord.claim(self.dir, "file:state.json", "alpha", clock=self.clock)
        self.assertFalse(coord.release(self.dir, "file:state.json", "beta"))
        self.assertTrue(coord.release(self.dir, "file:state.json", "alpha"))
        self.assertTrue(coord.claim(self.dir, "file:state.json", "beta", clock=self.clock)[0])

    def test_wait_claims_as_soon_as_the_holder_releases(self):
        coord.claim(self.dir, "service:bot restart", "alpha", clock=self.clock)
        sleeps = []

        def sleep(seconds):
            sleeps.append(seconds)
            if len(sleeps) == 2:
                coord.release(self.dir, "service:bot restart", "alpha")
            self.clock.t += seconds

        ok, c = coord.wait_and_claim(self.dir, "service:bot restart", "beta", timeout=60, poll=5, clock=self.clock,
                                     sleep=sleep)
        self.assertTrue(ok)
        self.assertEqual((c["by"], len(sleeps)), ("beta", 2))

    def test_wait_gives_up_at_the_timeout(self):
        coord.claim(self.dir, "service:bot restart", "alpha", 60, clock=self.clock)

        def sleep(seconds):
            self.clock.t += seconds

        ok, holder = coord.wait_and_claim(self.dir, "service:bot restart", "beta", timeout=20, poll=5,
                                          clock=self.clock, sleep=sleep)
        self.assertFalse(ok)
        self.assertEqual(holder["by"], "alpha")

    def test_only_one_of_many_concurrent_sessions_gets_the_claim(self):
        names = ["session-%d" % i for i in range(8)]
        with multiprocessing.Pool(8) as pool:
            winners = [w for w in pool.map(_try_claim, [(self.dir, n) for n in names]) if w]
        self.assertEqual(len(winners), 1)
        claims, _, _ = coord.status(self.dir)
        self.assertEqual(claims["service:payments restart"]["by"], winners[0])

    def test_a_stale_lock_left_by_a_dead_session_is_broken(self):
        lock = os.path.join(self.dir, "state.lock")
        open(lock, "w").close()
        old = os.path.getmtime(lock) - coord.LOCK_STALE_SECONDS - 5
        os.utime(lock, (old, old))
        self.assertTrue(coord.claim(self.dir, "x", "alpha")[0])


class Board(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="coord-")

    def test_a_task_is_taken_by_one_session_only(self):
        t = coord.add_task(self.dir, "fix the flaky export test", "alpha")
        self.assertTrue(coord.take_task(self.dir, t["id"], "beta")[0])
        ok, task = coord.take_task(self.dir, t["id"], "gamma")
        self.assertFalse(ok)
        self.assertEqual(task["owner"], "beta")

    def test_finishing_a_task_leaves_a_handoff_note(self):
        t = coord.add_task(self.dir, "update the docs", "alpha")
        coord.take_task(self.dir, t["id"], "beta")
        self.assertTrue(coord.finish_task(self.dir, t["id"], "beta", "README and LEEME updated")[0])
        _, open_tasks, _ = coord.status(self.dir)
        self.assertEqual(open_tasks, [])
        self.assertEqual([n["kind"] for n in coord.read_notes(self.dir)], ["handoff"])

    def test_ids_keep_growing(self):
        ids = [coord.add_task(self.dir, "t%d" % i, "alpha")["id"] for i in range(3)]
        self.assertEqual(ids, [1, 2, 3])


class Notes(unittest.TestCase):
    def test_notes_are_filtered_by_age_and_kind(self):
        folder, clock = tempfile.mkdtemp(prefix="coord-"), Clock()
        coord.add_note(folder, "old", "alpha", clock=clock)
        clock.t += 3600
        coord.add_note(folder, "restarting the bot in 2 min", "beta", "announce", clock)
        coord.add_note(folder, "fyi", "beta", clock=clock)
        self.assertEqual([n["text"] for n in coord.read_notes(folder, since_minutes=10, clock=clock)],
                         ["restarting the bot in 2 min", "fyi"])
        self.assertEqual([n["text"] for n in coord.read_notes(folder, kind="announce")],
                         ["restarting the bot in 2 min"])


class CommandLine(unittest.TestCase):
    def test_exit_codes(self):
        folder = tempfile.mkdtemp(prefix="coord-")
        self.assertEqual(coord.main(["--dir", folder, "claim", "repo:x", "--by", "alpha"]), coord.GRANTED)
        self.assertEqual(coord.main(["--dir", folder, "claim", "repo:x", "--by", "beta"]), coord.HELD)
        self.assertEqual(coord.main(["--dir", folder, "release", "repo:x", "--by", "alpha"]), 0)
        self.assertEqual(coord.main(["--dir", folder, "task", "add", "write tests", "--by", "alpha"]), 0)
        self.assertEqual(coord.main(["--dir", folder, "task", "take", "1", "--by", "beta"]), 0)
        self.assertEqual(coord.main(["--dir", folder, "status"]), 0)


if __name__ == "__main__":
    unittest.main()
