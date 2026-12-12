"""Estimate end-to-end recovery deadlines under shared delay and dependencies."""

from graphlib import TopologicalSorter
from math import ceil
from random import Random

from studio import sample


def demo():
    rows = sample()
    names = [r["service"] for r in rows]
    dependencies = {}
    for i in range(0, len(names), 4):
        a, b, c, d = names[i:i+4]
        dependencies[b] = [a]
        dependencies[c] = [a]
        dependencies[d] = [b, c]
    return dict(rows=rows, dependencies=dependencies, trials=1000,
                seed=68, shock_probability=.12, shock_minutes=45, duration_sigma=.22)


def evaluate(data, now):
    services = {r["service"]: r for r in data["rows"]}
    graph = data["dependencies"]
    if any(not isinstance(v, list) for v in graph.values()):
        raise ValueError("dependencies must be lists")
    order = list(TopologicalSorter({**dict.fromkeys(services, ()), **graph}).static_order())
    if set(order) != set(services):
        raise ValueError("unknown service")
    trials = data["trials"]
    p, shock, sigma = (data[k] for k in ("shock_probability", "shock_minutes", "duration_sigma"))
    if not (isinstance(trials, int) and 1 <= trials <= 10000 and
            0 <= p <= 1 and 0 <= shock <= 10080 and 0 <= sigma <= 2):
        raise ValueError("invalid simulation parameters")
    rng = Random(data["seed"])
    blocked = {}
    for k in order:
        failed = {k} if services[k]["result"] == "fail" else set()
        blocked[k] = failed.union(*(blocked[x] for x in graph.get(k, [])))
    eligible = [k for k in order if not blocked[k]]
    times = {k: [] for k in eligible}
    direct = dict.fromkeys(eligible, 0)
    critical = {k: {} for k in eligible}
    for _ in range(trials):
        shared = shock if rng.random() < p else 0
        end = {}
        for k in eligible:
            r = services[k]
            duration = int(r["duration_min"])*rng.lognormvariate(0, sigma)
            direct[k] += shared+duration > int(r["rto_min"])
            last = max(graph.get(k, []), key=end.get, default=None)
            if last is not None:
                critical[k][last] = critical[k].get(last, 0)+1
            end[k] = end.get(last, shared)+duration
            times[k].append(end[k])
    evidence = []
    for k in sorted(services):
        if blocked[k]:
            evidence.append(dict(service=k, blocked_by=sorted(blocked[k])))
            continue
        values = sorted(times[k])
        missed = sum(t > int(services[k]["rto_min"]) for t in values)
        evidence.append(dict(service=k, direct_misses=direct[k], chain_misses=missed,
                             p95_minutes=round(values[ceil(.95*trials)-1], 2),
                             last_prerequisite_counts=critical[k]))
    if eligible:
        scale = 100/(len(eligible)*trials)
        standalone = round(sum(direct.values())*scale, 2)
        chained = round(sum(r.get("chain_misses", 0) for r in evidence)*scale, 2)
    else:
        standalone = chained = None
    return dict(metrics={"Isolated miss %": standalone, "Dependency miss %": chained,
                         "Modeled services": len(eligible), "Blocked services": len(order)-len(eligible)},
                trials=trials, evidence=evidence)
