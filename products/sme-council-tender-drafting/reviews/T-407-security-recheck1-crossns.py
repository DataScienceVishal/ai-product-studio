# T-407 re-check 1: compromised app (10001, unfiltered) makes a user namespace; compromised broker (filtered) tries to write its maps.
import ctypes, os, sys
sys.path.insert(0, sys.argv[1]); target = int(sys.argv[2])
from app.tender import parse_broker as pb
pb.clear_ambient_capabilities(); assert pb.install_seccomp(10002, 10002)
for f, m in (("gid_map", "0 0 1\n"), ("uid_map", "0 10001 1\n")):
    try:
        fd = os.open(f"/proc/{target}/{f}", os.O_WRONLY); os.write(fd, m.encode()); os.close(fd); print("broker WROTE", f, repr(m))
    except OSError as e: print("broker", f, e)
