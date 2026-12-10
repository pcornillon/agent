"""v2: assemble Metop-A ACSPO AVHRR FRAC L2P granules into fixed-length orbits (netCDF-4), using a canonical orbit.

Differences from v1 (assemble_metopa_orbits.py):
  * start of an orbit = the scan line whose NADIR latitude is nearest LAT0 on the ascending side (MODIS_L2 rule,
    check_for_latlim_crossing_with_clat.m), not the first line at or beyond LAT0;
  * every orbit has the same length N = median(start-to-start) - TRIM, so the end is ~TRIM lines before the next start;
  * a canonical orbit (mean nadir latitude by line index over clean orbits, as build_canonical_orbit.m) is built, and each
    granule's position in the orbit is ALSO found by matching its nadir latitude to it; disagreement with the
    seam-based position is reported (this is the check that matters once granules are missing or duplicated);
  * output is netCDF-4 with named dimensions; sst_dtime is rewritten as seconds since the orbit's first line
    (granule-relative values are meaningless once granules are joined).
Granules must already be downloaded (v1 did that). No network access, no credentials.

Usage: python -I assemble_metopa_orbits_v2.py N_ORBITS GRANULE_DIR ORBIT_DIR SUMMARY_CSV MANIFEST_TSV
Run with the venv that has netCDF4 (do not import h5py in the same process: it bundles a different HDF5).
"""
import csv, datetime as dt, glob, os, sys
import numpy as np
from netCDF4 import Dataset

LAT0, TRIM, NL, NP, DTSF = -79.0, 100, 3600, 2048, 0.25
EPOCH = dt.datetime(1981, 1, 1, tzinfo=dt.timezone.utc)
MARGIN = 4000                                 # canonical orbit carries N + MARGIN lines, as in MODIS (40271 + 4000)
n_orbits, gdir, odir, summary, manifest = int(sys.argv[1]), *sys.argv[2:6]
os.makedirs(odir, exist_ok=True)
utc = lambda s: (EPOCH + dt.timedelta(seconds=float(s))).strftime("%Y-%m-%d %H:%M:%S")

files = sorted(p for p in glob.glob(os.path.join(gdir, "*.nc")))
starts = [dt.datetime.strptime(os.path.basename(p)[:14], "%Y%m%d%H%M%S") for p in files]
for a, b in zip(starts[:-1], starts[1:]):
    if (b - a).total_seconds() != 600: sys.exit(f"STOP: granule gap or irregular start between {a} and {b}")


def nadir(p):
    with Dataset(p) as d:
        d.set_auto_maskandscale(False)
        assert d["lat"].shape == (NL, NP), (p, d["lat"].shape)
        lat = d["lat"][:, NP // 2 - 1:NP // 2 + 1].astype("f8").mean(axis=1)
        lon = d["lon"][:, NP // 2 - 1:NP // 2 + 1].astype("f8").mean(axis=1)
        ref = float(d["time"][0]); raw = d["sst_dtime"][0, :, NP // 2]
        assert not (raw == -32768).any(), f"fill in nadir sst_dtime: {p}"
        return lat, lon, ref + raw.astype("f8") * DTSF, ref


tr = [nadir(p) for p in files]
LAT = np.concatenate([t[0] for t in tr]); LON = np.concatenate([t[1] for t in tr]); T = np.concatenate([t[2] for t in tr])
REF = np.array([t[3] for t in tr])
print(f"{len(files)} granules, {LAT.size} lines; max seam time gap beyond one line step: "
      f"{np.max(np.abs(np.diff(T)[NL - 1::NL] - 1 / 6)):.2f} s", flush=True)

# ---- orbit starts: nearest-to-LAT0 on the ascending side
cand = np.where((LAT[:-1] < LAT0) & (LAT[1:] >= LAT0))[0] + 1          # first line at/after LAT0
S = np.array([i if abs(LAT[i] - LAT0) <= abs(LAT[i - 1] - LAT0) else i - 1 for i in cand])
changed = int((S != cand).sum())
print(f"{len(S)} ascending crossings; nearest-line rule moved {changed} of them one line earlier than v1's rule", flush=True)
if len(S) < n_orbits + 1: sys.exit(f"STOP: need {n_orbits + 1} crossings, found {len(S)}")
S = S[:n_orbits + 1]
intervals = np.diff(S); N = int(np.median(intervals)) - TRIM
print("start-to-start intervals (lines):", intervals.tolist(), "-> fixed orbit length N =", N, flush=True)

# ---- canonical orbit from orbits that have N + MARGIN lines of continuous data
M = N + MARGIN
use = [k for k in range(n_orbits) if S[k] + M <= LAT.size]
canon_stack = np.stack([LAT[S[k]:S[k] + M] for k in use])
CAN, CSD = canon_stack.mean(axis=0), canon_stack.std(axis=0)
print(f"canonical orbit from {len(use)} orbits, {M} lines; max across-orbit sigma of nadir lat {CSD.max():.4f} deg", flush=True)
with Dataset(os.path.join(odir, "canonical_metopA_nadir_lat.nc"), "w") as c:
    c.createDimension("scan_line", M)
    v = c.createVariable("mean_nadir_latitude", "f8", ("scan_line",), zlib=True); v[:] = CAN; v.units = "degrees_north"
    v = c.createVariable("sigma_nadir_latitude", "f8", ("scan_line",), zlib=True); v[:] = CSD; v.units = "degrees"
    c.description = ("Canonical Metop-A nadir latitude by scan line from the orbit start (nearest to %.1f on the ascending side); "
                     "mean over orbits starting at global granule lines %s of the 2007-01-01 test" % (LAT0, S[use].tolist()))


def place(k, gi):
    """Offset of granule gi in orbit k: from the seam chain (expected) and by matching nadir latitude to the canonical orbit."""
    e = gi * NL - S[k]
    lo, hi = max(0, e - 1500), min(M - NL, e + 1500)
    if e < 0 or e + NL > M or hi < lo: return e, None
    g = LAT[gi * NL:(gi + 1) * NL]
    best = min(range(lo, hi + 1), key=lambda o: np.abs(CAN[o:o + NL] - g).mean())
    return e, best


# ---- write orbits
with Dataset(files[0]) as d0:
    names = [n for n, v in d0.variables.items() if v.ndim >= 2 and v.shape[-2:] == (NL, NP)]
rows = []
for k in range(n_orbits):
    a = int(S[k]); T0 = T[a]
    out = os.path.join(odir, f"metopA_orbit_{k + 1:03d}.nc")
    g0, g1 = a // NL, (a + N - 1) // NL
    diffs = [p[1] - p[0] for p in (place(k, gi) for gi in range(g0, g1 + 1)) if p[1] is not None]
    with Dataset(out, "w", format="NETCDF4") as nc, Dataset(files[0]) as d0:
        nc.createDimension("scan_line", N); nc.createDimension("pixel", NP)
        for v in names:
            src = d0[v]; kw = dict(zlib=True, complevel=2, shuffle=True, chunksizes=(256, NP))
            fv = src.getncattr("_FillValue") if "_FillValue" in src.ncattrs() else None
            dtype = np.int32 if v == "sst_dtime" else src.dtype
            if fv is not None: kw["fill_value"] = np.int32(-2147483648) if v == "sst_dtime" else fv
            var = nc.createVariable(v, dtype, ("scan_line", "pixel"), **kw)
            var.set_auto_maskandscale(False)
            for at in src.ncattrs():
                if at != "_FillValue": var.setncattr(at, src.getncattr(at))
            if v == "sst_dtime":
                var.units = "seconds since the first scan line of this orbit"
                var.comment = "Rewritten from the granule-relative values (which restart every granule); scale_factor 0.25 s."
        for nm, dt_, unit in (("nadir_lat", "f4", "degrees_north"), ("nadir_lon", "f4", "degrees_east"),
                              ("scan_line_time", "f8", "seconds since 1981-01-01 00:00:00"),
                              ("source_granule_time", "f8", "seconds since 1981-01-01 00:00:00")):
            x = nc.createVariable(nm, dt_, ("scan_line",), zlib=True, fill_value=np.nan); x.units = unit
        nc.createVariable("line_status", "i1", ("scan_line",), zlib=True, fill_value=np.int8(-1)).comment = "0 = scan line present; 1 = missing (filled)"
        sl = slice(a, a + N)
        nc["nadir_lat"][:] = LAT[sl]; nc["nadir_lon"][:] = LON[sl]; nc["scan_line_time"][:] = T[sl]
        nc["source_granule_time"][:] = np.repeat(REF, NL)[sl]; nc["line_status"][:] = 0
        for gi in range(g0, g1 + 1):
            ga, gb = max(a, gi * NL), min(a + N - 1, gi * NL + NL - 1)
            with Dataset(files[gi]) as g:
                g.set_auto_maskandscale(False)
                for v in names:
                    arr = g[v][ga - gi * NL:gb - gi * NL + 1, :] if g[v].ndim == 2 else g[v][0, ga - gi * NL:gb - gi * NL + 1, :]
                    if v == "sst_dtime":
                        bad = arr == -32768
                        arr = arr.astype("i4") + int(round((REF[gi] - T0) / DTSF)); arr[bad] = -2147483648
                    nc[v][ga - a:gb - a + 1, :] = arr
        nc.source_collection = "AVHRRF_MA-STAR-L2P-v2.80 (C2205121384-POCLOUD)"
        nc.orbit_start_rule = f"scan line with nadir latitude nearest {LAT0} on the ascending side"
        nc.lines_between_orbit_end_and_next_start = TRIM
        nc.orbit_start_time_s_since_1981 = float(T0); nc.orbit_start_utc = utc(T0); nc.orbit_end_utc = utc(T[a + N - 1])
        nc.first_granule = os.path.basename(files[g0]); nc.first_line_in_granule = int(a % NL)
        nc.last_granule = os.path.basename(files[g1]); nc.last_line_in_granule = int((a + N - 1) % NL)
        nc.note = "Plain netCDF-4 (not claimed CF-compliant). Axes: scan_line, pixel. Packed integers: apply scale_factor/add_offset."
    nxt = int(S[k + 1])
    rows.append(dict(orbit=k + 1, start_utc=utc(T0), start_granule=os.path.basename(files[g0])[:14], start_line=a % NL,
                     start_nadir_lat=round(float(LAT[a]), 4), start_lon=round(float(LON[a]), 2), n_lines=N,
                     lines_to_next_start=nxt - (a + N - 1) - 1, n_granules=g1 - g0 + 1, granules_checked_vs_canonical=len(diffs),
                     max_abs_seam_vs_canonical_lines=int(np.max(np.abs(diffs))) if diffs else "", size_mb=round(os.path.getsize(out) / 1e6, 1)))
    print(rows[-1], flush=True)
with open(summary, "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)

known = {l.split("\t")[0] for l in open(manifest)} if os.path.exists(manifest) else set()
root = os.path.dirname(os.path.abspath(manifest))
with open(manifest, "a") as m:
    for fn in sorted(os.listdir(odir)):
        if fn.endswith(".nc"):
            p = os.path.join(odir, fn); rel = os.path.relpath(p, root)
            if rel not in known:
                s = os.stat(p); m.write(f"{rel}\t{s.st_size}\t{dt.datetime.fromtimestamp(s.st_mtime, dt.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')}\t\n")
print("done", flush=True)
