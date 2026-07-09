# Growth Accounting: Contributor Retention for facebook/react

## The business question

A single "monthly active contributors" number hides completely different
realities. A project could hit a healthy-looking number by constantly
attracting new contributors while quietly losing existing ones -- or by
attracting fewer people but retaining almost everyone. Those are two very
different situations, and they call for different responses (invest in
outreach/onboarding vs. invest in win-back).

This project decomposes monthly contributor activity on `facebook/react`
into four groups:

- **New** -- first month this contributor was ever active
- **Retained** -- active this month and active last month
- **Resurrected** -- active this month, inactive last month, but active at
  some earlier point (a comeback)
- **Churned** -- inactive this month after being active last month

...and tracks the **Quick Ratio** = (New + Resurrected) / Churned, the
single number growth teams use to tell whether they're in a sustainable
growth position or just replacing the people they're losing.

## The data

Real, current GitHub activity pulled from [GH Archive](https://www.gharchive.org/)
via Google BigQuery's public dataset. One row per (contributor, month) for
every contributor who pushed code, opened/commented on a PR or issue, or
reviewed a PR on `facebook/react`, January 2024 - December 2025.

Query used to generate `data/gh_archive_export.csv`:

```sql
SELECT DISTINCT
  actor.login AS user_id,
  DATE_TRUNC(DATE(created_at), MONTH) AS activity_month
FROM `githubarchive.month.20*`
WHERE _TABLE_SUFFIX BETWEEN '2401' AND '2512'
  AND repo.name = 'facebook/react'
  AND type IN ('PushEvent','PullRequestEvent','IssuesEvent',
               'IssueCommentEvent','PullRequestReviewEvent')
```

Bot accounts (`github-actions[bot]`, `dependabot[bot]`, etc.) are filtered
out during load -- see `src/load_data.py`.

## Project structure

```
growth-accounting-project/
├── data/
│   └── gh_archive_export.csv       <- your BigQuery export goes here
├── sql/
│   ├── 01_schema.sql                raw user_activity table
│   ├── 02_growth_classification.sql view: per-user-month status
│   └── 03_monthly_summary.sql       view: monthly counts + Quick Ratio
├── src/
│   ├── load_data.py                 loads CSV -> Postgres, builds views
│   └── run_analysis.py              pulls summary, saves charts + CSV
├── outputs/                          generated charts + summary CSV land here
├── requirements.txt
├── .env.example
└── README.md
```

## How the classification actually works

The tricky part of growth accounting: contributors have gaps. Someone
active in January and again in May (silent Feb-Apr) needs "last month" to
mean the *actual* previous calendar month, not just their previous active
row. So `02_growth_classification.sql` builds a full calendar spine
(every month in range) crossed with every distinct user -- including
months where they did nothing -- before applying `LAG()` and a running
"active any month before" flag. That's what makes New vs. Retained vs.
Resurrected vs. Churned come out correctly instead of just detecting
"first row" and "last row."

## Setup

1. **Create a local Postgres database:**
   ```bash
   createdb growth_db
   ```

2. **Install Python dependencies** (a virtualenv is recommended):
   ```bash
   python -m venv venv
   source venv/bin/activate        # Windows: venv\Scripts\activate
   pip install -r requirements.txt
   ```

3. **Configure your connection:**
   ```bash
   cp .env.example .env
   # edit .env with your actual Postgres username/password
   ```

4. **Put your data in place:**
   Copy your BigQuery export CSV into `data/gh_archive_export.csv`
   (columns: `user_id`, `activity_month`).

5. **Load the data and build the views:**
   ```bash
   python src/load_data.py --csv data/gh_archive_export.csv
   ```

6. **Run the analysis:**
   ```bash
   python src/run_analysis.py
   ```

   This generates:
   - `outputs/monthly_growth_summary.csv`
   - `outputs/growth_composition.png` (stacked New/Retained/Resurrected vs. Churned)
   - `outputs/quick_ratio_trend.png`

## Key findings

*(Fill this in after you run the analysis on your machine -- this is the
most important section of the whole README for anyone reviewing your
portfolio. 3-5 sentences: what's the Quick Ratio trend, is resurrection
doing meaningful work, and what would you recommend the React core team
actually do about it?)*

## Next steps

This project sets up a natural follow-on: an **uplift model** to identify
which churned contributors are actually worth targeting for outreach
(vs. ones who'd return anyway, or won't regardless) -- turning "here's the
diagnosis" into "here's who to act on and why."
