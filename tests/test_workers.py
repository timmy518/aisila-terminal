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
