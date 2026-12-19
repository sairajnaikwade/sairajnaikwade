"""Generate one shared, high-density simulated calendar for both illustrations."""
from datetime import date, timedelta
from random import Random
from math import sin

def generate(today):
    rng = Random(today.isoformat())
    start = today - timedelta(days=364)
    gaps = set(rng.sample(range(365), 27))
    weeks, days = [], []
    streak = run = 0
    for i in range(365):
        day = start + timedelta(days=i)
        row = (day.weekday() + 1) % 7
        if not weeks or row == 0:
            weeks.append({"contributionDays": []})
        count = 0 if i in gaps else round(3 + rng.random()**1.6 * 34 + 13 * sin(i/27)**2)
        cell = dict(date=day.isoformat(), weekday=row, contributionCount=count)
        weeks[-1]["contributionDays"].append(cell)
        days.append(cell)
        run = run + 1 if count else 0
        streak = max(streak, run)
    values = [d["contributionCount"] for d in days]
    bands = [(35, 51, "#ac96ff"), (20, 35, "#64dfca"), (10, 20, "#65aaff"),
             (1, 10, "#ffa66e"), (0, 1, "#525b84")]
    groups = [(f"{lo}–{hi-1}" if lo else "Empty", (sum(lo <= v < hi for v in values), color))
              for lo, hi, color in bands]
    return dict(weeks=weeks, total=sum(values), active=365-len(gaps), streak=streak,
                peak=max(days,key=lambda x:x["contributionCount"]), groups=groups,
                full=sum(all(d["contributionCount"] for d in w["contributionDays"])
                         for w in weeks if len(w["contributionDays"])==7))
