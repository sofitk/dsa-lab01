"""Supplied coordination for one process; no persistence or cross-service state.

The server has several worker threads. Keep ID allocation and updates together
under a lock. Return copies, and never hold the lock while delivering a stream.
Students call these methods; they do not need to implement synchronization.
"""

from threading import Lock


class ItemStore:
    def __init__(self):
        self._lock = Lock()
        self._items = {}
        self._next_id = 1

    @property
    def next_id(self):
        with self._lock:
            return self._next_id

    def get(self, item_id):
        with self._lock:
            item = self._items.get(item_id)
            return None if item is None else dict(item)

    def create(self, fields):
        """Call only AFTER validation; add exactly one complete item atomically."""
        with self._lock:
            item = {"id": self._next_id, **fields}
            self._items[item["id"]] = item
            self._next_id += 1
            return dict(item)

    def snapshot(self):
        """Capture sorted copies NOW; later creations cannot change this list."""
        with self._lock:
            return [dict(self._items[item_id]) for item_id in sorted(self._items)]
