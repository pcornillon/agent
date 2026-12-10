"""Print structure of a GHRSST L2P granule. Usage: inspect_l2p_granule.py file.nc"""
import sys, numpy as np, xarray as xr
ds = xr.open_dataset(sys.argv[1], decode_times=True)
print(ds.sizes)
for k, v in ds.variables.items():
    print(f"{k:28s} {str(v.dims):28s} {str(v.dtype):10s}")
lat, lon = ds["lat"].values, ds["lon"].values
print("lat range", np.nanmin(lat), np.nanmax(lat), "lon range", np.nanmin(lon), np.nanmax(lon))
t = ds["time"].values if "time" in ds else None
print("time", None if t is None else (t.shape, t.flat[0], t.flat[-1]))
if "sst_dtime" in ds: print("sst_dtime min/max (s)", float(ds.sst_dtime.min()), float(ds.sst_dtime.max()))
nj = ds.sizes[[d for d in ds["lat"].dims][0]]
mid = lat.shape[1] // 2
print("nadir-column lat, first/last 3 scan lines:", lat[:3, mid], lat[-3:, mid])
print("nadir lat monotonic increasing:", bool(np.all(np.diff(lat[:, mid]) > 0)), " decreasing:", bool(np.all(np.diff(lat[:, mid]) < 0)))
print("global attrs:", {k: ds.attrs[k] for k in ds.attrs if any(s in k.lower() for s in ("start","stop","orbit","node","resolution","platform","sensor","number","scan","spatial","time_coverage"))})
