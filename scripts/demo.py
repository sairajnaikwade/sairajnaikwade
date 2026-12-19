"""Generate one shared, moderate simulated calendar for both illustrations."""
from datetime import date, timedelta
from random import Random


def sample(day):
    # Keep past dates stable when the calendar advances.
    week = day - timedelta(days=day.weekday())
    pace = Random("week-" + week.isoformat()).choices(
        [0.15, 0.49, 0.72, 0.91], weights=[12, 35, 38, 15])[0]
    rng = Random("tile-" + day.isoformat())
    if rng.random() >= pace * (0.66 if day.weekday() >= 5 else 1):
        return 0
    return 1 + int(rng.random()**2.1 * (7 + 7 * pace))


def generate(today):
    start = today - timedelta(days=364)
    weeks, days = [], []
    streak = run = 0
    for i in range(365):
        day = start + timedelta(days=i)
        row = (day.weekday() + 1) % 7
        if not weeks or row == 0:
            weeks.append({"contributionDays": []})
        count = sample(day)
        cell = dict(date=day.isoformat(), weekday=row, contributionCount=count)
        weeks[-1]["contributionDays"].append(cell)
        days.append(cell)
        run = run + 1 if count else 0
        streak = max(streak, run)
    values = [d["contributionCount"] for d in days]
    bands = [(9, 15, "#ac96ff"), (5, 9, "#64dfca"), (3, 5, "#65aaff"),
             (1, 3, "#ffa66e"), (0, 1, "#525b84")]
    groups = [(f"{lo}–{hi-1}" if lo else "Empty", (sum(lo <= v < hi for v in values), color))
              for lo, hi, color in bands]
    return dict(weeks=weeks, total=sum(values), active=365-values.count(0), streak=streak,
                peak=max(reversed(days),key=lambda x:x["contributionCount"]), groups=groups,
                full=sum(all(d["contributionCount"] for d in w["contributionDays"])
                         for w in weeks if len(w["contributionDays"])==7))
