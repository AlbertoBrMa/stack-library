"""Ejecuta los bloques ```python de cada capítulo y comprueba las salidas anotadas con '# =>'."""
import io
import re
import subprocess
import sys
from pathlib import Path

PY = sys.argv[1]
files = sys.argv[2:]

LINE = re.compile(r"^(\s*)print\((.*)\)\s+# => (.*)$")

HARNESS = '''
import io as __io, contextlib as __cl
__fails = []
def __chk(n, exp, fn):
    buf = __io.StringIO()
    with __cl.redirect_stdout(buf):
        fn()
    got = buf.getvalue().rstrip("\\n")
    if got != exp:
        __fails.append((n, exp, got))
'''

for f in files:
    text = Path(f).read_text()
    blocks = re.findall(r"^```python\n(.*?)^```", text, re.S | re.M)
    out = [HARNESS]
    for bi, b in enumerate(blocks):
        out.append(f"# ---- bloque {bi}")
        for ln in b.splitlines():
            m = LINE.match(ln)
            if m:
                ind, args, exp = m.groups()
                out.append(f"{ind}__chk({bi}, {exp!r}, lambda: print({args}))")
            else:
                out.append(ln)
    out.append("for f in __fails: print('MISMATCH bloque', f[0], '| esperado:', repr(f[1]), '| obtenido:', repr(f[2]))")
    src = "\n".join(out)
    tmp = Path("/tmp/chk_run.py")
    tmp.write_text(src)
    r = subprocess.run([PY, "-I", str(tmp)], capture_output=True, text=True, timeout=300, cwd="/tmp")
    mism = [l for l in r.stdout.splitlines() if l.startswith("MISMATCH")]
    status = "OK" if r.returncode == 0 and not mism else "FALLO"
    print(f"== {Path(f).name}: {len(blocks)} bloques -> {status}")
    for l in mism:
        print("  ", l)
    if r.returncode != 0:
        print("  STDERR:", r.stderr[-1500:])
