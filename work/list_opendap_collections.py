"""Tabulate CMR collections that have an OPeNDAP URL. Usage: script.py out.tsv page1.json [page2.json ...]"""
import json, sys
out, files = sys.argv[1], sys.argv[2:]
rows = []
for f in files:
    for e in json.load(open(f))["feed"]["entry"]:
        rows.append((e.get("data_center",""), e.get("short_name",""), e.get("version_id",""),
                     e.get("id",""), e.get("cloud_hosted", False), e.get("title","").replace("\t"," ")))
rows.sort(key=lambda r: (r[0], r[1], r[2]))
with open(out, "w") as o:
    o.write("provider\tshort_name\tversion\tconcept_id\tcloud_hosted\ttitle\n")
    for r in rows: o.write("\t".join(map(str, r)) + "\n")
print(len(rows), "collections")
from collections import Counter
for k, v in Counter(r[0] for r in rows).most_common(15): print(v, k)
