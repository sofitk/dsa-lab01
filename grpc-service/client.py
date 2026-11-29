"""Small caller: supplied lookup; students complete creation and stream loop.

Put global options BEFORE the command:
  python client.py --target 127.0.0.1:50051 --timeout 2 get 1
"""

import argparse
import json
import math
import sys

import grpc
import items_pb2
import items_pb2_grpc


def item_json(item):
    return json.dumps({"id": item.id, "name": item.name,
                       "status": item.status, "category": item.category})


def get_item(stub, args):
    item = stub.GetItemById(items_pb2.ItemIdRequest(id=args.id), timeout=args.timeout)
    print(item_json(item))


def create_item(stub, args):
    """Build and send one creation request, then print the returned item."""
    request = items_pb2.CreateItemRequest(
        name=args.name,
        status=args.status,
        category=args.category,
    )
    item = stub.CreateItem(request, timeout=args.timeout)
    print(item_json(item))


def list_items(stub, args):
    """Consume the complete item stream and print its successful completion.

    Print 'STREAM COMPLETE: N item(s)' only AFTER successful iterator completion.
    RpcError may be raised during iteration, not just when obtaining the stream.
    Let main() handle it; never print completion after an interrupted stream.
    """
    stream = stub.ListItems(items_pb2.ListItemsRequest(), timeout=args.timeout)
    count = 0
    for item in stream:
        print(item_json(item))
        count += 1
    print(f"STREAM COMPLETE: {count} item(s)")


def parser():
    result = argparse.ArgumentParser(description=__doc__)
    result.add_argument("--target", default="127.0.0.1:50051")
    result.add_argument("--timeout", type=float, default=2,
                        help="whole RPC/stream waiting budget in seconds (default 2)")
    commands = result.add_subparsers(dest="command", required=True)
    get = commands.add_parser("get", help="look up one item")
    get.add_argument("id", type=int)
    create = commands.add_parser("create", help="create one item (CP2)")
    create.add_argument("--name", required=True)
    create.add_argument("--status", required=True)
    create.add_argument("--category", required=True)
    commands.add_parser("list", help="consume the complete item stream (CP3)")
    return result


def main(argv=None):
    options = parser()
    args = options.parse_args(argv)
    if not math.isfinite(args.timeout) or args.timeout <= 0:
        options.error("--timeout must be finite and greater than zero")
    try:
        # No automatic retry of this teaching call, including creation.
        with grpc.insecure_channel(args.target, options=(("grpc.enable_retries", 0),)) as channel:
            stub = items_pb2_grpc.ItemServiceStub(channel)
            {"get": get_item, "create": create_item, "list": list_items}[args.command](stub, args)
    except NotImplementedError as exc:
        print(f"CLIENT TODO: {exc}. The server result has not been observed.", file=sys.stderr)
        return 2
    except (TypeError, ValueError) as exc:
        print(f"LOCAL MESSAGE ERROR: {exc}. No RPC result was observed.", file=sys.stderr)
        return 2
    except grpc.RpcError as exc:
        print(f"RPC {exc.code().name}: {exc.details()}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
