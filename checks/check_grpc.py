"""Bounded checks for your own isolated Lab 2 service; not a reset operation.

From grpc-service:
  python ../checks/check_grpc.py --stage starter --story greenhouse
The create and complete stages leave their own items: no Delete RPC exists.
Use a fresh starter for starter stage, and restart between experiments if needed.
"""

import argparse
from pathlib import Path
import sys
import uuid

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "grpc-service"))
import grpc
import items_pb2 as pb
import items_pb2_grpc as rpc
from stories import STORIES


def require(condition, explanation):
    if not condition:
        raise AssertionError(explanation)


def expect_error(call, code, description):
    try:
        call()
    except grpc.RpcError as exc:
        require(exc.code() == code, f"{description}: expected {code.name}, got {exc.code().name}")
        print(f"PASS {description}: {code.name}")
    else:
        raise AssertionError(f"{description}: expected {code.name}, but the call succeeded")


def run(stub, stage, story):
    profile = STORIES[story]
    status = profile["statuses"][0]
    marker = "lab2-check-" + uuid.uuid4().hex[:8]
    expect_error(lambda: stub.GetItemById(pb.ItemIdRequest(id=0), timeout=2),
                 grpc.StatusCode.INVALID_ARGUMENT, "non-positive ID")
    expect_error(lambda: stub.GetItemById(pb.ItemIdRequest(id=-1), timeout=2),
                 grpc.StatusCode.INVALID_ARGUMENT, "negative ID")
    if stage == "starter":
        expect_error(lambda: stub.GetItemById(pb.ItemIdRequest(id=1), timeout=2),
                     grpc.StatusCode.NOT_FOUND, "fresh starter has no item 1")
        expect_error(lambda: stub.CreateItem(pb.CreateItemRequest(**profile["sample"]), timeout=2),
                     grpc.StatusCode.UNIMPLEMENTED, "creation is expected student work")
        expect_error(lambda: list(stub.ListItems(pb.ListItemsRequest(), timeout=2)),
                     grpc.StatusCode.UNIMPLEMENTED, "stream is expected student work")
        return

    first = stub.CreateItem(pb.CreateItemRequest(name="  " + marker + "  ",
                            status=" " + status + " ", category=" lab "), timeout=2)
    require(first.id > 0, "creation must generate a positive ID")
    require((first.name, first.status, first.category) == (marker, status, "lab"),
            "creation must trim all writable strings")
    require(stub.GetItemById(pb.ItemIdRequest(id=first.id), timeout=2) == first,
            "read-back must equal the created item")
    print("PASS creation, generated ID, trimming and read-back")

    invalid = [
        {},
        {"name": "", "status": status, "category": "lab"},
        {"name": "   ", "status": status, "category": "lab"},
        {"name": marker, "status": status, "category": ""},
        {"name": marker, "status": status, "category": " \t "},
        {"name": marker, "status": "", "category": "lab"},
        {"name": marker, "status": "not-a-story-status", "category": "lab"},
    ]
    for index, fields in enumerate(invalid, 1):
        expect_error(lambda fields=fields: stub.CreateItem(pb.CreateItemRequest(**fields), timeout=2),
                     grpc.StatusCode.INVALID_ARGUMENT, f"rejected creation {index}")
        require(stub.GetItemById(pb.ItemIdRequest(id=first.id), timeout=2) == first,
                "rejection must preserve the existing item")
    second = stub.CreateItem(pb.CreateItemRequest(name=marker + "-second", status=status,
                             category="lab"), timeout=2)
    require(second.id == first.id + 1,
            "rejected creations must not consume IDs (run these checks without other writers)")
    print("PASS rejection preserves item and ID counter")

    # These failures happen before sending; they are not server status codes.
    for fields in ({"id": 42}, {"name": 42}):
        try:
            pb.CreateItemRequest(**fields)
        except (TypeError, ValueError):
            pass
        else:
            raise AssertionError("message construction unexpectedly accepted an invalid field/type")
    print("PASS local message-construction errors distinguished from RPC results")

    if stage == "complete":
        messages = list(stub.ListItems(pb.ListItemsRequest(), timeout=2))
        ids = [item.id for item in messages]
        require(ids == sorted(set(ids)), "stream must contain unique IDs in ascending order")
        received = {item.id: item for item in messages}
        require(received.get(first.id) == first and received.get(second.id) == second,
                "complete stream must include this stage's creations")
        print(f"PASS complete ordered stream: {len(messages)} item(s)")
    print(f"Created items {first.id} and {second.id}; checks leave them in this process.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stage", required=True, choices=("starter", "create", "complete"))
    parser.add_argument("--target", default="127.0.0.1:50051")
    parser.add_argument("--story", default="greenhouse", choices=tuple(STORIES))
    args = parser.parse_args()
    try:
        with grpc.insecure_channel(args.target, options=(("grpc.enable_retries", 0),)) as channel:
            run(rpc.ItemServiceStub(channel), args.stage, args.story)
    except (AssertionError, grpc.RpcError) as exc:
        if isinstance(exc, grpc.RpcError):
            print(f"FAIL RPC {exc.code().name}: {exc.details()}", file=sys.stderr)
        else:
            print(f"FAIL {exc}", file=sys.stderr)
        return 1
    print(f"PASS {args.stage} stage ({args.story})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
