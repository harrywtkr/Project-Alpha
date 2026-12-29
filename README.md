# Project Alpha | v3.0

[Open the Project Alpha home screen](DASHBOARD.md) for the latest scan, screening outcomes, early-company leads and historical coverage.

A free, cloud-hosted, evidence-first US equity discovery prototype. **Not a trading bot.** It has no broker credentials or order functions. Use only public information. It is built for manual research of small speculative investments, not your core savings. It is not an investment adviser, nor a validated predictor of returns.

## Quick start — one required account

1. Create a free GitHub account at https://github.com/signup (or use an existing one). No payment card is required for a public repository with standard hosted runners. Do not enable paid services.
2. Create a new **public** repository named `project-alpha` (https://github.com/new). Its code, SEC-derived records, review notes and issues will be publicly visible. Do not put anything personal in it. If privacy is more important, use a private repo but change the scan schedule to once every 2 hours, cap job time and check the free Actions minutes budget; a private repository is not unlimited.
3. Unzip the supplied archive, then upload **the contents** of `project-alpha`, not an extra enclosing folder, via Add file → Upload files. Include the hidden `.github/workflows` folder: on macOS press Cmd+Shift+. to reveal it. GitHub must show `alpha.py`, `rules.json`, `tests`, `.github/workflows` at the root. Alternatively use GitHub Desktop or Git CLI. If browser upload does not include hidden folders, create `.github/workflows/alpha.yml` and `.github/workflows/history.yml` individually using Add file → Create new file and paste their contents.
4. Go to Settings → Secrets and variables → Actions → New repository secret. Name it `SEC_CONTACT`; its value should be `ProjectAlpha research your-real-email@example.com` (replace the example address with a real contact email). The SEC asks automated users to identify themselves. Do not put the email in code or post it in chat.
5. In Settings → Actions → General ensure Actions are enabled; grant read/write workflow permissions if repository policy requires it. Enable Issues in Settings → General. The workflow already requests only contents write and issues write.
6. **Optional:** Settings → Secrets and variables → Actions → Variables → New repository variable `ENABLE_PRICE` = `true` after reviewing https://getmarkethistory.com/docs/terms. No account or key needed. The free endpoint is historical, raw, potentially delayed, and one dated request per address per 30s. Only derived metrics are persisted. If disabled, valuation stays missing; a financial lead is not a fully qualified candidate. Splits and ADR ratios require human review. No paid endpoint exists in the program.
7. Go to Actions → Project Alpha scan → Run workflow. Check the tests and scan steps. Open `DASHBOARD.md` and `state/live.json`. If the run fails, use its logs and dashboard to diagnose the upstream API, not to infer there are no opportunities. The schedule runs at minutes 07,22,37,52 UTC, subject to GitHub queue delays. Scheduled runs require the files on the default branch. The bot commits a ledger on runs; review activity and health regularly, as inactive public scheduled workflows can be disabled after 60 days.
8. Watch → Custom → Issues. At https://github.com/settings/notifications enable email for watching notifications. GitHub issues created by the bot are research alerts. Test notification receipt by opening a sample issue (you may not receive email for your own issue); after the first bot issue check the actual delivery. Optionally use GitHub mobile notifications. No Telegram signup necessary.
9. In Actions → Project Alpha historical research → Run workflow, choose 2026-11-11 to 2026-12-11 and limit 100. Repeat the same range to resume until coverage is complete or explicitly marked unavailable. It processes 10-Q/10-K files only, not all listed companies or all historical political events. Review the coverage and historical decision JSON files in `state/`. The original November–December window retains its original filenames. Do not enable real-money decisions based on the supplied sample.

## Optional accounts (not required to get started)

- Google AI Studio: https://aistudio.google.com/apikey. Only if you want skeptical summaries of already screened records. Use an explicitly free-tier supported model and leave billing OFF. Add `GEMINI_API_KEY` as a secret, and `GEMINI_MODEL` as a repository variable (model identifier from your AI Studio account). No grounding/search tool is used; only supplied evidence is reviewed. Maximum two calls/run; free-tier availability/rate limits can change. AI cannot upgrade a result. Public evidence only. No secrets are supplied to Gemini.
- Telegram: if you already use it, create a bot via https://t.me/BotFather, send it a message, obtain your chat ID from the official Bot API privately, then add `TELEGRAM_BOT_TOKEN` and `TELEGRAM_CHAT_ID` as repository secrets. Optional; GitHub issue notifications are the default.
- Trading 212: use your existing Invest account and manually verify the ticker/ISIN. No API keys needed. The scanner can confirm a matching public Invest page for a shortlisted US stock. Account-specific eligibility is outside the scanner. Do not share login or trading credentials.

## Source coverage / schedule

| Data | How | Limit |
|---|---|---|
| SEC 10-Q/10-K | Atom feed + SEC full index reconciliation, XBRL companyfacts | US GAAP USD; Q4 standalone facts may be absent; foreign issuers, custom tags, ADRs and multi-class companies often need manual handling |
| SEC 8-K/6-K | Filing text keyword search | Leads only, can miss documents/terms or hit boilerplate; no automatic proof |
| S-1/F-1 | Filing discovery | Prospectus lead only; no guarantee of IPO, price or listing |
| SEC Form 4 | Non-derivative code P acquired shares with positive price, $100k threshold | Private purchases may qualify; currency, owner, date and transaction context require checking |
| GovInfo | Published House and Senate bills, once daily | A bill publication does not establish enactment, a company link or a likely return |
| Federal Register | Presidential documents, rolling three days | Not all statements or legislation; not proof of company benefit |
| USAspending | Top 100 contracts over $5m with recent start date, once/day | Not all awards, modifications, or immediate data; awarded amount != committed revenue; may have delayed defence reporting |
| Market History | Optional free daily bars, up to 8 requests per scan, 31s spacing | No real-time feed, unadjusted data; verify splits, dividends, currency and liquidity |
| Trading 212 | Public Invest instrument observation for shortlisted US stocks, exact ticker and company name, ISIN recorded | Account eligibility can differ. Missing or ambiguous listings require manual verification. No historical inference. |

The scanner reserves time for financial reports, company disclosures and Form 4 even during a backlog. IPOs are prioritised within company disclosures. Company-reported product and customer milestones appear in the early-company discovery list without requiring any political signal. The scanner attempts up to 180 filings per run, with a ten-minute budget before it begins another filing. Recent filings get a share of the queue, and source failures wait for a retry. Unprocessed items stay queued. After a productive scan, GitHub can queue up to six additional batches. The chain stops when fewer than 180 ready filings remain or a batch processes fewer than 90. A burst can create backlog. Feed and source errors appear in the dashboard; gaps older than seven days require historical/manual collection. A growing ledger may need pruning/archive. SEC responses are throttled to at most four per second from this process (official maximum 10/sec across all uses); retries do not bypass restrictions.

## Frozen research rules

When historical prices are enabled, Alpha revisits existing profitable-growth candidates between filings. It checks the latest 10-Q or 10-K per issuer, skips candidates awaiting a newer filing, and requires the core financial checks to pass and the reporting period to remain within 150 days. Up to two rechecks per scan share the filing scan's price-request budget. The scanner rotates candidates and attempts each filing at most once per UTC day. It applies a newer completed daily close to the filing's financial data, then recalculates market cap, liquidity, run-up and valuation. The dashboard identifies the date of the close. A recheck can emit a new research tier for an older filing, with one alert per filing and tier. Missing financial inputs remain open.

An `EARLY_RESEARCH` alert can surface a filing up to 30 days old with one known failure within these research bands: $250,000 to below $500,000 in median daily dollar turnover, 20% to below 25% year-on-year quarterly growth, or more than 10% and up to 16% dilution. Every other core financial and market check must pass. Valuation and risk checks may remain open. Market evidence must come from a completed close in the past four calendar days. None of these research bands changes the thresholds for qualification.

Between-filings reviews get up to two requests before the filing queue, within the existing eight-request limit. The scanner prioritises older market evidence among equally due filings. HTTP 404 from the historical price feed pauses requests for that ticker for seven days. A `market_liquidity` entry in `reviews.json` can supply an independently checked 20-session median turnover. It can also supply market capitalisation and the 20-session run-up when all three are verified for the same session. Keep the observation date and source URL and store only derived values. The observation expires after seven days and a newer automated price series takes precedence.

Alerts retain the stable filing-and-tier ID and first detection date. Alpha refreshes the evidence attached to valid alerts and marks stale, downgraded or superseded alerts as inactive. The scorecard includes the market-data date and source, the original filing date and the financial values used by the screen.

Rules are in `rules.json`, version 3.0.0. USD thresholds of $40m–$4bn are a rough proxy for £30m–£3bn, not live FX conversion. No missing number is automatically zero or a pass. Growth is same quarter versus a year earlier; prior-quarter growth also has to be >=10%. Require market cap $40m–$4bn, median 20-session dollar turnover >=$500k, quarterly sales >=$2m, growth >=25%, positive operating income, nonnegative reported free cash flow, >=18-month estimated cash runway, annual share count increase <=10%, EV/sales <=8, EV/operating income <=35, no >40% 20-session runup, current statements <=150 days old, documented risk review, and verified Trading 212 Invest availability. EV uses reported shares, available cash and reported debt tags; if either debt component is absent it is not assumed zero. This is deliberately conservative. Share classes, options, warrants, convertibles, debt maturity, lease liabilities, restricted cash and unusual accounting require manual verification. Free cash flow = operating cash flow minus capex; positive historical FCF is not proof of a perpetual runway. Sentinel 999 indicates nonnegative historical FCF, not 999 months of forecast liquidity. Annual and quarterly tags can be imperfect: review original statements. Negative or missing EV cannot qualify. These thresholds are hypotheses, not empirically optimised.

### Four strategy routes

**A — Profitable growth:** only route that can become `QUALIFIED_RESEARCH` automatically after documented risk review and confirmed Invest listing. `FINANCIAL_LEAD` means eight core financial checks pass and no known growth gate failed, but valuation/liquidity and/or review are missing. `HIGH_PRIORITY_REVIEW` means all numerical checks pass but the human/broker check is missing. A failure is `REJECT_GROWTH`, not a permanent judgement on the company. Alerts cover qualified research and high-priority review. Financial leads remain in the dashboard.

**B — Turnaround:** 60-session fall >=25%, growth >=5%, FCF nonnegative, dilution <=10%; investigation lead only. Check refinancing, margin recovery, customer retention, valuation and relative expectations. No trade alert yet.

**C — Political/commercial catalysts:** verified funded contract >=15% of latest annual sales, runway >=18 months; investigation lead only. Policy → implementing authority → named beneficiary → legal entity/parent → funded award → plausible revenue and margin → valuation. Never equate lobbying, donations, personal relationships or a contract with misconduct. Publicly documented connections and commercial implications only. For indefinite-delivery contracts distinguish ceiling, guaranteed minimum, obligated amount and actual recognised revenue. Evidence of corruption can be a risk factor, not a buy signal.

**D — Disruptive/emerging:** growth >=50%, quarterly sales >=$2m, >=18 months runway, dilution <=10%, operating loss below or equal to revenue; investigation lead only. Pre-revenue and IPO issuers remain on a prospectus lead list until independent product validation, commercial orders, clinical/regulatory risk, funding, cap table, valuation and float are reviewed. No automatic alert merely for listing.

Alternative routes and political/IPO/form 4 triggers are dashboard discoveries; they are not production-grade automated recommendations. Not yet implemented: automatic cross-source political network resolution, patent feeds, consensus surprise feeds, systematic historical IPO prices, global coverage, and global Trading 212 coverage. These are phase 2 and require reliable data, not AI guesswork.

## Human review record

`reviews.json` is keyed by SEC accession (hyphenated). For example, after reading the original documents and broker listing:

```json
{
  "0000000000-26-000001": {
    "risk_clear": true,
    "risk_source": "URL + evidence notes about guidance, audit, splits, dilution, debt, cash, valuation, share classes, competitive advantage and expectations",
    "t212": true,
    "t212_source": "Trading 212 Invest instrument URL and verified ISIN"
  }
}
```

This is an assertion you make after checking, not AI validation. Use false for material risk / unavailable broker; omit if unknown. Editing a review requeues the filing. For contract leads, include `contract_source`, `funded_contract_verified` and `funded_contract_usd` only after verification. No private data in the public repo. The scanner does not automatically fetch the review URLs, so the integrity of the manual checks matters. No purchase or sell instruction is generated. Confirm the up-to-date share price and source dates separately.

## Historical testing protocol

The included `examples/nov20-inputs.json` uses manually transcribed original filing metrics for every US timed calendar entry with displayed capitalization <=$4bn on November 20 (BKE, FUFU, MNTS, AMSS), including the tiny issuer to show rejection. Calendar display caps are not point-in-time confirmed and are not used as metric inputs. Cohort source: https://www.digrin.com/stocks/earnings_calendar/2026-11-20. This is a retrospective sample inside the requested month, not a full-month market-wide replay. The rules and inputs were locked into a decisions file before the replay program loaded returns; the researcher had already seen some outcomes, so this is not genuinely blind. No claim of predictive skill. Results use 23 November open and 11 December close, rounded price observations, no FX/dividends/spread/costs. IWM same-period price return: 263.25/266.04-1 = -1.05%. No candidates pass, so cash is unchanged (hypothetical), not a winning strategy demonstration.

```sh
python -m unittest discover -s tests -v
python alpha.py replay --inputs examples/nov20-inputs.json --output examples/nov20-decisions.json
python alpha.py replay --inputs examples/nov20-inputs.json --outcomes examples/nov20-outcomes.json --output examples/nov20-decisions.json
```

`collect-history` can collect filing-date financial inputs from SEC for a month, then you may append verified point-in-time price/valuation and broker/risk data from appropriately licensed historical sources. It never loads future price outcomes. Coverage lists missing index dates and failed quarters. The current ticker map introduces survivorship/identity bias, and the financial API may have restatements that cannot be fully reconstructed by filed-date filters alone. Historical risk review and prices are not collected automatically in this release. The history workflow can resume collection in batches; true market-wide outcome data and point-in-time delisted tickers are a separate outstanding task. Outcomes with absent or invalid dates or prices remain missing. A verified zero exit price is retained as a loss. For repeated issuers, key outcomes by SEC accession or ticker and signal date; legacy ticker-only outcomes apply to unique tickers. `replay` is a cross-sectional per-candidate test, not a portfolio simulator: it does not enforce cash, overlapping positions, costs or dividends. For a proper out-of-sample test freeze the rules and track 7/30/90/180/365 day returns, delistings, corporate actions, FX, realistic fills and benchmarks; include misses and rejected companies. No retrospective retuning on the holdout period. Use separate strategies and score them independently.

## Release verification

Run the unit tests and review the latest Actions runs, including the data-source errors in the dashboard. The historical job collects a financial prefilter and writes a coverage file; it does not fetch realised returns. The scanner uses the SEC contact only for direct HTTPS requests to SEC hosts and does not forward it on redirects. See examples/test-log.txt and examples/replay-log.txt. No dependencies beyond Python 3.12 standard library and GitHub runner's gh CLI.

## Official reference links

- https://docs.github.com/en/actions/concepts/billing-and-usage
- https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#schedule
- https://www.sec.gov/search-filings/edgar-application-programming-interfaces
- https://www.sec.gov/search-filings/edgar-search-assistance/accessing-edgar-data
- https://www.sec.gov/about/secrss.shtml
- https://api.usaspending.gov/docs/endpoints
- https://www.federalregister.gov/developers/documentation/api/v1
- https://getmarkethistory.com/docs/guides/download-historical-price-data/
- https://getmarkethistory.com/docs/terms
- https://ai.google.dev/gemini-api/docs/pricing
- https://docs.trading212.com/api/instruments
