# My four checkpoint observations

Write your prediction **before** running the experiment. Then use the response, state or runtime evidence to correct it. A few sentences per entry are enough; do not add a screenshot dossier.

## 1 — Meet the service

**Predict:** Which process receives `GET /items`, and what will an empty service return? The Waitress process receives GET /items (it listens on port 5000) and passes the request to Flask. An empty service should return status 200 and an empty list []. Nothing is deleted, there is just no data yet.

**Observe:** Record the status/body of the collection and missing-item requests. GET /items returned 200 and []. GET /items/99 returned 404 because no item with that ID exists. GET /health returned 200 and showed the story "library".

**Explain:** Trace the request from your client through Waitress to Flask. Where does this service's data live? My client (curl) sends the request to 127.0.0.1:5000. Waitress receives it and hands it to Flask, and Flask selects the matching route function. The data lives in a dictionary in the memory of this same process. 200 means the request succeeded, 404 means the item does not exist, and 501 means the route is not implemented yet.

## 2 — Create something valid

**Predict:** What should a valid creation return? What should a rejected creation change? A valid creation should return 201 and the created object with a generated ID. A rejected creation should return 400 and leave the collection unchanged.

**Observe:** Record one created item's ID and one rejected request. Compare the collection before and after the rejection. POST with Catan / available / strategy returned 201 with id 1, and GET /items/1 returned 200 with the same item. POST with an empty name returned 400 (invalid_name, "name must not be empty."). GET /items after the rejection still showed only Catan. POST with Content-Type text/plain returned 415. The create check passed with 45 checks.

**Explain:** What does the successful response promise? Which evidence shows that rejected input changed nothing? The 201 response promises that the item was stored with a service-generated ID, which I confirmed by reading it back with GET /items/1. The collection after the 400 response still contained only Catan, so the rejected request changed nothing. In my code validate_item runs before next_id is used and before the dictionary is changed, so a rejected request never reaches the storage step. Parsing JSON only checks that the body is a valid JSON object, while validating checks the item's fields and values. The service, not the client, generates the ID.

## 3 — Follow one item

**Predict:** What should happen to its ID during replacement? What should a second deletion return? During replacement the ID should stay the same and all three writable fields may change. A second deletion should return 404 because the item no longer exists. 

**Observe:** Record the create → read → replace → read → delete → missing sequence. Include statuses and the significant state change. POST created Catan with id 1 (201). PUT /items/1 with Carcassonne / on_loan / family returned 200 and kept id 1; GET /items/1 returned the new values. A PUT with only a name returned 400 (missing_field), and GET /items/1 afterwards still showed Carcassonne, so the item was unchanged. DELETE /items/1 returned 204, GET /items/1 then returned 404, and a second DELETE returned 404. The crud check passed with 59 checks.

**Explain:** How do the responses and stored state agree? The responses and the stored state agree: after each success the next read shows the same state, and after each rejection the item is unchanged. The ID stays the same because the ID is taken from the URL, not from the request body, so the item is still the same item. A 204 followed by a successful lookup would contradict the contract because the item would still exist. A rejected replacement leaves the old item intact because validate_item runs first and the dictionary entry is replaced only after validation succeeds.

## 4 — Move and restart it

**Predict:** What will stop/start of the same container change? Which address changes when host publication moves from 8085 to 8086? After docker stop and docker start of the same container, the address stays 127.0.0.1:8085, but the items I created will probably be gone, because they are stored in the memory of the process and the process restarts. When I recreate the container with publication 8086:5000, the caller's address changes to 127.0.0.1:8086, while the container still listens on port 5000.

**Observe:** Record the container name, published address and an item before/after stop/start. Then test the recreated container's new host address. Container name: dsa26-lab1-student, published address 127.0.0.1:8085 -> container port 5000. I created Catan (id 3) and GET /items showed it. After docker stop and docker start, GET /items returned [], so the item was gone, while the address 127.0.0.1:8085 still worked. After recreating the container with 8086:5000, the service answered at 127.0.0.1:8086 and 127.0.0.1:8085 no longer answered (connection failed).

**Explain:** Distinguish the running process's memory from the image and from the published port. State which resources you cleaned up. The image is the packaged code and runtime and does not change. The container is a running instance of the image, and its process keeps the dictionary in memory. Stopping the container ends the process, so starting it again creates a new process with an empty dictionary. The published port only maps a host address to the container's port 5000, so changing 8085 to 8086 changes how the caller reaches the service, not where the data lives. Resources cleaned up: I removed only my container dsa26-lab1-student with docker rm -f.
