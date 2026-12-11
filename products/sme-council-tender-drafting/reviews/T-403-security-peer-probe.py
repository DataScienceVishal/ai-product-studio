import os, sys, socket, struct, array, json, time, tempfile
S = sys.argv[1]; mode = sys.argv[2]
def conn():
    s = socket.socket(socket.AF_UNIX); s.settimeout(70); s.connect(S); return s
def reply(s):
    try:
        h = b""
        while len(h) < 4:
            c = s.recv(4 - len(h))
            if not c: return "CLOSED(no reply)"
            h += c
        n = struct.unpack(">I", h)[0]; b = b""
        while len(b) < n:
            c = s.recv(n - len(b))
            if not c: break
            b += c
        return b.decode()[:160]
    except socket.timeout:
        return "TIMEOUT"
    except OSError as e:
        return "ERR " + type(e).__name__
def upload(b):
    f = tempfile.TemporaryFile(); f.write(b); f.flush(); f.seek(0); return f
GOOD = {"kind": "txt", "max_pages": 60, "max_page_chars": 20000, "max_file_chars": 1500000}
def send(hdr_bytes, fds):
    s = conn()
    anc = [(socket.SOL_SOCKET, socket.SCM_RIGHTS, array.array("i", fds))] if fds else []
    s.sendmsg([hdr_bytes], anc); return s
def frame(o):
    b = o if isinstance(o, bytes) else json.dumps(o).encode(); return struct.pack(">I", len(b)) + b
f = upload(b"A plain sentence that is long enough to keep as text, here it is.")
if mode == "basic":
    print("uid", os.getuid(), "good:", reply(send(frame(GOOD), [f.fileno()])))
elif mode == "malformed":
    cases = {
      "n=0": struct.pack(">I", 0), "n=513": frame(b"x" * 513), "n=2^32-1": struct.pack(">I", 2**32 - 1) + b"{}",
      "notjson": frame(b"\xff\xfe{"), "extra_key": frame({**GOOD, "path": "/etc/passwd"}), "missing_key": frame({"kind": "txt"}),
      "bool": frame({**GOOD, "max_pages": True}), "float": frame({**GOOD, "max_pages": 1.0}), "huge": frame({**GOOD, "max_file_chars": 10**30}),
      "neg": frame({**GOOD, "max_pages": -1}), "kind_path": frame({**GOOD, "kind": "../../etc/passwd"}), "kind_opt": frame({**GOOD, "kind": "-c"}),
      "deep": frame(b"[" * 500), "list": frame(b"[1,2]"), "dupkey_bool": frame(b'{"kind":"txt","max_pages":60,"max_page_chars":20000,"max_file_chars":1500000,"max_pages":true}'),
      "nan": frame(b'{"kind":"txt","max_pages":NaN,"max_page_chars":20000,"max_file_chars":1500000}'),
      "short_hdr": b"\x00\x00",
    }
    for k, v in cases.items():
        print(k, "->", reply(send(v, [f.fileno()])))
    print("no_fd ->", reply(send(frame(GOOD), [])))
    print("two_fds ->", reply(send(frame(GOOD), [f.fileno(), f.fileno()])))
    many = [os.dup(f.fileno()) for _ in range(40)]
    print("forty_fds ->", reply(send(frame(GOOD), many)))
    d = os.open("/", os.O_RDONLY | os.O_DIRECTORY); print("dir_fd ->", reply(send(frame(GOOD), [d])))
    p = os.open("/etc/hostname", os.O_PATH); print("opath_fd ->", reply(send(frame(GOOD), [p])))
    r, w = os.pipe(); os.write(w, b"piped text long enough to keep as text in the parse result."); os.close(w); print("pipe_fd ->", reply(send(frame(GOOD), [r])))
    a, b = socket.socketpair(); print("socket_fd ->", reply(send(frame(GOOD), [a.fileno()])))
    # body split across writes with the fd on the first piece
    s = conn(); hb = json.dumps(GOOD).encode(); s.sendmsg([struct.pack(">I", len(hb)) + hb[:5]], [(socket.SOL_SOCKET, socket.SCM_RIGHTS, array.array("i", [f.fileno()]))]); time.sleep(0.5); s.sendall(hb[5:]); print("split_body ->", reply(s))
    # fd on a later piece only
    s = conn(); s.sendall(struct.pack(">I", len(hb))); time.sleep(0.3); s.sendmsg([hb], [(socket.SOL_SOCKET, socket.SCM_RIGHTS, array.array("i", [f.fileno()]))]); print("fd_late ->", reply(s))
    # broker fd leak check printed by root afterwards
elif mode == "silent":
    s = conn(); t = time.time(); print("silent ->", reply(s), round(time.time() - t, 1), "s")
elif mode == "loris":
    hb = json.dumps(GOOD).encode(); s = conn()
    s.sendmsg([struct.pack(">I", 512)], [(socket.SOL_SOCKET, socket.SCM_RIGHTS, array.array("i", [f.fileno()]))])
    t = time.time(); sent = 0
    try:
        for i in range(int(sys.argv[3])):
            time.sleep(4.0); s.send(b" "); sent += 1
        print("loris still connected after", round(time.time() - t), "s,", sent, "bytes")
    except OSError as e:
        print("loris dropped after", round(time.time() - t), "s", type(e).__name__)
elif mode == "flood":
    held = [conn() for _ in range(int(sys.argv[3]))]
    time.sleep(0.5)
    t = time.time(); print("17th good request ->", reply(send(frame(GOOD), [f.fileno()])), round(time.time() - t, 1), "s")
    time.sleep(6)
    print("after 6s good request ->", reply(send(frame(GOOD), [f.fileno()])))
elif mode == "hangworkers":
    socks = []
    pipes = []
    for i in range(5):
        r, w = os.pipe(); pipes.append(w)
        socks.append(send(frame(GOOD), [r])); os.close(r)
    time.sleep(1)
    t = time.time(); print("good while 4 workers hung ->", reply(send(frame(GOOD), [f.fileno()])), round(time.time() - t, 1), "s")
    t = time.time(); print("hung worker reply ->", reply(socks[0]), round(time.time() - t, 1), "s")
    print("good after ->", reply(send(frame(GOOD), [f.fileno()])))
