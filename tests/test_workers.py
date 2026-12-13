import unittest


class WorkersLifecycleTests(unittest.TestCase):
    def test_lifecycle(self):
        from worker_lifecycle import WorkerGroup
        from fastapi import FastAPI
        from fastapi.testclient import TestClient
        from threading import Event
        group, active, finished = WorkerGroup(), Event(), []
        def worker(stop, label):
            active.set()
            if stop.wait(10):
                finished.append(label)
        group.add("test-worker", worker, "done")
        with self.assertRaises(ValueError):
            group.add("test-worker", worker)
        self.assertFalse(active.is_set())
        app = FastAPI(lifespan=group.lifespan)
        for i in range(2):
            active.clear()
            with TestClient(app):
                self.assertTrue(active.wait(3))
                with self.assertRaises(RuntimeError):
                    group.start()
                with self.assertRaises(RuntimeError):
                    group.add("late-worker", worker)
            self.assertEqual(finished, ["done"] * (i + 1))
        group.stop()


class WorkersWarmupTests(unittest.TestCase):
    def test_warmup(self):
        import market_jobs as jobs
        from threading import Event
        from unittest.mock import Mock
        group, stop, calls = Mock(), Event(), []
        jobs.register(group)
        rows = {c.args[0]: c.args[1:] for c in group.add.call_args_list}
        self.assertEqual(rows["social-warmup"], (jobs.warm, jobs.SOCIAL.get))
        self.assertEqual(rows["market-warmup"], (jobs.warm, jobs.NAMES.get, jobs.calendar_data, jobs.NEWS.get))
        jobs.warm(stop, lambda: calls.append(1), stop.set, lambda: calls.append(2))
        self.assertEqual(calls, [1])
