import threading
import time
import unittest
from unittest.mock import patch
from modules.utils import WorkerPoolError, multi_thread


class WorkerPoolTests(unittest.TestCase):
    def test_pool_is_bounded_and_threads_stop(self):
        lock = threading.Lock()
        active, peak = 0, 0
        def task(item):
            nonlocal active, peak
            with lock:
                active += 1
                peak = max(peak, active)
            time.sleep(0.003)
            with lock:
                active -= 1
            return item + 1
        self.assertEqual(sorted(multi_thread(range(40), task, max_workers=3)), list(range(1, 41)))
        self.assertLessEqual(peak, 3)
        self.assertFalse(any(t.name.startswith('TorBot-worker-') for t in threading.enumerate()))

    def test_failures_do_not_strand_remaining_work(self):
        processed, errors = [], []
        def task(item):
            processed.append(item)
            if item == 2:
                raise ValueError('synthetic failure')
            return item
        def run():
            try:
                multi_thread(range(20), task, max_workers=2)
            except WorkerPoolError as error:
                errors.append(error)
        thread = threading.Thread(target=run, daemon=True)
        thread.start(); thread.join(2)
        self.assertFalse(thread.is_alive(), 'queue join must not hang after callback errors')
        self.assertEqual(sorted(processed), list(range(20)))
        self.assertEqual(len(errors), 1)
        self.assertEqual(len(errors[0].failures), 1)

    def test_nested_tasks_continue_and_legacy_args_are_preserved(self):
        def task(item, args):
            if item == 2:
                raise RuntimeError('synthetic')
            seen.append((item, args))
            return item
        seen = []
        with self.assertRaises(WorkerPoolError):
            multi_thread([[1, 2, 3], 4], task, 'extra', max_workers=1)
        self.assertEqual(seen, [(1, ('extra',)), (3, ('extra',)), (4, ('extra',))])

    def test_empty_and_invalid_limits(self):
        self.assertEqual(multi_thread([], lambda item: item), [])
        for limit in [0, 33, True, 1.5]:
            with self.assertRaises(ValueError):
                multi_thread([1], lambda item: item, max_workers=limit)

    def test_base_exception_does_not_kill_worker_and_strand_queue(self):
        def task(item):
            if item == 1:
                raise SystemExit('synthetic')
            return item
        with self.assertRaises(WorkerPoolError):
            multi_thread([1, 2, 3], task, max_workers=1)

    def test_partial_thread_start_failure_cleans_up_started_workers(self):
        original = threading.Thread.start
        starts = 0
        def start(thread):
            nonlocal starts
            starts += 1
            if starts == 2:
                raise RuntimeError('synthetic thread-start failure')
            return original(thread)
        with patch('modules.utils.Thread.start', start):
            with self.assertRaises(RuntimeError):
                multi_thread([1, 2, 3], lambda item: item, max_workers=2)
        self.assertFalse(any(t.name.startswith('TorBot-worker-') for t in threading.enumerate()))


if __name__ == '__main__':
    unittest.main()
