"""Sample ICMP and TCP Cast reachability for a single IPv4 TV address."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from ipaddress import IPv4Address
import json
import socket
import subprocess

DEFAULT_CAST_PORT = 8009


def cast_port_arg(value):
    """Validate the TCP port before making a connection."""
    try:
        port = int(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError("Cast port must be an integer") from exc
    if not 1 <= port <= 65535:
        raise argparse.ArgumentTypeError("Cast port must be between 1 and 65535")
    return port


def ping(host):
    try:
        result = subprocess.run(
            ["ping", "-c", "1", "-W", "1", host],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            timeout=2,
            check=False,
        )
    except subprocess.TimeoutExpired:
        return False
    except OSError:
        return None
    if result.returncode == 0:
        return True
    if result.returncode == 1:
        return False
    return None


def cast(host, port=DEFAULT_CAST_PORT):
    try:
        with socket.create_connection((host, port), timeout=1):
            return True
    except OSError:
        return False


def classify(ping_ok, cast_ok):
    if ping_ok is True and cast_ok is True:
        return "on"
    if ping_ok is True and cast_ok is False:
        return "standby"
    return "indeterminate"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tv_ipv4", type=IPv4Address)
    parser.add_argument("--cast-port", type=cast_port_arg, default=DEFAULT_CAST_PORT)
    args = parser.parse_args()
    host = str(args.tv_ipv4)
    with ThreadPoolExecutor(max_workers=2) as pool:
        ping_future = pool.submit(ping, host)
        cast_future = pool.submit(cast, host, args.cast_port)
        ping_ok, cast_ok = ping_future.result(), cast_future.result()
    print(json.dumps({
        "observation": classify(ping_ok, cast_ok),
        "ping_ok": ping_ok,
        "cast_ok": cast_ok,
    }))


if __name__ == "__main__":
    main()
