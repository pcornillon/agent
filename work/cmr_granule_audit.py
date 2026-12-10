"""Audit CMR's granule listing for one collection: missing slots, duplicates, off-grid starts, odd durations, tiny granules.
No data files are downloaded; only CMR search results (start/end time, size, name) are read.

Usage (isolated mode): python3 -I cmr_granule_audit.py CONCEPT_ID FIRST_YYYY-MM LAST_YYYY-MM OUT_PREFIX
  e.g. C2205121384-POCLOUD 2006-12 2021-11 work/metopA_cmr
Writes OUT_PREFIX_granules.csv (compact listing), OUT_PREFIX_gaps.csv (runs of missing 10-min slots),
OUT_PREFIX_summary.txt (per-year table and anomaly lists).
"""
import csv, datetime as dt, json, sys, time, urllib.parse, urllib.request
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor

cid, first, last, prefix = sys.argv[1:5]
SLOT = 600
U = dt.timezone.utc
parse = lambda s: dt.datetime.fromisoformat(s.replace("Z", "+00:00"))


def month_list(a, b):
    y, m = map(int, a.split("-")); y2, m2 = map(int, b.split("-"))
    while (y, m) <= (y2, m2):
        yield y, m
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)


def fetch_month(ym):
    y, m = ym
    t0 = dt.datetime(y, m, 1, tzinfo=U); t1 = (dt.datetime(y + (m == 12), 1 if m == 12 else m + 1, 1, tzinfo=U)) - dt.timedelta(seconds=1)
    rows, page = [], 1
    while True:
        q = urllib.parse.urlencode({"collection_concept_id": cid, "temporal": f"{t0:%Y-%m-%dT%H:%M:%SZ},{t1:%Y-%m-%dT%H:%M:%SZ}",
                                    "page_size": 2000, "page_num": page, "sort_key": "start_date"})
        for attempt in range(6):
            try:
                es = json.load(urllib.request.urlopen("https://cmr.earthdata.nasa.gov/search/granules.json?" + q, timeout=180))["feed"]["entry"]
                break
            except Exception as e:
                if attempt == 5: raise
                time.sleep(5 * (attempt + 1))
        if not es: return ym, rows
        rows += [(e["time_start"], e.get("time_end", ""), e.get("granule_size", ""), e["title"], e["id"]) for e in es]
        page += 1


months = list(month_list(first, last))
allrows = []
with ThreadPoolExecutor(4) as ex:
    for ym, rows in ex.map(fetch_month, months):
        allrows += rows
        print(f"{ym[0]}-{ym[1]:02d}: {len(rows)} granules", flush=True)
allrows.sort()
with open(prefix + "_granules.csv", "w", newline="") as f:
    w = csv.writer(f); w.writerow(["time_start", "time_end", "size_mb", "title", "concept_id"]); w.writerows(allrows)

# ---- analysis
starts = [parse(r[0]) for r in allrows]
sec = [int((s - dt.datetime(1981, 1, 1, tzinfo=U)).total_seconds()) for s in starts]
cnt = Counter(starts)
dups = {s: n for s, n in cnt.items() if n > 1}
offgrid = [s for s in starts if (s.minute % 10) or s.second]
dur_bad = [(r[0], r[1]) for r in allrows if r[1] and abs((parse(r[1]) - parse(r[0])).total_seconds() - 599) > 1]
sizes = sorted(float(r[2]) for r in allrows if r[2] != "")
tiny = [(r[0], r[2]) for r in allrows if r[2] != "" and float(r[2]) < 1.0]
slots = sorted({s for s in starts if not ((s.minute % 10) or s.second)})
gaps, prev = [], None
for s in slots:
    if prev is not None and (s - prev).total_seconds() > SLOT:
        n = int((s - prev).total_seconds() // SLOT) - 1
        gaps.append((prev + dt.timedelta(seconds=SLOT), s - dt.timedelta(seconds=SLOT), n))
    prev = s
with open(prefix + "_gaps.csv", "w", newline="") as f:
    w = csv.writer(f); w.writerow(["first_missing_slot_utc", "last_missing_slot_utc", "n_missing_slots"])
    w.writerows([(a.strftime("%Y-%m-%d %H:%M"), b.strftime("%Y-%m-%d %H:%M"), n) for a, b, n in gaps])

per_year = defaultdict(lambda: [0, 0, 0])
for s in starts: per_year[s.year][0] += 1
for a, b, n in gaps:
    for k in range(n): per_year[(a + dt.timedelta(seconds=SLOT * k)).year][1] += 1
for s in dups: per_year[s.year][2] += dups[s] - 1
span = (slots[0], slots[-1])
with open(prefix + "_summary.txt", "w") as f:
    P = lambda *a: print(*a, file=f)
    P(f"collection {cid}: {len(allrows)} granules listed; first start {span[0]:%Y-%m-%d %H:%M}, last start {span[1]:%Y-%m-%d %H:%M}")
    exp = int((span[1] - span[0]).total_seconds() // SLOT) + 1
    P(f"expected 10-minute slots in that span: {exp}; slots present: {len(slots)}; missing: {exp - len(slots)} in {len(gaps)} runs")
    P(f"duplicate start times: {len(dups)} (extra copies {sum(n - 1 for n in dups.values())}); off-grid starts: {len(offgrid)}; "
      f"durations not 599 s: {len(dur_bad)}; granules under 1 MB: {len(tiny)}")
    P(f"granule size MB: min {sizes[0]:.2f}, median {sizes[len(sizes)//2]:.2f}, max {sizes[-1]:.2f}")
    P("\nyear  listed  missing_slots  extra_duplicates")
    for y in sorted(per_year): P(f"{y}  {per_year[y][0]:6d}  {per_year[y][1]:6d}  {per_year[y][2]:6d}")
    P("\nlongest missing runs (start, n slots):")
    for a, b, n in sorted(gaps, key=lambda g: -g[2])[:15]: P(f"  {a:%Y-%m-%d %H:%M}  {n} slots ({n * 10} min)")
    if dups: P("\nfirst duplicates:", [f"{s:%Y-%m-%d %H:%M}" for s in sorted(dups)[:10]])
    if offgrid: P("first off-grid starts:", [f"{s:%Y-%m-%d %H:%M:%S}" for s in offgrid[:10]])
    if tiny: P("first tiny granules:", tiny[:10])
print(open(prefix + "_summary.txt").read())
