"""Expose OpenVPN's read-only status snapshot to ovpn-admin on loopback."""

import re
import sys
from pathlib import Path
from socketserver import StreamRequestHandler, ThreadingTCPServer

STATUS_FILE = Path("/opt/ovpn-admin/status/status.txt")


def normalize_index(index):
    lines = []
    for line in index.splitlines(keepends=True):
        fields = line.rstrip("\r\n").split("\t")
        if len(fields) == 6:
            match = re.search(r"(?:^|/)CN=([^/]+)", fields[-1])
            if match:
                fields[-1] = "/CN=" + match[1]
                line = "\t".join(fields) + "\n"
        lines.append(line)
    return "".join(lines)


def response(command, snapshot):
    if command.strip() == b"version":
        return b"OpenVPN Version: OpenVPN 2.5.8\nEND\n"
    if command.strip() in (b"status", b"status 1"):
        if snapshot.startswith(b"OpenVPN CLIENT LIST\n") and snapshot.rstrip().endswith(b"\nEND"):
            return snapshot.rstrip() + b"\n"
        return b"ERROR: status snapshot unavailable\n"
    return b"ERROR: unsupported command\n"


class StatusRequest(StreamRequestHandler):
    def handle(self):
        self.request.settimeout(3)
        self.wfile.write(b"\x3eINFO: type 'help' for more info\n")
        try:
            snapshot = STATUS_FILE.read_bytes() if STATUS_FILE.exists() else b""
            self.wfile.write(response(self.rfile.readline(128), snapshot))
        except (ConnectionError, TimeoutError, OSError):
            return


if __name__ == "__main__":
    if sys.argv[1:] == ["normalize-index"]:
        sys.stdout.write(normalize_index(sys.stdin.read()))
    else:
        ThreadingTCPServer.allow_reuse_address = True
        with ThreadingTCPServer(("127.0.0.1", 18891), StatusRequest) as server:
            server.serve_forever()
