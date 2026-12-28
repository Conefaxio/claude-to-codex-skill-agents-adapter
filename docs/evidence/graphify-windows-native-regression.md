# Windows native Graphify regression

Observed on Windows, Python 3.12.5, Graphify 0.9.136: the real optional Graphify test failed closed because Python's Windows platform.system() calls socket.gethostname() through platform.uname(). An audit trace confirmed the event was socket.gethostname; no network operation or subprocess was allowed.

The runner now returns the known OS name from sys.platform on win32 before installing the unchanged audit guard. This avoids querying device identity; socket.gethostname, socket.connect and subprocess.Popen remain explicitly tested as blocked operations. The native Graphify prepare/apply/rollback passed after the fix, and all 74 Windows Python tests passed (no skips). The 13 Node tests, 45 Replay Theater deterministic checks and 27 Explanatory Output Style historical-regression checks also passed. The CI now exercises real Graphify on Windows and Linux rather than Linux only.

These are local deterministic results, not native Codex trust or live hook qualification. Native runtime observations are tracked separately.
