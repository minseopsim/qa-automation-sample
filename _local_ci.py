"""CI 와 같은 순서로 로컬 확인: ruff -> pytest(+커버리지) -> 예제 실행. 결과: _local_ci.txt
사용: .venv\\Scripts\\python _local_ci.py
"""
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PY = sys.executable
env = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUTF8="1")
out = open(os.path.join(HERE, "_local_ci.txt"), "w", encoding="utf-8")
for title, cmd in [
    ("ruff", [PY, "-m", "ruff", "check", "."]),
    ("pytest", [PY, "-m", "pytest", "--cov", "--cov-report=term-missing", "-p", "no:cacheprovider"]),
    ("sample", [PY, "-m", "perfkit.cli", "examples/sample.log", "--out", "out"]),
]:
    r = subprocess.run(cmd, cwd=HERE, capture_output=True, text=True, encoding="utf-8", errors="replace", env=env)
    out.write(f"=== {title} rc={r.returncode} ===\n{r.stdout}{r.stderr}\n")
    out.flush()
out.close()
