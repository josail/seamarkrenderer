#!/usr/bin/env python3
# Info:DE
# Bereitet das Nachrendern der Gebiete im Testgebiet vor, die jrender seit abaaf86b1 anders zeichnet als a5b1936e0
# (Stand des ersten Testgebiet-Laufs): schreibt nach volumes/osm_nachrendern/ die Datei xapi.osm (Kopie) und
# world.osm, in der nur die betroffenen Objekte version="0" haben, also als geändert gelten. jsearch erzeugt daraus nur
# deren Kacheln. Betroffen sind restricted_area mit category=military ohne restriction=no_entry (N31.1),
# military_area mit restricted_area:*-Tags (N31.2, N34), Übungsgebiete N30/N32 und dumping_ground mit explosives oder
# chemical (N23, N24, auch Punkte).
# Mit --minenfelder nur Objekte mit category=minefield (N34, rotes Band), mit --munition nur Munitions-
# versenkungsgebiete (N23.1, Minensymbol im Zentrum), mit --namen nur restricted_area, military_area und
# dumping_ground mit seamark:name (Name ab z15, 24.12.2026), mit --uebungsgebiete nur firing, small_arms, torpedo und
# mine_laying (schmales violettes Band, 24.12.2026), mit --verkehrstrennung nur Grenzen und Trennzonen der
# Verkehrstrennungsgebiete (kräftiges Magenta, v038, 26.12.2026); auch zusammen möglich.
# Aufruf in seamarkrenderer/: ./nachrendern.py [--minenfelder] [--munition] [--namen] [--uebungsgebiete] [--verkehrstrennung]; danach jsearch im
# Container (siehe README).
#
# Info:EN
# Prepares re-rendering the areas in the test area that jrender draws differently since abaaf86b1 compared with
# a5b1936e0 (state of the first test area run): writes to volumes/osm_nachrendern/ the file xapi.osm (copy) and
# world.osm in which only the affected objects have version="0", i.e. count as changed. jsearch creates only their
# tiles from it. Affected are restricted_area with category=military without restriction=no_entry (N31.1),
# military_area with restricted_area:* tags (N31.2, N34), practice areas N30/N32 and dumping_ground with explosives or
# chemical (N23, N24, also nodes).
# With --minenfelder only objects with category=minefield (N34, red band), with --munition only explosives
# dumping grounds (N23.1, mine symbol in the centre), with --namen only restricted_area, military_area and
# dumping_ground with seamark:name (name from z15, 2026-12-24), with --uebungsgebiete only firing, small_arms, torpedo
# and mine_laying (thin violet band, 2026-12-24), with --verkehrstrennung only limits and zones of traffic separation
# schemes (full magenta, v038, 2026-12-26); may be combined.
# Call in seamarkrenderer/: ./nachrendern.py [--minenfelder] [--munition] [--namen] [--uebungsgebiete] [--verkehrstrennung]; then jsearch in the
# container (see README).

import os
import re
import shutil
import sys

from testgebiet import BASIS, XAPI, elemente

ZIEL = os.path.join(BASIS, "volumes", "osm_nachrendern")
TRENNUNG = {"separation_line", "separation_boundary", "separation_zone", "separation_crossing", "separation_roundabout",
            "inshore_traffic_zone"}


def betroffen(art, block):
    t = dict(re.findall(r'<tag k="([^"]*)" v="([^"]*)"', "".join(block)))
    if len(sys.argv) > 1:
        mine = any("minefield" in t.get(f"seamark:{a}_area:category", "").split(";") for a in ("restricted", "military"))
        munition = "explosives" in t.get("seamark:dumping_ground:category", "").split(";")
        name = art != "node" and "seamark:name" in t and (
            t.get("seamark:type") in ("restricted_area", "military_area", "dumping_ground")
            or (t.get("seamark:type") == "obstruction" and mine))
        uebung = art != "node" and any(re.search(r"(^|;)(firing|mine.laying|small_arms|torpedo)(;|$)",
                                                 t.get(f"seamark:{a}_area:category", "")) for a in ("military", "restricted"))
        trennung = t.get("seamark:type") in TRENNUNG
        return (("--uebungsgebiete" in sys.argv and uebung) or ("--verkehrstrennung" in sys.argv and trennung)
                or ("--minenfelder" in sys.argv and mine) or ("--munition" in sys.argv and munition)
                or ("--namen" in sys.argv and name))
    typ = t.get("seamark:type")
    if typ == "dumping_ground":
        return bool({"explosives", "chemical"} & set(t.get("seamark:dumping_ground:category", "").split(";")))
    if art == "node":
        return False
    uebung = set(t.get("seamark:military_area:category", "").split(";"))
    n30 = bool(uebung & {"firing", "small_arms", "torpedo"})
    n32 = bool(uebung & {"mine_laying", "mine-laying"})
    kat = t.get("seamark:restricted_area:category", "")
    einschr = t.get("seamark:restricted_area:restriction", "")
    if typ == "restricted_area":
        return n30 or ("military" in kat.split(";") and "no_entry" not in einschr.split(";"))
    return typ == "military_area" and bool(n30 or n32 or kat or einschr)


def main():
    os.makedirs(ZIEL, exist_ok=True)
    shutil.copyfile(XAPI, os.path.join(ZIEL, "xapi.osm"))
    anzahl = 0
    with open(os.path.join(ZIEL, "world.osm"), "w", encoding="utf-8") as f:
        f.write('<?xml version="1.0" encoding="UTF-8"?>\n<osm version="0.6" generator="nachrendern.py">\n')
        for art, block in elemente(open(XAPI, encoding="utf-8")):
            if betroffen(art, block):
                block[0] = re.sub(r' version="[^"]*"', ' version="0"', block[0], count=1)
                anzahl += 1
            f.writelines(block)
        f.write("</osm>\n")
    print(f"{anzahl} betroffene Objekte")


if __name__ == "__main__":
    main()
