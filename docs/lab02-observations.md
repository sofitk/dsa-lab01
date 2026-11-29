# My four Lab 2 checkpoint observations

Keep your Lab 1 story and observations. Write each **prediction before** the experiment, then use evidence to check it. A few sentences per entry are enough; no screenshot dossier is required.

## 1 — Follow the contract

**Predict:** I expected `get 0` to return `INVALID_ARGUMENT` because IDs must be positive, and an absent positive ID to return `NOT_FOUND`.

**Observe:** The local target was `127.0.0.1:50051`. `get 0` returned `RPC INVALID_ARGUMENT`; `get 1` on a fresh server returned `RPC NOT_FOUND`. I ran `generate.py`, which produced `items_pb2.py` and `items_pb2_grpc.py`. The starter check passed for the `library` story.

**Explain:** The `.proto` contract defines messages and RPC methods. The generator creates Python message classes and the client stub/server registration code. The client sends a call through the stub and channel; the handwritten `ItemService` handler applies the ID rules and reads from `ItemStore`. Generated code connects the contract to the program, but it does not decide the business result.

## 2 — Create and read back

**Predict:** An empty string can be represented in a proto3 message, but the service should reject it and must not create an item or consume an ID.

**Observe:** I created Catan with status `available` and category `strategy`; the server returned ID `1`, and `get 1` returned the same fields. A creation with a blank name returned `RPC INVALID_ARGUMENT`. The `create` check passed for `library`.

**Explain:** The protobuf message can carry an empty string, while the application contract says the trimmed name must be nonempty. The server validates before calling `store.create()`, so rejected input does not reach ID allocation or storage. A successful response contains the generated ID and fields that can be read back.

## 3 — Receive a sequence

**Predict:** An empty listing should return zero messages and still complete successfully. Receiving an item alone should not count as a completed listing; the client must consume the stream to its normal end.

**Observe:** After restarting the local server, `list` printed `STREAM COMPLETE: 0 item(s)`. I then created Catan, Carcassonne and Chess; `list` printed three items in ID order and `STREAM COMPLETE: 3 item(s)`. The `complete` check passed.

**Explain:** `ItemStore.snapshot()` captures sorted copies once. The handler yields those copies, so a later creation belongs to a later listing, not the current snapshot. The client prints the completion marker only after iteration ends normally. If an RPC error occurs during iteration, the error handler reports it and no success marker is printed.

## 4 — Bound and locate the call

**Predict:** I expected host port `50052` to forward to container port `50051`. A short deadline should stop the client from waiting for a three-second lookup; a longer deadline should allow the read to finish.

**Observe:** Container `dsa26-lab2-student` published `50051/tcp` at `127.0.0.1:50052`. `docker exec ... id` showed `uid=1000(appuser)`. The `complete` check passed through the published port. After stopping and restarting the container, `get 0` returned `INVALID_ARGUMENT` and the earlier item ID returned `NOT_FOUND`. With `LOOKUP_DELAY_SECONDS=3`, I created Mint as ID `1`; `get 1 --timeout 0.2` returned `RPC DEADLINE_EXCEEDED`, while `get 1 --timeout 5` returned Mint. When the listener was unavailable, the two-second call returned `RPC DEADLINE_EXCEEDED`. I stopped and removed only my Lab 2 container; I kept the image.

**Explain:** Docker forwarded the host address on port `50052` to the server listening on container port `50051`. Restarting created a new process with empty memory, although the same container identity and port mapping were used. A deadline limits how long the client waits; it does not prove rollback. This experiment was a read, and the longer timeout returned the stored item. The REST and gRPC services also keep independent in-memory stores.
