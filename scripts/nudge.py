"""Report or repair a snapshot that the scheduled run has not refreshed.

GitHub starts scheduled workflows late or drops them without leaving a failed
run, so a stale front page is usually a missing trigger rather than a broken
collector. Compare the published snapshot with the current cutoff and, with
``--dispatch``, start an ``update`` run through the GitHub CLI.

    python scripts/nudge.py
    python scripts/nudge.py --dispatch
"""

from __future__ import annotations

import argparse
import json
import shutil
import ssl
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.request import urlopen

HK = timezone(timedelta(hours=8))
SITE = "https://comm3650-aisentiweather.github.io/AI-SentiWeather/dashboard.json"
REPO = "COMM3650-AISentiWeather/AI-SentiWeather"
WORKFLOW = "observatory.yml"


def ssl_context():
    """Prefer certifi's bundle; python.org builds often lack a system one."""
    try:
        import certifi

        return ssl.create_default_context(cafile=certifi.where())
    except ImportError:
        return ssl.create_default_context()


def parse_instant(value):
    """Parse an ISO instant such as ``2026-12-01T16:00:00Z``."""
    return datetime.fromisoformat(str(value).replace("Z", "+00:00"))


def current_cutoff(now):
    """The exclusive end of the reporting day that should be published."""
    local = now.astimezone(HK)
    return local.replace(hour=0, minute=0, second=0, microsecond=0)


def read_snapshot(site=SITE, path=None):
    if path:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    with urlopen(site, timeout=30, context=ssl_context()) as response:
        return json.load(response)


def status(snapshot, now):
    """Compare a snapshot with the cutoff its latest run should have reached."""
    target = current_cutoff(now)
    cutoff = parse_instant(snapshot["cutoff"])
    updated = parse_instant(snapshot["updated"]) if snapshot.get("updated") else None
    return {
        "cutoff": cutoff,
        "target": target,
        "updated": updated,
        "behind": cutoff < target,
        "hours": max(0.0, (target - cutoff).total_seconds() / 3600),
        "through": (cutoff.astimezone(HK) - timedelta(seconds=1)).date(),
    }


def format_status(result):
    def stamp(value):
        return value.astimezone(HK).strftime("%Y-%m-%d %H:%M HKT")

    lines = [
        "Published through:  " + result["through"].isoformat(),
        "Current cutoff:     " + stamp(result["target"]),
    ]
    if result["updated"]:
        lines.append("Last completed run: " + stamp(result["updated"]))
    if result["behind"]:
        lines.append(
            "Status:             behind by %.1f h — the daily run has not published yet"
            % result["hours"]
        )
    else:
        lines.append("Status:             up to date")
    return "\n".join(lines)


def find_gh():
    found = shutil.which("gh")
    if found:
        return found
    local = Path.home() / ".local" / "bin" / "gh"
    return str(local) if local.exists() else None


def dispatch(repo=REPO):
    gh = find_gh()
    if not gh:
        raise SystemExit(
            "The GitHub CLI (gh) is not installed; use Actions → Run workflow instead."
        )
    subprocess.run(
        [gh, "workflow", "run", WORKFLOW, "--repo", repo, "-f", "operation=update"],
        check=True,
    )


def main(argv=None):
    parser = argparse.ArgumentParser(description="Check whether the snapshot is current.")
    parser.add_argument(
        "--snapshot",
        type=Path,
        help="read a local dashboard.json instead of the published site",
    )
    parser.add_argument("--site", default=SITE)
    parser.add_argument("--repo", default=REPO)
    parser.add_argument("--now", help="ISO instant to evaluate against, for testing")
    parser.add_argument(
        "--dispatch",
        action="store_true",
        help="start an update run if the snapshot is behind",
    )
    args = parser.parse_args(argv)

    now = parse_instant(args.now) if args.now else datetime.now(timezone.utc)
    try:
        snapshot = read_snapshot(args.site, args.snapshot)
        result = status(snapshot, now)
    except (OSError, ValueError, KeyError) as error:
        print("Could not read the snapshot: %s" % error, file=sys.stderr)
        return 2

    print(format_status(result))
    if result["behind"] and args.dispatch:
        dispatch(args.repo)
        print("Started an update run. Watch it under Actions → AI Sentiweather.")
        return 0
    return 1 if result["behind"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
