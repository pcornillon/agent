% Compare scaled SST and gradient between v2 netCDF and v1 HDF5 (apply scale/offset and fill to the raw v1 integers).
f2 = '/Users/petercornillon/Git_Repos/agent/data/avhrr_metopA_orbits/metopA_orbit_001.nc';
f1 = '/Users/petercornillon/Git_Repos/agent/data/avhrr_metopA_orbits/metopA_orbit_001.h5';
a = ncread(f2, 'sea_surface_temperature'); b = double(h5read(f1, '/sea_surface_temperature')); b(b == -32768) = NaN; b = b * 0.01 + 273.15;
fprintf('SST identical after scaling: %d  (max abs diff %.3g, NaN count %d vs %d)\n', isequaln(a, b), max(abs(a(:) - b(:)), [], 'omitnan'), sum(isnan(a(:))), sum(isnan(b(:))));
a = ncread(f2, 'sst_gradient_magnitude'); b = double(h5read(f1, '/sst_gradient_magnitude')); b(b == -32768) = NaN; b = b * 0.001;
fprintf('Gradient identical after scaling: %d  (max abs diff %.3g)\n', isequaln(a, b), max(abs(a(:) - b(:)), [], 'omitnan'));
