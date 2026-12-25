
"""
Provides essential utilites for the rest of TorBot app
"""
from queue import Queue
from threading import Thread
from requests.exceptions import HTTPError
import requests


# ALGORITHM UTILITY FUNCTIONS

_STOP = object()
MAX_WORKERS = 32


class WorkerPoolError(RuntimeError):
    """Tasks failed, after all submitted work and thread cleanup completed."""
    def __init__(self, failures):
        self.failures = tuple(failures)
        super().__init__('{} worker task(s) failed; remaining tasks were processed'.format(len(failures)))


def process_data(data_queue, data_stack, process, *args, failures=None):
    """Drain the queue; each get has a matching task_done, even on failure."""
    while True:
        data = data_queue.get()
        try:
            if data is _STOP:
                return
            for item in data if isinstance(data, list) else [data]:
                try:
                    # Preserve the existing callback's optional tuple argument.
                    result = process(item, args) if args else process(item)
                    if result:
                        data_stack.append(result)
                except BaseException as error:
                    if failures is not None:
                        failures.append(error)
        finally:
            data_queue.task_done()


def multi_thread(data, data_function, *args, max_workers=8):
    """Process finite input with 1..32 workers; drain before reporting failures.

    Callbacks must return (and bound their own I/O); Python threads cannot cancel
    an indefinitely blocked callback. Results retain the prior unordered format.
    """
    if isinstance(max_workers, bool) or not isinstance(max_workers, int) or not 1 <= max_workers <= MAX_WORKERS:
        raise ValueError('max_workers must be an integer between 1 and 32')
    items = list(data)
    if not items:
        return []
    count = min(max_workers, len(items))
    data_queue = Queue(count * 2)
    results, failures = [], []
    workers = [Thread(target=process_data, args=(data_queue, results, data_function, *args),
                      kwargs={'failures': failures}, name='TorBot-worker-{}'.format(i), daemon=True)
               for i in range(count)]
    started = []
    try:
        for worker in workers:
            worker.start()
            started.append(worker)
        for item in items:
            data_queue.put(item)
    finally:
        for worker in started:
            data_queue.put(_STOP)
        data_queue.join()
        for worker in started:
            worker.join()
    if failures:
        raise WorkerPoolError(failures)
    return results


# Networking functions

def get_url_status(url, headers=False):
    """
    Uses GET request to check if website exists

    *NOTE: May look into changing this to HEAD requests to improve perf

    Args:
        url (str): url to be tested

    Return:
        something? (int/Response object): return value of the connection
        object's GET request if successful & zero upon failure
    """
    try:
        if headers:
            resp = requests.get(url, headers=headers)
        else:
            resp = requests.get(url)
        resp.raise_for_status()
        return resp
    except (ConnectionError, HTTPError):
        return 0
