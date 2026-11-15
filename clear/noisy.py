"""Identification when the engineer sometimes answers wrongly.

Both policies work on a precomputed answer table: outs[t][c] is the output sequence of class c on
question trace t (from simulation), so thousands of simulated sessions cost no solver time.

hard     generalized binary search with elimination (the E3 loop): a wrong answer silently
         eliminates the true class.
bayes    keeps a posterior over classes with the symmetric noise model P(answer = own behavior) =
         1 - eps, picks the question with the largest expected information gain, and stops when one
         class has posterior >= 1 - delta (or the budget runs out, in which case it reports
         'unresolved' rather than guessing). This is the information-gain form of the EC2 family.
"""
from __future__ import annotations

import math
import random


def _groups(outs, t, live):
    g: dict = {}
    for c in live:
        g.setdefault(outs[t][c], []).append(c)
    return g


def _noisy(rng: random.Random, truth, options: list, eps: float):
    if truth not in options or rng.random() >= eps:
        return truth
    others = [o for o in options if o != truth]
    return rng.choice(others) if others else truth


def hard(outs, lengths, k: int, intent_col: int, eps: float, rng: random.Random) -> dict:
    live, q = list(range(k)), 0
    while len(live) > 1:
        best = None
        for t in range(len(outs)):
            g = _groups(outs, t, live)
            if len(g) < 2:
                continue
            key = (sum(len(v) ** 2 for v in g.values()), lengths[t])
            if best is None or key < best[0]:
                best = (key, t, g)
        if best is None:
            break
        _, t, g = best
        ans = _noisy(rng, outs[t][intent_col], list(g), eps)
        q += 1
        if ans not in g:
            return {"status": "abstain", "questions": q}
        live = g[ans]
    return {"status": "identified", "class": live[0], "questions": q}


def _entropy(ps):
    return -sum(p * math.log2(p) for p in ps if p > 0)


def bayes(outs, lengths, k: int, intent_col: int, eps_true: float, eps_model: float, delta: float, budget: int,
          rng: random.Random) -> dict:
    post = [1.0 / k] * k
    q = 0
    while max(post) < 1 - delta and q < budget:
        best = None
        for t in range(len(outs)):
            g = _groups(outs, t, range(k))
            m = len(g)
            if m < 2:
                continue
            keys = list(g)
            idx = {c: keys.index(outs[t][c]) for c in range(k)}
            stay, move = 1 - eps_model, eps_model / (m - 1)
            pa = [sum(post[c] * (stay if idx[c] == j else move) for c in range(k)) for j in range(m)]
            gain = _entropy(pa) - _entropy([stay] + [move] * (m - 1))
            key = (-gain, lengths[t])
            if best is None or key < best[0]:
                best = (key, t, keys, idx, stay, move)
        if best is None:
            break
        _, t, keys, idx, stay, move = best
        ans = _noisy(rng, outs[t][intent_col], keys, eps_true)
        q += 1
        if ans not in keys:
            return {"status": "abstain", "questions": q}
        j = keys.index(ans)
        post = [p * (stay if idx[c] == j else move) for c, p in enumerate(post)]
        z = sum(post)
        post = [p / z for p in post]
    c = max(range(k), key=lambda i: post[i])
    if post[c] < 1 - delta:
        return {"status": "unresolved", "class": c, "questions": q, "confidence": post[c]}
    return {"status": "identified", "class": c, "questions": q, "confidence": post[c]}
