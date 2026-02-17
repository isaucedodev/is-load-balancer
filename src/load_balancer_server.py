import argparse
import asyncio
import itertools

import aiohttp

SERVERS = [
    ("127.0.0.1", 9001),
    ("127.0.0.1", 9002),
    ("127.0.0.1", 9003),
]
HEALTH_CHECK_URL = "/health-check"

healthy_servers = list(SERVERS)
server_cycle = itertools.cycle(SERVERS)


def rebuild_cycle():
    global server_cycle
    server_cycle = itertools.cycle(healthy_servers)


def next_server():
    if not healthy_servers:
        return None
    return next(server_cycle)


async def health_check(interval: int):
    async with aiohttp.ClientSession() as session:
        while True:
            await asyncio.sleep(interval)
            print(f"[Load Balancer][Health Check] Running health checks...")

            for host, port in SERVERS:
                url = f"http://{host}:{port}{HEALTH_CHECK_URL}"
                try:
                    async with session.get(url, timeout=aiohttp.ClientTimeout(total=5)) as response:
                        if response.status == 200:
                            print(f"[Load Balancer][Health Check] {host}:{port} is healthy ✓")
                            if (host, port) not in healthy_servers:
                                healthy_servers.append((host, port))
                                rebuild_cycle()
                                print(f"[Load Balancer][Health Check] {host}:{port} added back to pool")
                        else:
                            print(f"[Load Balancer][Health Check] {host}:{port} status is {response.status} ✗")
                            if (host, port) in healthy_servers:
                                healthy_servers.remove((host, port))
                                rebuild_cycle()
                                print(f"[Load Balancer][Health Check] {host}:{port} removed back to pool")
                except Exception:
                    print(f"[HC] {host}:{port} is unreachable ✗")
                    if (host, port) in healthy_servers:
                        healthy_servers.remove((host, port))
                        rebuild_cycle()
                        print(f"[Load Balancer][Health Check] {host}:{port} removed back to pool")


async def handle_client(reader: asyncio.StreamReader, writer: asyncio.StreamWriter):
    client_address = writer.get_extra_info("peername")

    server = next_server()
    if server is None:
        print(f"[Load Balancer] {client_address} has no healthy servers!")
        writer.write(b"HTTP/1.1 503 Service Unavailable\r\n\r\nAll servers are down.\n")
        await writer.drain()
        writer.close()
        return

    host, port = server
    print(f"[Load Balancer] New connection from {client_address} -> {host}:{port}")

    try:
        b_reader, b_writer = await asyncio.open_connection(host, port)

        await asyncio.gather(
            pipe(reader, b_writer, "Client -> Server"),
            pipe(b_reader, writer, "Server -> Client")
        )
    except Exception as e:
        print(f"[Load Balancer] Error: {e}")
    finally:
        writer.close()


async def pipe(reader: asyncio.StreamReader, writer: asyncio.StreamWriter, label: str):
    """Forward bytes from reader to writer until EOF."""
    try:
        while True:
            data = await reader.read(4096)
            if not data:
                break
            print(f"[Load Balancer] {label}: {len(data)} bytes")
            writer.write(data)
            await writer.drain()
    except ConnectionResetError:
        pass
    finally:
        writer.close()


async def main(health_check_interval: int):
    asyncio.create_task(health_check(health_check_interval))

    server = await asyncio.start_server(handle_client, "0.0.0.0", 8080)
    print(f"[Load Balancer] Listening on 0.0.0.0:8080")
    print(f"[Load Balancer] Forwarding requests to: {SERVERS}")
    print(f"[Load Balancer] Health check every {health_check_interval} seconds on {HEALTH_CHECK_URL}")
    async with server:
        await server.serve_forever()


if __name__ == '__main__':
    try:
        parser = argparse.ArgumentParser(description='Load balancer server')
        parser.add_argument(
            "--health-check-interval",
            type=int,
            default=3,
            help="Seconds between health checks (default: 3)",
        )
        args = parser.parse_args()
        asyncio.run(main(args.health_check_interval))
    except KeyboardInterrupt:
        pass
