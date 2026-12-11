# Re-check 1: run as uid 10001 (app) against the live broker. Slow-loris deadline (L1), header fields that might reach uid/argv.
import os, sys, socket, struct, array, json, time, tempfile
S = sys.argv[1]
def send(header_bytes, trickle=None):
    f = open("/etc/hostname", "rb")
    s = socket.socket(socket.AF_UNIX); s.connect(S); s.settimeout(60)
    t0 = time.monotonic()
    if trickle is None:
        s.sendmsg([struct.pack(">I", len(header_bytes)) + header_bytes], [(socket.SOL_SOCKET, socket.SCM_RIGHTS, array.array("i", [f.fileno()]))])
    else:
        s.sendmsg([struct.pack(">I", len(header_bytes)) + header_bytes[:1]], [(socket.SOL_SOCKET, socket.SCM_RIGHTS, array.array("i", [f.fileno()]))])
        try:
            for b in header_bytes[1:]:
                time.sleep(trickle); s.send(bytes([b]))
        except OSError as e:
            pass
    try:
        n = struct.unpack(">I", s.recv(4))[0]; body = s.recv(n)
    except Exception as e:
        body = repr(e).encode()
    return round(time.monotonic() - t0, 1), body[:200]
ok = {"kind": "txt", "max_pages": 5, "max_page_chars": 1000, "max_file_chars": 10000}
print("baseline", send(json.dumps(ok).encode()))
for extra in ({"uid": 0}, {"user": 0}, {"worker": "/bin/sh"}, {"argv": ["-c", "id"]}):
    print("extra", list(extra), send(json.dumps({**ok, **extra}).encode()))
for k in ("txt -c id", "../parse_worker", "pdf\u0000", ["txt"], "TXT"):
    print("kind", repr(k), send(json.dumps({**ok, "kind": k}).encode()))
print("max_pages str", send(json.dumps({**ok, "max_pages": "5 --x"}).encode()))
print("slowloris 3s/byte", send(json.dumps(ok).encode(), trickle=3.0))
