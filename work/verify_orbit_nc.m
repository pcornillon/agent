% Verify metopA_orbit_001.nc (v2) against the v1 HDF5 file and check the rewritten sst_dtime.
f2 = '/Users/petercornillon/Git_Repos/agent/data/avhrr_metopA_orbits/metopA_orbit_001.nc';
f1 = '/Users/petercornillon/Git_Repos/agent/data/avhrr_metopA_orbits/metopA_orbit_001.h5';
i = ncinfo(f2);
fprintf('dims: %s\n', strjoin(arrayfun(@(d) sprintf('%s=%d', d.Name, d.Length), i.Dimensions, 'UniformOutput', false), ', '));
fprintf('vars: %s\n', strjoin({i.Variables.Name}, ', '));
for v = {'sea_surface_temperature','quality_level','lat','lon','sst_gradient_magnitude','l2p_flags'}
    a = ncread(f2, v{1}); b = h5read(f1, ['/' v{1}]);
    fprintf('%-24s identical to v1 (raw HDF5 values): %d   size %s\n', v{1}, isequaln(a, b) || isequaln(double(a), double(b)), mat2str(size(a)));
end
t = ncread(f2, 'sst_dtime'); nad = double(t(1024, :));
fprintf('sst_dtime at nadir (s since orbit start): first %.2f  last %.2f  monotonic non-decreasing: %d\n', nad(1), nad(end), all(diff(nad) >= 0));
fprintf('line_status all 0: %d\n', all(ncread(f2, 'line_status') == 0));
fprintf('scan_line_time units: %s\n', ncreadatt(f2, 'scan_line_time', 'units'));
