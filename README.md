# AI Sentiweather

AI Sentiweather is a COMM3650 project by Kelly and Fufu (Max). It explores how selected news outlets and online communities discuss five AI companies over time.

**[Visit AI Sentiweather](https://comm3650-aisentiweather.github.io/AI-SentiWeather/)**

## Explore the data

The project follows OpenAI, Anthropic, Google DeepMind, DeepSeek and ByteDance Seed across The New York Times, The Guardian, BBC, Hacker News, Reddit and Bluesky. BBC discovery combines Media Cloud and official RSS feeds. Forum data is sampled; it does not represent every post or every user on a platform.

On the homepage, explore the sentiment timeline and recent sentiment. Select **Get Started** to choose a time period and either one platform with up to three companies or one company with up to three platforms. The report shows volume, sentiment, sentiment over time, frequent words and selected examples. Report sections can be hidden, and the available export controls provide PDF, PNG and CSV output.

The project aims to collect data from **1 October 2026**, in Hong Kong time (UTC+8). The date picker uses the verified coverage shared by the selected sources. A source's available dates may be shorter when collection is incomplete; BBC date-only records are included after their day is complete. Each update covers the previous day through **23:59 HKT**; the daily workflow is scheduled for **00:05 HKT**. Publication follows after collection completes and may be delayed.

## How to interpret the results

- Each item can be associated with more than one company. Search matches and keyword rules identify mentions; a mention alone does not necessarily mean an article is mainly about that company. Search terms can have ambiguous meanings and search services may omit or delay results.
- Sentiment uses VADER's English-language compound score, from −1 to +1. Scores of at least 0.05 are positive, at most −0.05 are negative, and the rest are neutral. Media sentiment uses headlines; forum sentiment uses available titles and text. Items with insufficient English text can count toward volume without receiving a sentiment score.
- Content is weighted equally. Selected examples are extreme scores within the available sample, not representative quotes from an entire platform. VADER may misread context, sarcasm, mixed languages and financial language, and it does not measure whether a statement is true.
- Searches, sampling, source availability, rate limits and differing text lengths affect comparisons. The dashboard describes the collected sample, not a complete or representative measure of public opinion.

## For maintainers

### How the daily update works

GitHub Actions schedules `.github/workflows/observatory.yml` on the default branch for 00:05 Hong Kong time, with backup triggers at 00:17 and 00:37 and catch-up attempts at 06:05, 12:05 and 18:05. The UTC cron times are 16:05, 16:17, 16:37 (previous UTC date) and 22:05, 04:05, 10:05. A push to `main` also checks freshness, so any commit is another chance to catch up. A scheduled run checks the latest committed public snapshot and skips collection when all six sources have successfully reached the current cutoff; otherwise it collects, saves private checkpoints, builds `docs/`, and publishes. Manual operations always run. Neither maintainer's computer needs to be on. GitHub can delay or drop any scheduled trigger, and APIs, credentials, quotas, GitHub Actions availability and repository permissions can still cause a run to fail. GitHub can disable scheduled workflows in an inactive public repository; check the Actions page regularly.

The cutoff is the most recent midnight HKT at the start of a run, exclusive, so it includes the whole preceding day through 23:59:59 and excludes the new day. A manual run during the day also uses that morning's midnight cutoff. The homepage countdown indicates the next scheduled start, not a guaranteed completion time. The source status and verified dates in the published data reflect the last run; investigate any `partial` or failed source in the Actions logs.

A successful query advances its checkpoint; an unsuccessful query retains the previous checkpoint for a later retry. Media queries revisit recent dates to catch delayed indexing. Historical coverage has separate checkpoints. A partial collection is saved and may publish existing verified data; the workflow then reports failure so the issue is visible. Inspect the relevant logs before retrying.

### Configuration

Configure these under the public repository's **Settings → Secrets and variables → Actions**:

| Type | Name | Purpose |
| --- | --- | --- |
| Secret | `NYT_API_KEY` | New York Times Article Search |
| Secret | `GUARDIAN_API_KEY` | Guardian Open Platform |
| Secret | `MEDIACLOUD_API_KEY` | Media Cloud Search for BBC |
| Secret | `DATA_REPO_TOKEN` | Access to the private data repository, with Contents read/write |
| Variable | `DATA_REPO` | Private data repository in `owner/repository` form |

The private data repository must have a `main` branch. Keep each source's articles, query matches, collection logs, state and coverage-start files together. Forum records and run logs are stored in `Collected Data/`; `latest.json` records the last run's cutoff and statuses. Do not put API keys, raw private data or the private repository token in the public repository. Check token expiry and API quotas when troubleshooting.

GitHub Pages serves `docs/` from the public repository's `main` branch. A site build copies `site/`, generates Plotly's JavaScript bundle and writes `dashboard.json`; the dashboard, article titles, short excerpts and links are public.

### Keywords and company aliases

A mention is recognised in two places, and the two lists are deliberately different.

- **Media queries** (`scripts/keywords.json`): each term is one search per outlet, sent to the NYT, Guardian and Media Cloud APIs. This decides what the newsrooms are asked for.
- **Forum matching** (`scripts/forum_common.py`): regular expressions applied to every collected post. This decides which company a post is filed under.

| Company | Media query terms | Forum aliases |
| --- | --- | --- |
| OpenAI | `openai`, `chatgpt`, `gpt`, `sora`, `sam altman`, `dalle`, `dall-e` | `openai`, `chatgpt`, GPT with an optional version (`GPT`, `GPT-4`, `GPT-4o`, `GPT5`), `DALL·E` / `DALLE`; **Sora** requires AI context |
| Anthropic | `anthropic`, `claude`, `dario amodei`, `sonnet`, `opus`, `haiku` | `anthropic`; **Claude** requires AI context |
| Google DeepMind | `deepmind`, `gemini`, `gemma`, `notebooklm`, `alphafold`, `demis hassabis` | `deepmind`, `NotebookLM`, `AlphaFold`, `Gemma`; **Gemini**, **Veo**, **Imagen** require AI context |
| DeepSeek | `deepseek`, `deepseek-r1`, `deepseek-v3`, `deepseek-v4`, `liang wenfeng`, `深度求索`, `梁文鋒`, `deepseek harness` | `deepseek`, `深度求索` |
| ByteDance Seed | `bytedance seed`, `doubao`, `seedance`, `seedream`, `seeddream`, `ui-tars`, `豆包`, `即夢`, `即梦` | `bytedance seed`, `Seedance`, `Seedream`, `Seed Dream`, `Doubao`, `豆包`, `UI-TARS`, `即梦`; bare *ByteDance* counts only next to `seed` |

**AI context** means the same post also carries an AI word (AI, LLM, model, benchmark, …) or a version number attached to the alias (`Gemini 3`, `Claude 4.5`). Without that rule, astrology columns, the Opus audio codec and people named Claude would be filed as AI coverage.

Media tagging applies the same idea at build time: when a company's only evidence is a term that is also an ordinary word outside AI coverage (`gemini`, `gemma`, `sora`, `opus`, `sonnet`, `haiku`), the headline and lede must also carry AI vocabulary, otherwise the tag is dropped. The lede is used because live blogs and long features mention AI somewhere in the body regardless of their subject. That removes the Gemini crypto exchange, horoscope columns, football live blogs and "sonnet"/"opus" arts coverage that a full-text search returns: it dropped 63 DeepMind and 47 Anthropic attributions in the December 2026 snapshot, all of them false positives, without removing any record. `claude` and `dalle` are deliberately not guarded — in news coverage they are the product almost every time.

Deliberate exclusions:

- bare **ByteDance** is not a media term: corporate ByteDance coverage is mostly TikTok, not ByteDance Seed's models.
- **Gemini** is a media term but a context-guarded forum alias, because a headline such as "Gemini 3 Ultra released" is unambiguous while a search result may be a horoscope.
- **Sonnet**, **Opus** and **Haiku** are media terms only. As forum aliases they collide with music and poetry (`Opus 4`, "a sonnet"), so a post has to say Claude to count.
- **Veo**, **Imagen** and **Codex** are not media terms: in general news they are ordinary words, so precision would collapse.

Adding or changing an alias only affects future collections. Run the `retag` operation to re-apply the current matcher to forum rows already stored, then rebuild and publish.

### Running and troubleshooting

Open **Actions → AI Sentiweather → Run workflow** and choose an operation on `main`:

- `update`: collect and publish. Leave `sources` blank for all sources, or specify comma-separated names: `nyt`, `guardian`, `bbc`, `hacker_news`, `reddit`, `bluesky`.
- `rebuild`: publish a new site from saved data without collecting.
- `backfill`: collect the selected sources and save checkpoints without publishing; run `rebuild` afterwards. Forum backfill rereads the project window, while media collectors retry any incomplete historical coverage.
- `restore`: explicitly set media watermarks using `reset_to`. This changes collection progress; use it only when recovering from a known checkpoint problem and after backing up the private data.
- `retag`: re-apply the current company aliases to forum rows that are already stored, then rebuild and publish. Tags are only added, never removed, and no API call is made.

For a failed or partial run, expand **Collect sources**, check the affected source's response and whether its key and quota are valid, then retry after resolving the cause. A `429` indicates rate limiting. Avoid concurrent runs or overlapping manual backfills. **Persist private checkpoints** must succeed before new progress is safely stored; **Build and check public snapshot** and **Publish the rebuilt site to docs/** must succeed for a new snapshot to reach Pages. A completed Pages deployment is a separate check.

### When the scheduled run is late or missing

GitHub treats `schedule` triggers as best-effort. Since late August 2026 the community has reported triggered workflows starting 3–12 hours late, and some triggers never creating a run at all, while manual runs start within seconds ([community report](https://github.com/orgs/community/discussions/206019)). This project has seen the same: the 00:05 HKT run arrived at 06:27, 06:38 and 14:41 on consecutive days, and on 2 December no run existed until a manual dispatch. A stale front page usually means the trigger has not been delivered — not that collection or credentials are broken.

Check before changing anything:

- **Actions → AI Sentiweather**, filter by `event:schedule`. No run means the trigger never reached GitHub; a red run has a log to read.
- Read `cutoff` and `updated` in the published `docs/dashboard.json`, or look at the freshness line under the countdown on the home page, which compares the snapshot with the latest midnight HKT.

To start the work by hand:

- **Actions → AI Sentiweather → Run workflow**, operation `update`, or
- `gh workflow run observatory.yml -f operation=update`.

A manual run uses the most recent midnight HKT as its cutoff, so it collects every missing day in one pass. Forum collectors reread the last seven days, so one late run repairs a short gap; there is no need to backfill day by day. Fresh data still needs **Collect sources**, **Publish the rebuilt site to docs/** and a completed Pages deployment.

Extra `schedule` entries only help while GitHub keeps delivering each trigger with a similar lag; the late deliveries arrived in bursts, so they cannot be relied on. A push to `main` starts a run within seconds, which is the most dependable in-repository fallback when maintainers are active. For unattended reliability, move the trigger outside GitHub and keep the in-repo schedule as a fallback:

1. Create a fine-grained token limited to this repository with **Actions: Read and write** and an expiry you will remember.
2. From an always-on scheduler (cron-job.org, a Cloudflare Worker cron, or a small server), send `POST https://api.github.com/repos/COMM3650-AISentiWeather/AI-SentiWeather/actions/workflows/observatory.yml/dispatches` with body `{"ref": "main", "inputs": {"operation": "update"}}` at 00:05 HKT, and store the token as a secret beside the scheduler — never in this repository.
3. Rotate the token before it expires, and keep the public repository's `schedule` so collection still runs if the outside scheduler fails.

`scripts/nudge.py` automates the check. It reads the published snapshot (or a local `dashboard.json`), compares `cutoff` with the latest midnight HKT, and reports how far behind the data is; with `--dispatch` it starts an `update` run through the GitHub CLI:

```sh
python scripts/nudge.py            # report only; exits 1 when the snapshot is behind
python scripts/nudge.py --dispatch # start update when the snapshot is behind
```

Run it inside the project virtual environment (`source .venv/bin/activate`), or pass `--snapshot docs/dashboard.json` to read a local build without network access. It needs `gh` on `PATH` only for `--dispatch`.

### Repository and local development

| Path | Purpose |
| --- | --- |
| `site/` | Website source files |
| `scripts/` | Collection, data processing and site build |
| `tests/` | Automated regression tests |
| `docs/` | Generated site and public snapshot served by GitHub Pages |
| `.github/workflows/` | Daily workflow and pull-request checks |
| `private-data/` | Local private data checkout; excluded from the public repository |

For a local demo with synthetic data:

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m unittest discover -s tests
node --check site/app.js
python scripts/demo.py
python -m http.server 8000 --directory demo-dist
```

Open `http://localhost:8000`. To build with an existing private data checkout, use `python scripts/publish.py`; set `OBS_STATE` first if the data is outside `private-data/`. Coordinate changes using branches and pull requests, run the checks, and avoid overwriting a newer `docs/dashboard.json` snapshot when merging.

## Contributors

| GitHub | Role |
| --- | --- |
| [@kelly0631](https://github.com/kelly0631) | Kelly Ding — data collection, analysis and publishing pipeline |
| [@qiqiisverygood](https://github.com/qiqiisverygood) | Project owner — site design, interactive visualisations and deployment |

## References

[GitHub Actions scheduled workflows](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#schedule) · [GitHub Pages](https://docs.github.com/en/pages) · [VADER](https://github.com/cjhutto/vaderSentiment)
