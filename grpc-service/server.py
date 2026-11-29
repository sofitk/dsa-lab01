"""Lab 2 starter: lookup works; create and streamed listing are student work."""

from concurrent import futures
import math
import logging
import os
import time

import grpc
import items_pb2
import items_pb2_grpc
from stories import STORY, STORY_KEY
from store import ItemStore

LOG = logging.getLogger(__name__)


class InputError(ValueError):
    """Business validation failed, although the protobuf message was typed."""


def validate_item(request, allowed_statuses=None):
    """Return trimmed writable fields, or raise InputError.

    Proto3 omitted strings are empty. Require nonempty name/category and a
    status in the selected story. Validate BEFORE calling store.create().
    """
    if allowed_statuses is None:
        allowed_statuses = STORY["statuses"]

    name = request.name.strip()
    status = request.status.strip()
    category = request.category.strip()

    if not name:
        raise InputError("name must not be empty.")
    if not category:
        raise InputError("category must not be empty.")
    if status not in allowed_statuses:
        raise InputError("status must be one of: " + ", ".join(allowed_statuses))

    return {"name": name, "status": status, "category": category}


def wait_read_phase(context, seconds):
    """Supplied pacing for read-only experiments; never a transaction rollback."""
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        if not context.is_active():
            LOG.info("Read phase cancelled")
            context.abort(grpc.StatusCode.CANCELLED, "Read stopped after cancellation.")
        time.sleep(min(0.02, max(0, end - time.monotonic())))


class ItemService(items_pb2_grpc.ItemServiceServicer):
    def __init__(self, store=None, lookup_delay=0, list_item_delay=0):
        self.store = store if store is not None else ItemStore()
        self.lookup_delay = lookup_delay
        self.list_item_delay = list_item_delay

    def GetItemById(self, request, context):
        LOG.info("GetItemById id=%s", request.id)
        if request.id <= 0:
            context.abort(grpc.StatusCode.INVALID_ARGUMENT, "ID must be positive.")
        wait_read_phase(context, self.lookup_delay)
        item = self.store.get(request.id)
        if item is None:
            context.abort(grpc.StatusCode.NOT_FOUND, "No item has this ID.")
        return items_pb2.Item(**item)

    def CreateItem(self, request, context):
        """Validate first, then atomically create and return one item."""
        LOG.info("CreateItem called")
        try:
            fields = validate_item(request)
        except InputError as exc:
            context.abort(grpc.StatusCode.INVALID_ARGUMENT, str(exc))
        item = self.store.create(fields)
        return items_pb2.Item(**item)

    def ListItems(self, request, context):
        """Stream one item from a sorted snapshot at a time.

        Do not iterate a changing dictionary or keep its lock during delivery.
        An empty snapshot is a successfully completed stream of zero messages.
        Before each yield, call wait_read_phase(context, self.list_item_delay)
        for the optional support-only pacing experiment (default delay is zero).
        """
        LOG.info("ListItems called")
        snapshot = self.store.snapshot()
        for item in snapshot:
            wait_read_phase(context, self.list_item_delay)
            yield items_pb2.Item(**item)


def start_server(host="127.0.0.1", port=50051, store=None, lookup_delay=0, list_item_delay=0):
    server = grpc.server(futures.ThreadPoolExecutor(max_workers=4),
                         options=(("grpc.so_reuseport", 0),))
    service = ItemService(store=store, lookup_delay=lookup_delay, list_item_delay=list_item_delay)
    items_pb2_grpc.add_ItemServiceServicer_to_server(service, server)
    actual_port = server.add_insecure_port(f"{host}:{port}")
    if actual_port == 0:
        raise RuntimeError(f"Cannot listen on {host}:{port}; check whether the port is in use.")
    server.start()
    return server, service, actual_port


def main():
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    host = os.environ.get("GRPC_HOST", "127.0.0.1")
    port = int(os.environ.get("GRPC_PORT", "50051"))
    delay = float(os.environ.get("LOOKUP_DELAY_SECONDS", "0"))
    list_delay = float(os.environ.get("LIST_ITEM_DELAY_SECONDS", "0"))
    for name, value in (("LOOKUP_DELAY_SECONDS", delay), ("LIST_ITEM_DELAY_SECONDS", list_delay)):
        if not math.isfinite(value) or not 0 <= value <= 30:
            raise SystemExit(f"{name} must be finite and between 0 and 30.")
    server, _, actual_port = start_server(host, port, lookup_delay=delay, list_item_delay=list_delay)
    print(f"Listening on {host}:{actual_port}; story={STORY_KEY}; lookup delay={delay:g}s; "
          f"list item delay={list_delay:g}s", flush=True)
    try:
        server.wait_for_termination()
    except KeyboardInterrupt:
        server.stop(1).wait()


if __name__ == "__main__":
    main()
