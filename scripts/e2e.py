#!/usr/bin/env python3
"""End-to-end check of the Elegance shop: browse, bag, checkout, events.

It walks the same path a customer does, through the service APIs the
storefront calls, and then proves the asynchronous half worked: the
order.placed event reached catalog (stock went down) and cart (bag closed).

Usage:
    make e2e                    # against the kind cluster (opens port-forwards)
    E2E_LOCAL=1 python3 scripts/e2e.py   # against services already on localhost

Standard library only, so it runs anywhere Python 3.10+ does.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import time
import urllib.error
import urllib.request
import uuid
from contextlib import contextmanager

NAMESPACE = os.environ.get("E2E_NAMESPACE", "elegance")
# service -> local port when port-forwarding (cluster Service port is 80)
FORWARDS = {"web": 18180, "catalog": 18182, "cart": 18183, "orders": 18184}
LOCAL = {  # matches docs/local-dev.md when E2E_LOCAL=1
    "web": os.environ.get("WEB_URL", "http://127.0.0.1:3000"),
    "catalog": os.environ.get("CATALOG_URL", "http://127.0.0.1:8202"),
    "cart": os.environ.get("CART_URL", "http://127.0.0.1:8203"),
    "orders": os.environ.get("ORDERS_URL", "http://127.0.0.1:8204"),
}


class Fail(Exception):
    pass


def call(method: str, url: str, body: dict | None = None, headers: dict | None = None) -> tuple[int, object]:
    if not url.startswith(("http://", "https://")):
        raise Fail(f"refusing non-HTTP URL {url}")
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, method=method)  # noqa: S310 (scheme checked above)
    req.add_header("content-type", "application/json")
    for k, v in (headers or {}).items():
        req.add_header(k, v)
    try:
        with urllib.request.urlopen(req, timeout=10) as r:  # noqa: S310
            raw = r.read().decode()
            status = r.status
    except urllib.error.HTTPError as e:
        raw, status = e.read().decode(), e.code
    try:
        return status, json.loads(raw)
    except json.JSONDecodeError:
        return status, raw


def expect(cond: bool, message: str) -> None:
    if not cond:
        raise Fail(message)
    print(f"  ok  {message}")


def wait_for(check, what: str, timeout_s: float = 15.0) -> None:
    deadline = time.monotonic() + timeout_s
    while time.monotonic() < deadline:
        if check():
            print(f"  ok  {what}")
            return
        time.sleep(0.5)
    raise Fail(f"timed out waiting for: {what}")


@contextmanager
def port_forwards():
    procs = []
    try:
        for svc, port in FORWARDS.items():
            cmd = ["kubectl", "-n", NAMESPACE, "port-forward", f"svc/{svc}", f"{port}:80"]
            # Fixed arguments and no shell; kubectl comes from PATH, as in the Makefile.
            procs.append(subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL))  # noqa: S603
        urls = {svc: f"http://127.0.0.1:{port}" for svc, port in FORWARDS.items()}
        for svc, url in urls.items():
            wait_for(lambda u=url: _up(u), f"port-forward to {svc}", timeout_s=20)
        yield urls
    finally:
        for p in procs:
            p.terminate()


def _up(url: str) -> bool:
    try:
        return call("GET", f"{url}/healthz")[0] == 200
    except OSError:
        return False


def run(u: dict[str, str]) -> None:
    print("1. Storefront")
    status, page = call("GET", f"{u['web']}/")
    expect(status == 200 and "Elegance" in str(page), "home page renders")

    print("2. Browse the catalog")
    status, listing = call("GET", f"{u['catalog']}/api/catalog/products?in_stock_only=true&sort=price_asc")
    expect(status == 200 and len(listing) > 0, f"{len(listing)} pieces in stock")
    product = next(p for p in listing if p["price_kes"] >= 3000)
    status, detail = call("GET", f"{u['catalog']}/api/catalog/products/{product['slug']}")
    size = next(s for s, units in detail["stock"].items() if units >= 2)
    units_before = detail["stock"][size]
    expect(status == 200, f"{detail['name']} ({size}) has {units_before} left")

    print("3. Fill the bag")
    status, cart = call("POST", f"{u['cart']}/api/cart")
    expect(status == 201, "new bag created")
    line = {"slug": product["slug"], "size": size, "qty": 2}
    status, cart = call("POST", f"{u['cart']}/api/cart/{cart['id']}/items", line)
    expect(status == 200 and cart["item_count"] == 2, f"bag holds 2 items, total {cart['total_display']}")
    expected_delivery = 0 if cart["subtotal_kes"] >= cart["free_delivery_from_kes"] else 350
    expect(cart["delivery_kes"] == expected_delivery, f"delivery fee is KSh {expected_delivery}")

    print("4. Check out (mock payment)")
    key = f"e2e-{uuid.uuid4()}"
    checkout = {
        "cart_id": cart["id"],
        "name": "Akinyi Otieno",
        "email": "akinyi@example.com",
        "phone": "0712345678",
        "address": "Ngong Road 21",
        "city": "Nairobi",
    }
    status, order = call("POST", f"{u['orders']}/api/orders", checkout, {"idempotency-key": key})
    if status in (402, 503):
        raise Fail(f"payment was declined or timed out ({status}); are the payment dials set to fail? {order}")
    expect(status == 201 and order["status"] == "PAID", f"order {order['ref']} is PAID for {order['total_display']}")
    expect(order["total_kes"] == cart["total_kes"], "order total matches the bag")
    expect("akinyi@example.com" not in json.dumps(order), "order view does not expose the email address")

    status, again = call("POST", f"{u['orders']}/api/orders", checkout, {"idempotency-key": key})
    expect(status == 200 and again["id"] == order["id"], "a retry with the same idempotency key returns the same order")

    print("5. Events delivered by orders-worker")
    product_url = f"{u['catalog']}/api/catalog/products/{product['slug']}"
    wait_for(lambda: call("GET", product_url)[1]["stock"][size] == units_before - 2, "catalog stock went down by 2")
    wait_for(lambda: call("GET", f"{u['cart']}/api/cart/{cart['id']}")[1]["checked_out"], "the bag is closed")

    status, _ = call("POST", f"{u['orders']}/api/orders", checkout, {"idempotency-key": f"e2e-{uuid.uuid4()}"})
    expect(status == 409, "the same bag cannot be checked out twice")


def main() -> int:
    try:
        if os.environ.get("E2E_LOCAL") == "1":
            run(LOCAL)
        else:
            with port_forwards() as urls:
                run(urls)
    except (Fail, KeyError, TypeError, StopIteration, OSError) as e:
        print(f"FAIL {type(e).__name__}: {e}", file=sys.stderr)
        return 1
    print("PASS the shop works end to end")
    return 0


if __name__ == "__main__":
    sys.exit(main())
