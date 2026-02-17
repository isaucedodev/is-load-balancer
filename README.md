# Simple Load Balancer

A lightweight TCP load balancer built with Python's `asyncio`. Distributes incoming HTTP requests across multiple backend servers using round-robin routing. Includes periodic health checks that automatically remove unhealthy backends from the pool and restore them when they recover.

Built for learning purposes to understand how load balancers, async networking, and the HTTP protocol work under the hood.

Based on the [Build Your Own Load Balancer](https://codingchallenges.fyi/challenges/challenge-load-balancer/) coding challenge.

## How It Works

```
Client ──TCP──▶ Load Balancer (:8080) ──TCP──▶ Backend A (:9001)
                    │                          Backend B (:9002)
                    │                          Backend C (:9003)
                    │
                    └── Health Checker (periodic GET /health-check)
```

1. The load balancer listens on port `8080` and accepts incoming TCP connections.
2. Each request is forwarded to the next backend in round-robin order.
3. A background health checker periodically pings each backend's `/health-check` endpoint.
4. Unhealthy backends are removed from the pool. When they recover, they're added back.
5. If all backends are down, the load balancer returns `503 Service Unavailable`.

## Project Structure

```
.
├── lb.py            # Load balancer
├── backend.py       # Simple backend server
├── server9001/      # Static files for backend on port 9001
│   └── index.html
├── server9002/      # Static files for backend on port 9002
│   └── index.html
├── server9003/      # Static files for backend on port 9003
│   └── index.html
└── README.md
```

## Getting Started

### 1. Create backend content

```bash
mkdir -p server9001 server9002 server9003

echo "<h1>Hello from server 9001</h1>" > server9001/index.html
echo "<h1>Hello from server 9002</h1>" > server9002/index.html
echo "<h1>Hello from server 9003</h1>" > server9003/index.html
```

### 2. Start the backends

```bash
python backend.py 9001 &
python backend.py 9002 &
python backend.py 9003 &
```

### 3. Start the load balancer

```bash
python lb.py
```

### 4. Send requests

```bash
curl http://localhost:8080   # → server 9001
curl http://localhost:8080   # → server 9002
curl http://localhost:8080   # → server 9003
curl http://localhost:8080   # → server 9001 (wraps around)
```

## Usage

```
python lb.py [--health-check-interval SECONDS]
```

| Argument | Default | Description |
|---|---------|---|
| `--health-check-interval` | `3`     | Seconds between health checks |

## Health Checks

The load balancer sends a `GET /health-check` request to each backend at the configured interval.

- **200 response** → backend stays in (or is added back to) the pool
- **Any other response or connection failure** → backend is removed from the pool

Kill a backend to see it in action:

```bash
# Kill backend on port 9002
kill %2

# Watch the health check output:
# [HC] 127.0.0.1:9002 ✗
# [HC] 127.0.0.1:9002 removed from pool

# Restart it
python backend.py 9002 &

# [HC] 127.0.0.1:9002 ✓
# [HC] 127.0.0.1:9002 added back to pool
```

## Key Concepts

- **Round-robin** — requests are distributed evenly across backends using `itertools.cycle`
- **Async I/O** — `asyncio` handles thousands of concurrent connections on a single thread
- **TCP proxying** — the load balancer pipes raw bytes between client and backend without parsing HTTP
- **Health checks** — a background coroutine runs alongside the server via `asyncio.create_task`

## Requirements

- Python 3.10+
- [aiohttp](https://docs.aiohttp.org/)

```bash
pip install aiohttp
```