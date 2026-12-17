"""Each method gets a fresh interpreter and cold Travel cache."""

import subprocess
import sys
from datetime import UTC, datetime

from tests.measure import log

if __name__ == "__main__":
    for n in (1000, 100, 500):
        for repeat in range(3 if n == 1000 else 1):
            for method, limit in [("priority", 0), ("solver", 1), ("solver", 0.25)]:
                log(
                    at=datetime.now(UTC).isoformat(),
                    repeat=repeat,
                    n=n,
                    method=method,
                    limit=limit,
                )
                subprocess.run(
                    [
                        sys.executable,
                        "-c",
                        f"from tests.measure import measure,delhi;measure(delhi(),{n},17,True,('{method}',),{limit},dynamic=False)",
                    ],
                    check=True,
                )
