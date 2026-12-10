"""Refine the CMR audit: slots with NO granule starting in them, partial-only slots, and fully clean days. Usage: refine.py granules.csv"""
import csv, sys, datetime as dt
from collections import defaultdict
rows = list(csv.DictReader(open(sys.argv[1])))
t0 = dt.datetime(2006, 12, 1, tzinfo=dt.timezone.utc); tN = dt.datetime(2021, 11, 15, tzinfo=dt.timezone.utc)
slot = defaultdict(lambda: [0, 0])                 # slot index -> [on-grid count, off-grid count]
for r in rows:
    s = dt.datetime.fromisoformat(r["time_start"].replace("Z", "+00:00")); k = int((s - t0).total_seconds() // 600)
    slot[k][1 if (s.minute % 10 or s.second) else 0] += 1
nslots = int((tN - t0).total_seconds() // 600)
empty = [k for k in range(nslots) if k not in slot]
partial_only = [k for k in slot if slot[k][0] == 0]
multi = [k for k in slot if slot[k][0] + slot[k][1] > 1]
print(f"slots in span {nslots}; with no granule at all: {len(empty)}; only off-grid (partial) granule(s): {len(partial_only)}; more than one granule: {len(multi)}")
day_clean, day_n = defaultdict(int), 0
for d in range(int((tN - t0).days)):
    ks = range(d * 144, d * 144 + 144)
    ok = all(slot.get(k, [0, 0]) == [1, 0] for k in ks)
    day_clean[(t0 + dt.timedelta(days=d)).year] += ok
days = defaultdict(int)
for d in range(int((tN - t0).days)): days[(t0 + dt.timedelta(days=d)).year] += 1
print("year  days  fully clean days (144 on-grid granules, no partial/extra)  empty slots")
ey = defaultdict(int)
for k in empty: ey[(t0 + dt.timedelta(seconds=600 * k)).year] += 1
for y in sorted(days): print(f"{y}  {days[y]:4d}  {day_clean[y]:4d}  {ey[y]:6d}")
tot = sum(days.values()); print(f"all  {tot}  {sum(day_clean.values())}  ({100*sum(day_clean.values())/tot:.1f}% of days clean)")
