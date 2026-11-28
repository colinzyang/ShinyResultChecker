"""Concurrent-session load test for the Interview Result Checker.

Drives N simulated browser sessions that speak the real Shiny websocket
protocol: connect -> init -> type an ID -> click Check -> wait for the result
modal. Reports click-to-modal latency percentiles, total wall time, and the
server's per-session memory cost.

Requires the dev dependency `websockets` (see requirements-dev.txt) and a
running app:

    .venv/bin/shiny run app.py

Then, with the server's PID (lsof -ti tcp:8000 -sTCP:LISTEN):

    .venv/bin/python scripts/loadtest.py --n 100 --pid <PID>

Measured on a 2023 dev machine (single worker): 1000 concurrent sessions are
all answered within ~0.5 s, at ~90 KB of server RAM per session.
"""

import argparse
import asyncio
import json
import statistics
import subprocess
import time

import websockets


def rss_mb(pid: int) -> float | None:
    """Server process RSS in MB, or None if the PID is unknown."""
    out = subprocess.run(
        ["ps", "-o", "rss=", "-p", str(pid)], capture_output=True, text=True
    ).stdout.strip()
    return int(out) / 1024 if out else None


async def session_task(url: str, student_id: str, rtts: list, hold: asyncio.Event) -> None:
    """One simulated visitor: open, look up, then park with the modal open."""
    async with websockets.connect(url, max_queue=64) as ws:
        # 1. Server greets with its config message.
        await asyncio.wait_for(ws.recv(), 10)

        # 2. Init handshake. checkButton is deliberately omitted so it starts
        #    as None -- like the real client, the reactive event must not
        #    fire on connect.
        await ws.send(json.dumps({"method": "init", "data": {"idInput": ""}}))
        while True:
            if json.loads(await asyncio.wait_for(ws.recv(), 10)).get("busy") == "idle":
                break

        # 3. Type the ID, click Check, and time until the modal arrives.
        t0 = time.perf_counter()
        await ws.send(json.dumps({"method": "update", "data": {"idInput": student_id}}))
        await ws.send(json.dumps({"method": "update", "data": {"checkButton": 1}}))
        while True:
            msg = await asyncio.wait_for(ws.recv(), 20)
            if "modal" in msg:
                rtts.append(time.perf_counter() - t0)
                break

        # 4. Park the session (a student reading their result modal).
        await hold.wait()


async def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", default="ws://127.0.0.1:8000/websocket/")
    parser.add_argument("--n", type=int, default=100, help="number of concurrent sessions")
    parser.add_argument("--pid", type=int, default=0, help="server PID, for RSS reporting")
    parser.add_argument("--id", default="DEMO001", help="Student ID to look up")
    args = parser.parse_args()

    hold = asyncio.Event()
    rtts: list[float] = []
    base_rss = rss_mb(args.pid)

    t0 = time.perf_counter()
    tasks = [
        asyncio.create_task(session_task(args.url, args.id, rtts, hold))
        for _ in range(args.n)
    ]
    while len(rtts) < args.n:
        await asyncio.sleep(0.05)
    wall = time.perf_counter() - t0

    # All N sessions are now live with their modal shown: sample server RSS.
    await asyncio.sleep(1.5)
    peak_rss = rss_mb(args.pid)

    rtts.sort()
    p50 = statistics.median(rtts)
    p95 = rtts[max(0, int(len(rtts) * 0.95) - 1)]
    print(
        f"N={args.n}  wall={wall:.2f}s  "
        f"RTT p50={p50*1000:.1f}ms p95={p95*1000:.1f}ms max={rtts[-1]*1000:.1f}ms"
    )
    if base_rss and peak_rss:
        print(
            f"server RSS: {base_rss:.1f}MB -> {peak_rss:.1f}MB  "
            f"({(peak_rss - base_rss) * 1024 / args.n:.0f} KB per session)"
        )

    hold.set()
    await asyncio.gather(*tasks, return_exceptions=True)


if __name__ == "__main__":
    asyncio.run(main())
