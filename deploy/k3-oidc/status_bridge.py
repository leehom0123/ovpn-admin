"""Expose OpenVPN's read-only status snapshot to ovpn-admin on loopback."""

import csv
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


def status_v1(report):
    rows = list(csv.reader(report.splitlines()))
    if not rows or rows[0][:1] != ["TITLE"] or rows[-1] != ["END"]:
        raise ValueError("incomplete OpenVPN status report")
    clients = [",".join(row[1:3] + row[5:8]) for row in rows
               if row[:1] == ["CLIENT_LIST"] and len(row) >= 8]
    routes = [",".join(row[1:5]) for row in rows
              if row[:1] == ["ROUTING_TABLE"] and len(row) >= 5]
    updated = next((row[1] for row in rows if row[:1] == ["TIME"] and len(row) >= 2), "")
    return "\n".join([
        "OpenVPN CLIENT LIST", "Updated," + updated,
        "Common Name,Real Address,Bytes Received,Bytes Sent,Connected Since",
        *clients, "ROUTING TABLE", "Virtual Address,Common Name,Real Address,Last Ref",
        *routes, "GLOBAL STATS", "END", "",
    ])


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
    elif sys.argv[1:] == ["status-v1"]:
        sys.stdout.write(status_v1(sys.stdin.read()))
    else:
        ThreadingTCPServer.allow_reuse_address = True
        with ThreadingTCPServer(("127.0.0.1", 18891), StatusRequest) as server:
            server.serve_forever()
