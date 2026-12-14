# Fair Shot knowledge base

<!--
Passages the AI analyst retrieves before it answers (agent/retrieval.py).
Each "## " heading starts one passage. A "Search terms:" line is indexed for
retrieval but not shown to the model: it bridges the words people ask with to
the words the passage uses. Every passage restates the README or the Methods
page, so keep them in step when either changes.
-->

## What Fair Shot is
Search terms: about, project, purpose, overview, players' side, union, NBPA, who made this
Fair Shot looks at NBA pay from the players' side, the way a players' association would: what every player produces,
what they are paid, and who keeps the difference. It collects 16 seasons of data from two independent sources,
reconciles them in a tested SQL warehouse, prices every player's production with a wins-based market model, projects
the next three seasons, and tells the story as a scroll-driven, interactive site with 647 player pages. It is an
independent portfolio project, not affiliated with the NBA, the NBPA or any team.

## How seasons are named
Search terms: season label, year, 2025-26, current season, latest season, in progress
Seasons are named by the year they end: season 2026 is 2025-26. The data covers 2011-12 through 2026-27. The latest
complete season is 2025-26; 2026-27 is in progress, so its values are extrapolated from a small sample and labeled
"so far".

## The fair-value model
Search terms: fair value, underpaid, overpaid, worth, deserve, value, salary vs production, how is value calculated, formula, model
Fair value = replacement price + WAR x price of a win. It measures a player's production at market prices.
Wins over replacement (WAR) = 2.7 x VORP. The replacement price is the rookie-minimum salary. The price of a win is
total salary above the minimum divided by total positive WAR. Fair value does not include marketing value, playoff
performance or defense that box scores miss. It is an estimate of production at market prices, not a statement of
what a player should be paid.

## Wins over replacement (WAR)
Search terms: WAR, VORP, wins above replacement, box score, Basketball-Reference, war82, shortened season
WAR = 2.7 x VORP, Basketball-Reference's box-score estimate of wins above a freely available player. WAR is scaled
to 82 games for shortened seasons (the war82 column). Box-score value models such as VORP undervalue some defensive
roles and ignore playoff performance.

## Replacement price and the league minimum
Search terms: replacement level, minimum salary, rookie minimum, replacement salary, freely available player
The replacement price is the rookie-minimum salary, estimated from the data as the most common salary in the 0.6-1.0%
of cap band. The estimate matches the published rookie minimum, to the nearest $1K, for every season from 2014-15 to
2025-26. It is stored per season as replacement_salary in model.market.

## The market price of a win
Search terms: price of a win, dollars per WAR, cost of a win, market rate, inflation, salary cap growth
The price of a win = total salary above the minimum divided by total positive WAR, for every player with both a salary
and a stat line that season. It rose from $1.86M in 2011-12 to $5.0M in 2025-26. It is stored per season as
dollars_per_war in model.market, next to salary_cap and replacement_salary.

## Surplus and contract tiers
Search terms: surplus, underpaid, overpaid, bargain, value over contract, tier, percent of cap, contract size
Surplus = fair value - salary: positive means the player produced more than he was paid (underpaid), negative means
the opposite. The tier column groups contracts by their share of the salary cap. Salaries are USD and NULL when unknown.

## Finding: $2.0B of unpaid production
Search terms: total underpaid, how many players underpaid, league-wide surplus, unpaid value
In 2025-26, the 236 (of 498) players who were paid less than their production was worth produced $2.0B of value
beyond their salaries.

## Finding: the max salary caps the best players
Search terms: max contract, maximum salary, 35 percent, supermax, ceiling, stars underpaid, Jokic
In 2025-26, 12 players were worth more than the 35% max salary allows: $252M of production above the ceiling.
Nikola Jokić produced about $126M of value on a $55M salary. Because maximum contracts cap pay below the value elite
players produce, superstars top the surplus rankings despite high salaries.

## Finding: minimum and rookie-scale contracts
Search terms: rookie scale, rookie contract, minimum contract, formula pay, cheap players, draft picks
In 2025-26, minimum-salary players created a net surplus of +$459M and rookie-scale players +$324M. Their pay is set
by formula, not by the market.

## Finding: the shrinking middle class
Search terms: middle class, inequality, Gini, payroll distribution, top 10 percent, payroll share
The share of payroll going to "middle-class" contracts (7.5-17.5% of the cap) fell from 33% in 2011-12 to 27% in
2025-26. The top 10% of contracts went from 35% to 40% of all salary dollars, and the Gini coefficient rose from 0.53
to 0.60.

## Finding: the 65-game rule
Search terms: 65 game rule, awards eligibility, 2023 CBA, load management, rest, stars sitting, difference in differences
The 2023 CBA made awards depend on playing 65 games. Its measured effect on how often stars play is -0.6 points
(95% CI -5.4 to +4.0), estimated with difference-in-differences: top-40 players (ranked on the prior season) against
ranks 61-200, before and after the 2023 CBA, with a cluster bootstrap by player. Availability fell for everyone,
stars and non-stars alike.

## Finding: back-to-backs and travel
Search terms: back to back, b2b, schedule, rest days, travel, miles, flights, workload, fatigue
Back-to-backs per team per 82 games fell from 19.1 in 2012-13 to 14.7 in 2025-26. stg.team_games records each
regular-season game from one team's side with rest_days, is_b2b_second, travel_miles since the previous game and
tz_shift. Travel miles account for neutral-site games: London, Paris, Berlin, Mexico City, the 2020 Orlando bubble and
the Cup semifinals in Las Vegas.

## Finding: career length by draft slot
Search terms: career length, survival, how long careers last, draft pick, undrafted, second round, Kaplan-Meier
The median career lasts 14 seasons for top-5 picks against 2 seasons for second-round and undrafted players.
Kaplan-Meier curves by draft slot cover 2,342 players (everyone drafted 1995-2021 plus undrafted players who debuted
in that window), with right-censoring for active careers; the multivariate log-rank test gives p < 0.001.

## The projection model
Search terms: projection, forecast, future, next season, prediction, how accurate, gradient boosting, quantile, uncertainty, intervals
Gradient-boosted quantile regression predicts WAR one, two and three seasons ahead, one model per horizon, from three
seasons of history plus age and role. Players who leave the league count as zero WAR. Intervals are widened with
conformalized quantile regression so the 80% range holds about 80% of outcomes. model.projections stores war_p10,
war_p50 and war_p90 for 2026-27 to 2028-29, projected from 2025-26.

## How the projections were validated
Search terms: accuracy, validation, MAE, R squared, baseline, Marcel, backtest, out of time, test set
The projections were validated out of time: trained on targets through 2021-22 and tested on 2022-23 to 2025-26.
Mean absolute error is 1.34 WAR against 1.44 for a Marcel-style baseline and 1.60 for "repeat last season"; R² is
0.65; the 80% intervals cover 80-82% of outcomes.

## Comparable players (comps)
Search terms: comps, comparables, similar players, nearest neighbours, similarity, who is he like, one of one
Comps are weighted nearest neighbours on era-adjusted (within-season z-scored) role and production features. For each
2025-26 player, model.comps lists the 6 most similar historical player-seasons with a similarity from 0 to 100 and
comp_next_pct_cap, the share of the cap the comp earned the next season. Example: Brunson's comps include Booker,
Parker, DeRozan and Kyrie. Player pages flag "one-of-one" seasons, such as Jokić's, instead of forcing weak comps.

## Data sources
Search terms: where does the data come from, source, Basketball-Reference, ESPN, scraping, attribution, API
Basketball-Reference.com (Sports Reference LLC) supplies stats, team payrolls, schedules, drafts and the all-time
player index. ESPN's public API supplies a second stat line per season and every game log. About 1,800 pages in total,
collected at a low request rate and cached.

## Collecting the data politely
Search terms: ingestion, scraper, crawler, rate limit, cache, offline, requests
Every response is cached on disk, requests to Basketball-Reference are spaced 4 seconds apart, and a 429 response
triggers a long back-off. All later steps run in cache-only mode, so parsing can never add traffic.

## The warehouse
Search terms: DuckDB, database, warehouse, tables, schema, layers, staging, marts, SQL, dbt
The warehouse is DuckDB, layered dbt-style: raw, then stg (typed, one grain per table), then mart and model. Parsers
load about 20 raw tables with source column names kept; the SQL lives in pipeline/sql/.

## Messy data handled in SQL
Search terms: trades, traded players, waivers, duplicate payroll, playoffs, play-in, NBA Cup, neutral site, data cleaning
The staging SQL handles traded players (combined vs. per-team rows), payroll rows duplicated across teams after trades
and waivers (1,489 resolved), playoff and play-in detection (Basketball-Reference stopped marking playoffs on its pages
in 2019-20), the NBA Cup final (not a regular-season game), neutral-site games, and unplayed games in the current season.

## Matching players across sources
Search terms: entity resolution, crosswalk, matching, player ids, fuzzy matching, join sources, reconciliation
The two sources share no player key. Names are normalized (accents, suffixes, punctuation), then matched within each
season by name, team and games played, with fuzzy fallbacks and a majority vote across seasons. 99.99% of 8,363 ESPN
player-seasons are matched one-to-one to a Basketball-Reference ID.

## Data-quality checks
Search terms: data quality, tests, validation, checks, reliability, trust the data
14 checks run on every pipeline build, and a failed error-level check stops the export. They cover uniqueness, full
schedules, CBA salary bounds, crosswalk integrity, availability logic and projection-interval ordering. The tests in
the repository re-run them on the database the agent queries.

## Edge cases the checks found
Search terms: 81 games, Boston Marathon, Kobe Bryant, 48 percent, all-star game, anomalies, outliers
Boston and Indiana played 81 games in 2012-13: their game was canceled after the Boston Marathon bombing. Kobe Bryant
earned 48-52% of the cap in 2012-14, which was legal: the 105%-of-prior-salary max plus capped raises allowed it.
ESPN "regular season" game logs include play-in games, the NBA Cup final and the 2026 All-Star Game; each is
identified and excluded.

## Salary data and its limits
Search terms: salary source, payroll, contract, incentives, cap holds, dead money, accuracy of salaries
Salaries come from team payroll pages, summing distinct contract amounts across team payroll tables (stg.salaries).
They are cap salaries and can miss incentives, cap holds and dead money.

## Limits of the model
Search terms: limitations, caveats, weaknesses, defense, playoffs, marketing, RAPM, what it misses, criticism
Box-score value (VORP) undervalues some defensive roles and ignores playoff performance and marketing value. A natural
next step is blending in an on/off or RAPM-style metric. In the season in progress, values are extrapolated from a
small sample. Possible extensions: an injury-risk model from game-log workload.

## Player availability data
Search terms: games missed, availability, injuries, played, DNP, minutes, load management
mart.player_availability covers 2025-26 and 2026-27: every team game while a player was on the team, whether he
played, minutes, points, whether it was the second night of a back-to-back, and travel miles.

## Player pages and negotiation briefs
Search terms: player page, scoreboard, make the case, negotiation, brief, contract talks, agent
Each of the 647 player pages shows salary against fair value on an LED scoreboard, a career ledger, a projection fan
chart against the contract, comps translated to today's cap and a game-by-game availability strip. "Make the case"
streams a one-page negotiation brief from the player's side, grounded only in that player's exported numbers.

## How this AI analyst works
Search terms: how do you work, AI, agent, LLM, RAG, retrieval, SQL, Gemini, Claude, sandbox, are you accurate
The analyst answers in two steps. It retrieves the passages of these methodology notes that match the question
(BM25 search) and writes read-only SQL against the warehouse for the numbers. The SQL tool is sandboxed: a read-only
DuckDB connection with external file access disabled and configuration locked, one SELECT or WITH statement per call,
and capped rows. Every answer shows the SQL it ran and the notes it used. The live site runs Google Gemini; Anthropic
Claude is a drop-in alternative.

## The site
Search terms: website, design, charts, visualization, React, D3, GSAP, Three.js, accessibility, story
The site is React and TypeScript, told as a game: tip-off, four quarters, overtime and post-game, with a 24-second
shot clock that runs down as you scroll. Charts are D3; scroll sequences use GSAP and ScrollTrigger; the hero ball and
court are generated procedurally in Three.js. Chart colors were validated for color-vision deficiency and the site
respects reduced-motion settings.
