"""Questions a visitor might ask, each with the passage that answers it.

Written as people phrase things, not in the passages' own words. Used by
tests/test_retrieval.py and runnable on its own: python -m tests.retrieval_eval
"""
EVAL = [
    ("How do you calculate a player's fair value?", "the-fair-value-model"),
    ("What does WAR mean here?", "wins-over-replacement-war"),
    ("Why did the price of a win go up so much?", "the-market-price-of-a-win"),
    ("How accurate are your projections?", "how-the-projections-were-validated"),
    ("How do you predict how a player will do next year?", "the-projection-model"),
    ("Where do you get your salary numbers?", "salary-data-and-its-limits"),
    ("Where does the data come from?", "data-sources"),
    ("Did the 65-game rule make stars play more?", "finding-the-65-game-rule"),
    ("What's wrong with using VORP to value players?", "limits-of-the-model"),
    ("How long do second-round picks last in the league?", "finding-career-length-by-draft-slot"),
    ("Are teams playing fewer back-to-backs now?", "finding-back-to-backs-and-travel"),
    ("How do you match ESPN players to Basketball-Reference?", "matching-players-across-sources"),
    ("Can I trust this data?", "data-quality-checks"),
    ("Why is Jokić underpaid if he makes the max?", "finding-the-max-salary-caps-the-best-players"),
    ("How much value do rookie contracts create?", "finding-minimum-and-rookie-scale-contracts"),
    ("Is NBA pay getting more unequal?", "finding-the-shrinking-middle-class"),
    ("How are comparable players chosen?", "comparable-players-comps"),
    ("What does surplus mean?", "surplus-and-contract-tiers"),
    ("How is the replacement level salary estimated?", "replacement-price-and-the-league-minimum"),
    ("Why did Boston only play 81 games one year?", "edge-cases-the-checks-found"),
    ("How does this chatbot work?", "how-this-ai-analyst-works"),
    ("Which season is 2026?", "how-seasons-are-named"),
    ("How many players were underpaid in total?", "finding-2-0b-of-unpaid-production"),
    ("What does the negotiation brief do?", "player-pages-and-negotiation-briefs"),
    ("Do salaries include incentives and dead money?", "salary-data-and-its-limits"),
    ("Which players missed the most games?", "player-availability-data"),
]

# Questions the notes cannot help with: nothing should clear the score bar.
OFF_TOPIC = [
    "hello",
    "What's the weather in Paris tomorrow?",
    "Write me a poem about the ocean",
    "Who won the 1998 World Cup?",
    "thanks!",
]


def report(k: int = 3) -> dict:
    from agent.retrieval import retriever
    r = retriever()
    hits1 = hitsk = 0
    misses = []
    for question, expected in EVAL:
        ids = [p.id for p, _ in r.search(question, k=k)]
        hits1 += ids[:1] == [expected]
        hitsk += expected in ids
        if expected not in ids:
            misses.append((question, expected, ids))
    n = len(EVAL)
    return {"n": n, "hit@1": hits1 / n, f"hit@{k}": hitsk / n, "misses": misses}


if __name__ == "__main__":
    from agent.retrieval import retriever
    out = report()
    print({k: v for k, v in out.items() if k != "misses"})
    for m in out["misses"]:
        print("MISS", m)
    r = retriever()
    print("min top score on-topic:", min(r.search(q, k=1)[0][1] for q, _ in EVAL))
    for q in OFF_TOPIC:
        top = r.search(q, k=1)
        print("off-topic", repr(q), top[0][0].id if top else None, top[0][1] if top else 0)
