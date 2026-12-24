"""Exit with a clear message when another program already uses the API port."""

import socket
import sys


def in_use(port: int) -> bool:
    for host in ("127.0.0.1", "::1"):  # a server on either one would answer for "localhost"
        family = socket.AF_INET6 if ":" in host else socket.AF_INET
        with socket.socket(family, socket.SOCK_STREAM) as s:
            s.settimeout(1)
            if s.connect_ex((host, port)) == 0:
                return True
    return False


if __name__ == "__main__":
    wanted = int(sys.argv[1])
    if in_use(wanted):
        free = next((p for p in range(wanted + 1, wanted + 500) if not in_use(p)), None)
        hint = f" Try: make start PORT={free}" if free else ""
        sys.exit(f"Port {wanted} is already in use.{hint}")
