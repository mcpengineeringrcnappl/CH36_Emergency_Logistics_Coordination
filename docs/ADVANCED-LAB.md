##### Executable two-agent handoff {#advanced-lab-36}

The pinned base example models a handoff decision. This edition's extension executes two distinct MCP worker processes under a LangGraph coordinator. Obtain the [edition lab pack](#edition-lab-pack) and apply its Chapter 36 files to the matching base checkout first; the older pinned commit does not contain these additions.

**Read:** `backend/coordination_lab.py`, `backend/test_coordination_lab.py`, and `compose.lab.yaml`. The allocator exposes only `allocate`; the reviewer exposes only `review`. They are deterministic role agents, not autonomous LLM planners. The fixed training workspace is a synthetic identity boundary, not production authentication.

**Trace:** LangGraph allocator node → official MCP client → allocator subprocess → typed `Handoff` → reviewer node → separate MCP client/subprocess → typed `Receipt`. Request identity and expiry bind the handoff. Confirmation is a synthetic input; no real resource is dispatched.

```sh
docker compose build backend
docker compose -f compose.lab.yaml run --rm lab
docker compose -f compose.lab.yaml run --rm lab \
  python /project/backend/coordination_lab.py --deny
docker compose -f compose.lab.yaml run --rm lab python -m pytest -q \
  -p no:cacheprovider -o asyncio_default_fixture_loop_scope=function \
  /project/backend/test_coordination_lab.py
```

**Expected evidence:** The ordinary run returns `allowed: true`, matching request identifiers, different worker process identifiers, and `actual_dispatch: false`. `--deny` returns `allowed: false`. Five tests check successful exchange, missing confirmation, request mismatch, expiry, and an elapsed coordinator deadline; all five passed during this edition's extension verification.

**Change and explain:** Add a receipt assertion for the original request identifier while retaining the mismatch test. Explain why role labels or a descriptive timeout field would not prove this exchange. A timeout aborts coordination rather than manufacturing a receipt; the SDK owns subprocess context cleanup.

**Done when:** You can identify both independently executing roles, reproduce the five checks, and name the remaining requirements: durable workflow state, authenticated workloads, replay protection, and recovery after host restart. A boolean confirmation is not an authenticated supervisor approval.