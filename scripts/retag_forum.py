"""Re-apply the company alias list to forum rows that are already collected.

``companies`` is written once, at collection time, so a newly added alias (GPT,
DALL-E, NotebookLM, AlphaFold, UI-TARS, ...) would only affect future rows and
history would disagree with the current rules. This rewrites the column for the
whole file with the current matcher.

Tags are only ever **added**: the stored value came from the collection run that
still had the thread title as context, which this pass cannot reconstruct, so a
merge can never drop evidence the collector had. No API call is made.
"""

from __future__ import annotations

import sys
from pathlib import Path

from project import STATE, read_rows, write_rows
from forum_common import find_companies, reddit_ai_context

FALLBACK_FIELDS = (
    "id source_type platform content_type published_at collected_at "
    "url title body text_scope companies"
).split()


def main() -> int:
    path = STATE / "Collected Data" / "forum_raw.csv"
    rows = read_rows(path)
    if not rows:
        print(f"no rows in {path}")
        return 0
    fields = list(rows[0].keys()) or FALLBACK_FIELDS

    changed = added = removed = 0
    per_platform: dict[str, int] = {}
    for row in rows:
        old = [c for c in (row.get("companies") or "").split("|") if c]
        text = ((row.get("title") or "") + " " + (row.get("body") or "")).strip()
        context = (
            reddit_ai_context(url=row.get("url") or "")
            if row.get("platform") == "reddit"
            else ""
        )
        fresh = find_companies(text, context)
        merged = old + [c for c in fresh if c not in old]
        if merged != old:
            row["companies"] = "|".join(merged)
            changed += 1
            added += len(merged) - len(old)
            platform = row.get("platform", "?")
            per_platform[platform] = per_platform.get(platform, 0) + 1
    removed = sum(1 for row in rows if not (row.get("companies") or "").strip())

    if changed:
        write_rows(path, rows, fields)
    detail = ", ".join(f"{k} {v}" for k, v in sorted(per_platform.items())) or "none"
    print(
        f"rows {len(rows)} · tagged rows changed {changed} · tags added {added} · "
        f"untagged rows {removed} · by platform: {detail}"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
