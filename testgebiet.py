#!/usr/bin/env python3
# Info:DE
# Bereitet einen ersten Lauf von "docker-service.sh update" für das Testgebiet vor: lädt die Seezeichen nach
# volumes/osm/xapi.osm (Abfrage volumes/query/overpass-api-testgebiet.ql) und schreibt den Startstand
# volumes/osm/world.osm: Kopie der xapi.osm, in der alle Elemente im Rechteck version="0" haben, also als geändert
# gelten. Unverändert bleiben Knoten außerhalb und Wege und Relationen, die hinausreichen (z. B. Seekabel bis in den
# Atlantik); dafür legt jsearch keine Kacheln an.
# Aufruf in seamarkrenderer/: ./testgebiet.py [--lokal]   (--lokal: vorhandene xapi.osm verwenden, nicht neu laden)
#
# Info:EN
# Prepares a first run of "docker-service.sh update" for the test area: downloads the seamarks to
# volumes/osm/xapi.osm (query volumes/query/overpass-api-testgebiet.ql) and writes the initial state
# volumes/osm/world.osm: a copy of xapi.osm in which all elements inside the rectangle have version="0", i.e. count as
# changed. Nodes outside and ways and relations reaching beyond (e.g. submarine cables into the Atlantic) stay
# unchanged; jsearch creates no tiles for them.
# Call in seamarkrenderer/: ./testgebiet.py [--lokal]   (--lokal: use the existing xapi.osm, no download)

import math
import os
import re
import sys

BASIS = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(BASIS), "jrender_test", "werkzeuge"))
import overpass  # noqa: E402

QL = os.path.join(BASIS, "volumes", "query", "overpass-api-testgebiet.ql")
XAPI = os.path.join(BASIS, "volumes", "osm", "xapi.osm")
WORLD = os.path.join(BASIS, "volumes", "osm", "world.osm")


def elemente(zeilen):
    """Liefert (Art, Zeilen) je OSM-Element / yields (kind, lines) per OSM element."""
    block, art = [], None
    for z in zeilen:
        if art is None:
            m = re.match(r"\s*<(node|way|relation) ", z)
            if not m:
                continue
            art, block = m[1], []
        block.append(z)
        if (len(block) == 1 and z.rstrip().endswith("/>")) or f"</{art}>" in z:
            yield art, block
            art = None


def wert(z, name):
    return re.search(rf' {name}="([^"]*)"', z)[1]


def main():
    ql = open(QL, encoding="utf-8").read()
    s, w, n, o = map(float, re.search(r"\[bbox:([^\]]+)\]", ql)[1].split(","))
    if "--lokal" not in sys.argv:
        body = overpass.abfrage(ql)
        os.makedirs(os.path.dirname(XAPI), exist_ok=True)
        open(XAPI, "wb").write(body)
    alle = list(elemente(open(XAPI, encoding="utf-8")))
    aussen, kacheln, start = {"node": set(), "way": set()}, set(), set()
    for art in ("node", "way", "relation"):  # Reihenfolge wegen der Verweise / order because of the references
        for a, block in alle:
            if a != art:
                continue
            if art == "node":
                lat, lon = float(wert(block[0], "lat")), float(wert(block[0], "lon"))
                hinaus = not (s <= lat <= n and w <= lon <= o)
                if not hinaus:
                    x = int((lon + 180) / 360 * 4096)
                    y = int((1 - math.asinh(math.tan(math.radians(lat))) / math.pi) / 2 * 4096)
                    kacheln |= {(x + i, y + j) for i in (-1, 0, 1) for j in (-1, 0, 1)}
            else:
                ziel, muster = ("node", "<nd ") if art == "way" else ("way", '<member type="way"')
                hinaus = any(wert(z, "ref") in aussen[ziel] for z in block if muster in z)
            if hinaus:
                if art in aussen:
                    aussen[art].add(wert(block[0], "id"))
                start.add(id(block))
    for _, block in alle:
        if id(block) not in start:
            block[0] = re.sub(r' version="[^"]*"', ' version="0"', block[0], count=1)
    with open(WORLD, "w", encoding="utf-8") as f:
        f.write('<?xml version="1.0" encoding="UTF-8"?>\n<osm version="0.6" generator="testgebiet.py">\n')
        for _, block in alle:  # gleiche Reihenfolge wie xapi.osm, für diff / same order as xapi.osm, for diff
            f.writelines(block)
        f.write("</osm>\n")
    print(f"{len(alle)} Elemente, davon {len(start)} außerhalb oder hinausreichend; "
          f"jsearch legt rund {len(kacheln)} z12-Kacheln an")


if __name__ == "__main__":
    main()
