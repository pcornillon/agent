"""Assemble Metop-A ACSPO AVHRR FRAC L2P granules (10 min, 3600 lines x 2048 px) into full orbits.

An orbit runs from one ascending crossing of LAT0 (first scan line whose nadir latitude is >= LAT0
after being below it) to TRIM scan lines before the next such crossing.

Usage (isolated mode, scripts and data in different folders):
  python3 -I assemble_metopa_orbits.py START_ISO N_ORBITS GRANULE_DIR ORBIT_DIR SUMMARY_CSV MANIFEST_TSV
  e.g. 2007-01-01T00:00:00Z 10 data/avhrr_metopA_test data/avhrr_metopA_orbits work/metopA_orbit_summary.csv data/manifest.tsv

Needs ~/.netrc with a urs.earthdata.nasa.gov entry (used by curl -n; never printed).
"""
import csv, datetime as dt, hashlib, json, os, subprocess, sys, urllib.parse, urllib.request
import numpy as np, h5py

COLLECTION = "C2205121384-POCLOUD"          # AVHRRF_MA-STAR-L2P-v2.80
LAT0, TRIM, NL, NP = -79.0, 100, 3600, 2048
EPOCH = dt.datetime(1981, 1, 1, tzinfo=dt.timezone.utc)
SKIP_ATTRS = {"DIMENSION_LIST", "REFERENCE_LIST", "CLASS", "NAME", "_Netcdf4Dimid", "_Netcdf4Coordinates"}

start_iso, n_orbits, gdir, odir, summary, manifest = sys.argv[1], int(sys.argv[2]), *sys.argv[3:7]
os.makedirs(gdir, exist_ok=True); os.makedirs(odir, exist_ok=True)
cj = os.path.join(gdir, ".cookies")


def cmr_granules(t0, t1):
    out, page = [], 1
    while True:
        q = urllib.parse.urlencode({"collection_concept_id": COLLECTION, "temporal": f"{t0},{t1}",
                                    "page_size": 200, "page_num": page, "sort_key": "start_date"})
        es = json.load(urllib.request.urlopen("https://cmr.earthdata.nasa.gov/search/granules.json?" + q, timeout=60))["feed"]["entry"]
        if not es: return out
        for e in es:
            url = next(l["href"] for l in e["links"] if l["href"].startswith("https://archive.podaac") and l["href"].endswith(".nc"))
            out.append((e["time_start"], url))
        page += 1


def fetch(url):
    dest = os.path.join(gdir, os.path.basename(url))
    if not (os.path.exists(dest) and os.path.getsize(dest) > 0):
        subprocess.run(["curl", "-sSLf", "-n", "-c", cj, "-b", cj, "-o", dest + ".part", url], check=True)
        os.replace(dest + ".part", dest)
    return dest


def nadir(path):
    with h5py.File(path, "r") as f:
        assert f["lat"].shape == (NL, NP), (path, f["lat"].shape)
        lat = f["lat"][:, NP // 2 - 1:NP // 2 + 1].mean(axis=1).astype("f8")
        lon = f["lon"][:, NP // 2 - 1:NP // 2 + 1].mean(axis=1).astype("f8")
        d = f["sst_dtime"]; sf = float(d.attrs["scale_factor"])
        t = float(f["time"][0]) + d[0][:, NP // 2].astype("f8") * sf
    return lat, lon, t


# ---- 1. walk granules in time order, locate ascending LAT0 crossings on the nadir track
t0 = start_iso
t1 = (dt.datetime.fromisoformat(start_iso.replace("Z", "+00:00")) + dt.timedelta(hours=30)).strftime("%Y-%m-%dT%H:%M:%SZ")
glist = cmr_granules(t0, t1)
print(f"{len(glist)} granules listed by CMR from {t0}", flush=True)
files, lats, lons, ts, cross = [], [], [], [], []
prev_start = None
for st, url in glist:
    start = dt.datetime.fromisoformat(st.replace("Z", "+00:00"))
    if prev_start is not None and (start - prev_start).total_seconds() != 600:
        sys.exit(f"STOP: granule gap or irregular start before {st} (previous {prev_start})")
    prev_start = start
    p = fetch(url); la, lo, t = nadir(p)
    g0 = len(files) * NL
    if files and abs(t[0] - ts[-1][-1] - 1 / 6) > 1.0:
        print(f"WARNING: seam time gap {t[0] - ts[-1][-1]:.2f} s before {os.path.basename(p)}", flush=True)
    full = np.concatenate([lats[-1][-1:], la]) if files else la
    off = g0 - 1 if files else g0
    idx = np.where((full[:-1] < LAT0) & (full[1:] >= LAT0))[0] + 1 + off
    cross += [int(i) for i in idx]
    files.append(p); lats.append(la); lons.append(lo); ts.append(t)
    print(os.path.basename(p)[:14], "crossings so far:", len(cross), flush=True)
    if len(cross) >= n_orbits + 1: break
else:
    sys.exit(f"STOP: only {len(cross)} crossings found, need {n_orbits + 1}")

T = np.concatenate(ts); LON = np.concatenate(lons)
utc = lambda s: (EPOCH + dt.timedelta(seconds=float(s))).strftime("%Y-%m-%d %H:%M:%S")

# ---- 2. cut and write each orbit
rows = []
for k in range(n_orbits):
    a, b = cross[k], cross[k + 1] - TRIM - 1          # inclusive global line range
    n = b - a + 1
    out = os.path.join(odir, f"metopA_orbit_{k + 1:03d}.h5")
    with h5py.File(files[0], "r") as f0:
        names = [v for v in f0 if f0[v].ndim >= 2 and f0[v].shape[-2:] == (NL, NP)]
    with h5py.File(out, "w") as fo:
        for v in names:
            with h5py.File(files[0], "r") as f0: src = f0[v]; dtp = src.dtype; at = {x: src.attrs[x] for x in src.attrs if x not in SKIP_ATTRS}
            ds = fo.create_dataset(v, shape=(n, NP), dtype=dtp, chunks=(256, NP), compression="gzip", compression_opts=1, shuffle=True)
            for x, y in at.items(): ds.attrs[x] = y
        for gi in range(a // NL, b // NL + 1):
            ga, gb = max(a, gi * NL), min(b, gi * NL + NL - 1)
            with h5py.File(files[gi], "r") as f:
                for v in names:
                    arr = f[v][ga - gi * NL:gb - gi * NL + 1, :] if f[v].ndim == 2 else f[v][0, ga - gi * NL:gb - gi * NL + 1, :]
                    fo[v][ga - a:gb - a + 1, :] = arr
        fo.create_dataset("time_nadir_s_since_1981", data=T[a:b + 1]); fo["time_nadir_s_since_1981"].attrs["note"] = "from sst_dtime at pixel 1024, quantised to 0.25 s"
        fo.attrs.update(source_collection="AVHRRF_MA-STAR-L2P-v2.80 (" + COLLECTION + ")", lat0_ascending_crossing=LAT0, trimmed_lines_before_next_crossing=TRIM,
                        first_global_line=a, last_global_line=b, first_granule=os.path.basename(files[a // NL]), first_line_in_granule=a % NL,
                        last_granule=os.path.basename(files[b // NL]), last_line_in_granule=b % NL, start_utc=utc(T[a]), end_utc=utc(T[b]),
                        note="Plain HDF5 (not CF-netCDF); axes are (scan line, pixel). Variables as in the L2P granules, time axis dropped.")
    rows.append(dict(orbit=k + 1, start_utc=utc(T[a]), start_granule=os.path.basename(files[a // NL])[:14], start_line=a % NL, start_lon=round(LON[a], 2),
                     end_utc=utc(T[b]), end_granule=os.path.basename(files[b // NL])[:14], end_line=b % NL, n_lines=n,
                     period_to_next_crossing_s=round(float(T[cross[k + 1]] - T[a]), 1), n_granules_touched=b // NL - a // NL + 1, size_mb=round(os.path.getsize(out) / 1e6, 1)))
    print("orbit", k + 1, rows[-1], flush=True)
with open(summary, "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)

# ---- 3. manifest rows for staged files not yet listed
known = {l.split("\t")[0] for l in open(manifest)} if os.path.exists(manifest) else set()
root = os.path.dirname(os.path.abspath(manifest))
with open(manifest, "a") as m:
    for d in (gdir, odir):
        for fn in sorted(os.listdir(d)):
            if fn.endswith((".nc", ".h5")):
                p = os.path.join(d, fn); rel = os.path.relpath(p, root)
                if rel not in known:
                    s = os.stat(p); m.write(f"{rel}\t{s.st_size}\t{dt.datetime.fromtimestamp(s.st_mtime, dt.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')}\t\n")
print("done", flush=True)
