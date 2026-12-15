"""Generate synthetic intervention events as daily landing files (JSON lines).

Event-sourced on purpose: the source system emits *events*, not current state.
Messiness is injected deterministically (seeded) so every run is identical:
  - duplicates      : same event_id re-sent in the next batch
  - late arrivals   : outcome event_ts is days older than the batch it lands in
  - retro cancels   : a 'completed' intervention is cancelled days later
  - corrections     : a 'corrected' event revises minutes/cost of a completed one
"""
import json, random, pathlib, datetime as dt

START, DAYS, PER_DAY = dt.date(2026, 3, 1), 14, 20
SITES = [f"S{i:02d}" for i in range(1, 7)]
OUT = pathlib.Path(__file__).resolve().parent.parent / "data" / "landing"


def main():
    rng = random.Random(42)
    batches = {d: [] for d in range(DAYS)}  # day offset -> events
    n = 0

    def ev(iid, site, typ, ts, **kw):
        nonlocal n
        n += 1
        return {"event_id": f"E{n:05d}", "intervention_id": iid, "site_id": site,
                "event_type": typ, "event_ts": ts.isoformat(timespec="seconds"), **kw}

    def at(day, hour):  # day offset -> datetime
        return dt.datetime.combine(START + dt.timedelta(days=day), dt.time(hour, rng.randint(0, 59)))

    for d in range(DAYS):
        for k in range(PER_DAY):
            iid, site = f"I{d:02d}{k:02d}", rng.choice(SITES)
            pdate = d + rng.randint(1, 4)
            minutes = rng.choice([30, 45, 60, 90, 120])
            batches[d].append(ev(iid, site, "planned", at(d, 8),
                                 planned_date=(START + dt.timedelta(days=pdate)).isoformat(),
                                 minutes=minutes, cost_eur=round(minutes * 1.1, 2)))
            if pdate >= DAYS:
                continue  # outcome would happen after our horizon -> still open
            r = rng.random()
            lag = rng.randint(1, 3) if rng.random() < 0.12 else 0   # late arrival
            land = min(pdate + lag, DAYS - 1)
            if r < 0.82:
                actual = minutes + rng.choice([-15, 0, 0, 0, 15, 30])
                c = ev(iid, site, "completed", at(pdate, rng.randint(9, 18)),
                       minutes=actual, cost_eur=round(actual * 1.1, 2))
                batches[land].append(c)
                x = rng.random()
                if x < 0.04 and pdate + 4 < DAYS:      # retro correction
                    fix = actual + 30
                    batches[pdate + 4].append(ev(iid, site, "corrected", at(pdate + 4, 10),
                                                 minutes=fix, cost_eur=round(fix * 1.1, 2)))
                elif x < 0.07 and pdate + 3 < DAYS:    # retro cancellation of a completed job
                    batches[pdate + 3].append(ev(iid, site, "cancelled", at(pdate + 3, 11),
                                                 reason="client_dispute"))
            elif r < 0.92:
                batches[land].append(ev(iid, site, "cancelled", at(pdate, 7),
                                        reason=rng.choice(["weather", "client_absent", "no_staff"])))
            # else: planned, never resolved (open / overdue)

    for d in range(DAYS - 1):                           # duplicates: 5% re-sent next day
        for e in batches[d]:
            if rng.random() < 0.05:
                batches[d + 1].append(dict(e))

    OUT.mkdir(parents=True, exist_ok=True)
    for f in OUT.glob("batch_*.jsonl"):
        f.unlink()
    for d, events in batches.items():
        path = OUT / f"batch_{START + dt.timedelta(days=d)}.jsonl"
        path.write_text("\n".join(json.dumps(e) for e in events) + "\n")
    total = sum(len(v) for v in batches.values())
    print(f"wrote {DAYS} batches, {total} events ({n} unique) to {OUT}")


if __name__ == "__main__":
    main()
