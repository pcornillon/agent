"""Nadir latitude track of a GHRSST L2P granule. Usage: granule_nadir_track.py file.nc"""
import sys, numpy as np, h5py
with h5py.File(sys.argv[1], "r") as f:
    lat = f["lat"][:]; lon = f["lon"][:]
    t = f["time"][:]; dt = f["sst_dtime"]
    print("time[0] (s since 1981-01-01):", t, " sst_dtime attrs:", dict(dt.attrs).get("units"), dict(dt.attrs).get("_FillValue"))
    d = dt[0]; fill = dt.attrs.get("_FillValue")
    row = d[:, 1024].astype("f8")
    ok = row != fill
    print("lines with valid nadir sst_dtime:", int(ok.sum()), "of", len(row), "; first/last valid line:", int(np.argmax(ok)), int(len(ok)-1-np.argmax(ok[::-1])))
    print("dtime nadir first/last valid:", row[ok][0], row[ok][-1])
    nad = lat[:, 1023:1025].mean(axis=1)
    print("nadir lat line 0, 900, 1800, 2700, 3599:", nad[[0,900,1800,2700,3599]])
    dlat = np.diff(nad)
    print("nadir lat: min", nad.min(), "at line", int(nad.argmin()), "; direction changes:", int((np.sign(dlat[1:]) != np.sign(dlat[:-1])).sum()))
    print("lat fill/NaN count:", int(np.isnan(lat).sum()), " (lat min/max overall)", float(np.nanmin(lat)), float(np.nanmax(lat)))
