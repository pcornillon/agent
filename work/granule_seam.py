"""Seam and ascending-crossing check for two consecutive L2P granules. Usage: granule_seam.py a.nc b.nc [lat0]"""
import sys, numpy as np, h5py
lat0 = float(sys.argv[3]) if len(sys.argv) > 3 else -79.0
def load(p):
    with h5py.File(p, "r") as f:
        lat = f["lat"][:, 1023:1025].mean(axis=1); lon = f["lon"][:, 1023:1025].mean(axis=1)
        dt = f["sst_dtime"]; sf = float(dt.attrs.get("scale_factor", 1)); 
        d = dt[0][:, 1024].astype("f8") * sf
        return lat, lon, float(f["time"][0]) + d, sf
la, loa, ta, sfa = load(sys.argv[1]); lb, lob, tb, sfb = load(sys.argv[2])
print("sst_dtime scale_factor:", sfa)
print("granule A: first/last line time offset (s):", ta[0]-ta[0], ta[-1]-ta[0], " step median:", np.median(np.diff(ta)))
print("seam: A last line nadir lat/lon", la[-1], loa[-1], "| B first line", lb[0], lob[0])
print("seam time gap A_last -> B_first (s):", tb[0]-ta[-1], "(one line = %.4f s)" % np.median(np.diff(ta)))
print("B nadir lat: first, min, last:", lb[0], lb.min(), lb[-1], " B min at line", int(lb.argmin()))
asc = np.where((lb[:-1] < lat0) & (lb[1:] >= lat0))[0]
for i in asc:
    fr = (lat0 - lb[i]) / (lb[i+1] - lb[i]); print(f"ascending {lat0} crossing in B: line {i}+{fr:.2f}, t=+{tb[i]-tb[0]+fr*(tb[i+1]-tb[i]):.1f} s after B first line, lon={lob[i]:.2f}")
desc = np.where((la[:-1] > lat0) & (la[1:] <= lat0))[0]
print("descending crossings of", lat0, "in A: lines", desc.tolist())
