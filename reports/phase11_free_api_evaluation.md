# Phase 11 — Free Cricket API Evaluation

All integrations strictly honor the **zero-cost / free-only** policy.

| Provider | Free Tier Quota | Auth | Granular Ball-by-Ball (Free) | Attribution Requirement |
| --- | --- | --- | --- | --- |
| **CricketData.org** (`https://cricketdata.org/pricing/`) | `100` hits/day (\$0/mo) | `CRICKETDATA_API_KEY` (server env var) | **No** (fantasy/bbb restricted on free tier) | Credit CricketData.org |
| **SportScore** (`https://sportscore.com/developers/cricket-api/`) | ~`10,000` req/24h per IP (free forever) | None required | **No** (periodic scorecards/status) | Mandatory visible **"Powered by SportScore"** link |
| **Cricsheet Canonical Replay** (default) | Unlimited offline | None | **Yes** (`295,732` historical deliveries) | Cricsheet open-data attribution |

No paid subscriptions, trials, or commercial SDKs were activated. Unconfigured external feeds never crash the backend.
