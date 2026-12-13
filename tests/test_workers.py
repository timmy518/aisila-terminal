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


class WorkersTranslationTests(unittest.TestCase):
    def test_translation(self):
        from translation import continuous as c
        from unittest.mock import Mock, patch
        stop = Mock()
        stop.wait.side_effect = [False, False, True]
        with patch.object(c, "_always_tick") as tick:
            c._translate_always(stop)
            stop.wait.assert_called_with(c.TR_ALWAYS_EVERY)
            self.assertEqual(tick.call_count, 2)
            self.assertIs(tick.call_args_list[0].args[0], tick.call_args_list[1].args[0])


class WorkersBackupTests(unittest.TestCase):
    def test_backup(self):
        import market_jobs as jobs
        import main
        from unittest.mock import Mock
        group, stop = Mock(), Mock()
        jobs.register(group)
        labels = {c.args[0] for c in group.add.call_args_list}
        if len(main.app.routes) == 81:
            self.assertIsNone(jobs.backup)
            self.assertNotIn("news-backup", labels)
        else:
            self.assertIn("news-backup", labels)
            from unittest.mock import patch
            load = Mock()
            stop.is_set.side_effect = [False, True]
            with patch.dict(jobs.backup.STATE):
                jobs.backup.run(stop, load, lambda: {"news_backup": False})
            stop.wait.assert_called_once_with(30)
            load.assert_not_called()


class WorkersTossTests(unittest.TestCase):
    def test_toss(self):
        import toss
        from threading import Event
        from unittest.mock import Mock, patch
        from os import environ
        import main
        group = Mock()
        with patch.dict(environ, TOSS_THREADS="0"):
            toss.register_workers(group)
            group.add.assert_not_called()
        with patch.dict(environ, TOSS_THREADS="1"):
            toss.register_workers(group)
        self.assertEqual([c.args[0] for c in group.add.call_args_list], ["toss-kr", "toss-us", "toss-us-rest"])
        self.assertTrue({"social-warmup", "market-warmup", "daily-score", "continuous-translation"} <= main.workers._jobs.keys())
        stop = Event()
        def receive():
            stop.set()
            return None
        from broker import stream
        with patch.object(stream, "conf", return_value="test"), patch.object(stream, "token", return_value="test"), \
             patch.object(stream, "us_wanted", return_value={"A": "A"}), patch.object(stream, "WS") as socket, \
             patch.dict(stream.SUBS), patch.dict(stream.DECL), patch.dict(stream.STREAMS["us"]):
            socket.return_value.recv.side_effect = receive
            stream.stream_loop(stop, "us")
            socket.return_value.close.assert_called_once_with()
            self.assertFalse(stream.DECL["us"])
            self.assertEqual(stream.STREAMS["us"]["codes"], 0)
