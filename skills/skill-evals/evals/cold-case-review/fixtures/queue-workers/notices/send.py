import queue
import threading

from notices import smtp

WORKERS = 3
_pending = queue.Queue()


def notify(address, text):
    _pending.put((address, text))


def _work():
    while True:
        address, text = _pending.get()
        try:
            smtp.send(address, text)
        except smtp.Refused:
            pass
        finally:
            _pending.task_done()


def start():
    for _ in range(WORKERS):
        threading.Thread(target=_work, daemon=True).start()
