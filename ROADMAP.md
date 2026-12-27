# Project Roadmap

## Goal

Build toward a real-time, rolling anomaly detector for Indian equities by
approximately May 2028. Deliver this in stages: first make a reliable daily
batch job, then add intraday ingestion and online features, and finally host
the service with alerts and health monitoring.

The current Isolation Forest and AAPL results are a starting point only. They
do not establish model quality for NSE stocks.

## Milestones

| Target | Build | Done when |
|---|---|---|
| March 2027 | Cleanup and tests | The repository matches its documented claims and has tests for current behavior. |
| June 2027 | Daily after-market-close job for Indian equities | It runs unattended for one month. See the June project requirements below. |
| December 2027 | Live intraday feed into Redis, with data saved | The feed recovers from disconnects and restarts without losing or duplicating persisted data. |
| March 2028 | Intraday features and model comparison | The selected approach is scored once on previously unseen weeks. |
| May 2028 | Hosted service, alerts, and health monitoring | A stopped or failing service is noticed within minutes. |

## June 2027 Project Requirements

| Area | Acceptance criteria |
|---|---|
| Stocks | Monitor 5–10 NIFTY 50 names; use Yahoo Finance `.NS` symbols for this stage. |
| Data checks | Reject stale or missing trading-day data; distinguish market holidays from missing data; account for splits and bonus issues. |
| Models | Refit and evaluate on Indian equity data. Do not carry AAPL model conclusions over to NSE stocks. |
| Labels | Define event and results-announcement label sources and rules before evaluation; do not tune the test against its outcomes. |
| Schedule | Run after NSE market close without relying on a personal laptop. |
| State | Persist alerts between runs and prevent duplicate alerts when a run is retried. |
| Failures | Send a notification when a scheduled run fails. |
| Output | Each alert shows the trading date, stock, and reason for the flag. |
| Tests | Cover feature calculations, duplicate prevention, and invalid or stale data. |

### Daily batch architecture

For a once-a-day run over a small watchlist, use a scheduled script and
persistent storage for run state and alerts. A few daily rows do not require a
streaming queue. The existing Redis producer is a simulation; keep Redis only
as preparation for the intraday stage, and describe it as such. GitHub Actions
can schedule the daily job, but schedule start times can vary and each runner
is ephemeral, so persist state outside the runner.

## Monthly Delivery Plan

| Due | Deliverable |
|---|---|
| January 31, 2027 | Remove the obsolete detector path and add tests for the current code. |
| February 28, 2027 | Prepare clean data for 5 NSE stocks and write down event labels and evaluation rules. |
| March 31, 2027 | Compare candidate models and score once on a held-out period. |
| April 30, 2027 | Run on a schedule with persisted state and failure notifications. |
| May 31, 2027 | Deploy and begin the one-month unattended trial on June 1. |

The March 2027 repository cleanup milestone and the monthly delivery plan are
complementary: cleanup/testing is the March completion gate, while earlier
January and February work prepares the code and data.

## Study Plan

| Month | Study | Apply it to |
|---|---|---|
| January 2027 | pytest, mocking, Git branches, and pull requests | Cleanup and tests |
| February 2027 | Returns, rolling statistics, corporate actions, and data leakage | Indian data and feature design |
| March 2027 | Precision, recall, Isolation Forest, LOF, and One-Class SVM | Model evaluation and explanation |
| April 2027 | Docker, GitHub Actions, logging, and basic SQL | Unattended scheduled runs |
| May 2027 | Deployment and debugging operational failures | Month-long trial readiness |

The June run must be deployed and ready by May 31 so the one-month trial starts
on June 1.
