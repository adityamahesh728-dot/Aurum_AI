"""Mac aggregate resource probe. Never persist full process arguments."""

import json, subprocess, time
from collections import Counter
from backend.app.ops.runtime import command


def sample():
    totals = Counter()
    for row in command("ps", "-axo", "rss=,command=").splitlines():
        rss, cmd = row.strip().split(None, 1)
        for label, needle in [
            ("Chrome", "Google Chrome"),
            ("Wine", "wine"),
            ("MT5", "terminal64"),
            ("Docker", "com.docker"),
            ("web", "backend.app.ops.web"),
            ("legacy", "backend.app.main"),
            ("Vite", "frontend/node_modules/.bin/vite"),
            ("workers", "scripts."),
            ("ingest", "backend.app.worker"),
        ]:
            if needle in cmd:
                totals[label] += int(rss)
                break
    vm = command("vm_stat").splitlines()
    return dict(
        at=time.time(),
        rss_kib=totals,
        swap=command("sysctl", "vm.swapusage"),
        pressure=command("memory_pressure", "-Q").splitlines()[-1],
        vm=[l for l in vm if "compressor" in l or "Swap" in l or "page size" in l],
    )


if __name__ == "__main__":
    print(json.dumps(sample()))
