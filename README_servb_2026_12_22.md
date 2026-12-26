# seamarkrenderer auf servb, Stand 22.12.2026

Der Container `seamark_renderer` erzeugt Seezeichen-Kacheln mit unserem jrender (josail/josm-plugins, Branch
`jrender-INT1_J_N`). Er schreibt nur in lokale Ordner und lädt nichts hoch.

## Befehle (im Ordner `~/projekte/seamarkrenderer`)

```
sudo /etc/init.d/docker start                    # Docker-Dienst (startet auch beim Hochfahren)
sudo ./docker-service.sh build                   # Image mit dem aktuellen Stand von jrender-INT1_J_N auf GitHub bauen
./testgebiet.py                                  # Daten für den ersten Lauf laden (Wattenmeer NL bis Rügen)
sudo JOBS=3 ./docker-service.sh update testgebiet   # jsearch + jrender -> volumes/tiles_testgebiet
sudo JOBS=2 ./docker-service.sh render muster    # nur jrender für volumes/tmp_muster/<x>-<y>-<z>.osm
sudo ./docker-service.sh stop testgebiet         # laufenden Container abbrechen
```

- Das Image holt jrender von GitHub: Änderungen wirken erst nach Commit, Push und erneutem `build`. Welcher Stand
  im Image steckt, zeigt die erste Zeile jedes Laufs in `volumes/logging_<Name>/log.txt`.
- Anderer Branch: `sudo PLUGINS_BRANCH=<Branch> ./docker-service.sh build`.
- `JOBS`: gleichzeitige jrender-Prozesse (je höchstens 1 GB Speicher), Standard: Zahl der Kerne.
- Fehlgeschlagene Kacheln stehen in `volumes/logging_<Name>/errors.txt`, ihre `.osm`-Dateien bleiben in
  `volumes/tmp_<Name>/`. Vor dem nächsten `update` mit `render <Name>` nachholen, denn `update` leert den Ordner.
- Nach einem Lauf ist `volumes/osm/world.osm` der verarbeitete Stand. Für eine Aktualisierung nur `xapi.osm` neu laden:
  `python3 ../jrender_test/werkzeuge/overpass.py volumes/query/overpass-api-testgebiet.ql volumes/osm/xapi.osm`,
  dann `update testgebiet`: es werden nur geänderte Kacheln gerendert. `testgebiet.py` erzwingt alles neu.

## Anzeige

In `~/projekte/jrender_test`: `python3 -m http.server 8000`, dann
`http://<servb>:8000/karte.html?saetze=n22v017,docker_testgebiet` (Musterkarte und Ios: Satz `docker_muster`).
Die Sätze sind Verknüpfungen in `jrender_test/kacheln/` auf `volumes/tiles_testgebiet` und `volumes/tiles_muster`.

## Änderungen gegenüber dem Original (Branch `servb-jrender-INT1_J_N`, bis v034 `servb-jrender-n22`)

- `Docker/dockerfile`: Java 21 (`eclipse-temurin`) statt Java 8 auf Debian stretch (Paketquellen abgeschaltet);
  jrender aus dem Git-Fork statt aus dem SVN (dort falscher Pfad `seachart`); Schrift Noto Sans.
- `Docker/fonts-local.conf`: Noto Sans als Standardschrift. Java kennt „Arial“ nicht und nimmt die Standardschrift;
  mit DejaVu Sans waren die Texte breiter als auf servb.
- `Docker/jrender.sh`: mehrere Kacheln gleichzeitig, Fehler werden protokolliert statt verworfen.
- `Docker/run.sh`, `update.sh`: neuer Befehl `render`, Fehlerstatus wird weitergegeben.
- `docker-service.sh`: Name je Lauf, Dateien gehören dem aufrufenden Benutzer, Ordner werden angelegt.
- `testgebiet.py`, `volumes/query/overpass-api-testgebiet.ql`: Daten für das Testgebiet.

## Einzelne Gebiete nachrendern

Nach einer Änderung an jrender müssen nur die Kacheln der betroffenen Objekte neu entstehen. Neues Image vorher bauen,
ein laufendes Rendern des Testgebiets vorher abwarten.

```
./nachrendern.py [--minenfelder] [--munition] [--namen] [--uebungsgebiete] [--verkehrstrennung]  # schreibt volumes/osm_nachrendern/{xapi,world}.osm
V=$PWD/volumes; mkdir -p $V/tmp_neu $V/logging_neu # leere Ordner verwenden
sudo docker run --rm --user 1000:1000 --entrypoint bash -v $V/osm_nachrendern:/workspace/osm:ro \
  -v $V/tmp_neu:/workspace/tmp -v $V/logging_neu:/workspace/logging seamark_renderer \
  -c 'cd /workspace && cp osm/xapi.osm next.osm && cp osm/world.osm world.osm && jsearch.sh'
cp $V/tmp_neu/*-12.osm $V/tmp_testgebiet/          # nur z12-Kacheln, die im Testgebiet liegen (logging_testgebiet)
sudo JOBS=3 ./docker-service.sh render testgebiet
```

## Prüfung

- 22.12.2026, Stand im Image: `a5b1936e0929c910f1ea277ec43014ab763b7684` (jrender-n22).
- 22.12.2026, `render muster`: Musterkarte 2167 und Ios 1491 Kacheln, alle pixelgleich mit
  `jrender_test/kacheln/n22v017` (auf servb gerendert). Dauer rund 3 Minuten mit `JOBS=2`.
- 23.12.2026, Image neu gebaut, Stand `39a3699a2ffeecc3e9d09a8fa4b96d94d86eae12` (jrender-n22: N31.1/N31.2).
  `render muster` mit Musterkarte (2164 Kacheln), Musterkarte N30–N34 (`2102-1300-12.osm`, 949) und Ios (1491): ohne
  Fehler, beide Musterkarten pixelgleich mit dem Lauf auf servb. Gegenüber v017 geändert sind nur die Flächen mit
  `category=military` ohne `restriction=no_entry` (Musterkarte Fall 22, Ios way -4472 und -6374).
  Der Testgebiet-Lauf darunter verwendet noch das Image vom 22.12. (`a5b1936e0`).
- 22.12.2026, `update testgebiet` (rund 2700 z12-Kacheln, `JOBS=3`): jsearch 21 Minuten; Rendern am 23.12.2026
  um 13:57 Uhr ohne Fehler beendet, 401.108 Kacheln.
- 23.12.2026, Nachrendern des Testgebiets mit `abaaf86b1` (N23/N24/N30/N31/N32): `nachrendern.py` wählt die 44
  betroffenen Objekte, 515 z12-Kacheln, 13:58 bis 17:23 Uhr, keine Fehler. Danach 401.869 Kacheln; entfallen sind 991,
  geprüfte Stichproben: Verbotszeichen an Militärgebieten ohne `no_entry` (N31.1).
- 23.12.2026, Image `409acec0bc400d187b41a175ff0bcee257a14371` (N34 mit rotem Band, auch `seamark:type=obstruction`):
  `render muster` mit beiden Musterkarten (2408 und 2309 Kacheln) und Ios-Süd v023 (1652), alle gleich mit dem Lauf
  auf servb. Im Testgebiet die 21 z12-Kacheln der drei Minenfelder (ways 493340516, 493340518, 493340519) mit
  `nachrendern.py --minenfelder` ausgewählt und nachgerendert, keine Fehler.
- 23.12.2026, Image `b4ad7b1596fce25caef84b0c0d31c34c5283ba78` (N34 auch bei `military_area:category=minefield`):
  `render muster` ohne Fehler (2408, 2320 und 1652 Kacheln). Im Testgebiet kommt diese Schreibweise nicht vor, dort war
  nichts nachzurendern.
- 23./24.12.2026, Image `aadca67e5` (Minensymbol in N23.1): `nachrendern.py --munition` wählt 32 Objekte, 191
  z12-Kacheln, 22:16 bis 00:16 Uhr, keine Fehler. Geändert sind 250 von 57.116 Kacheln, alle an den 18 Flächen mit
  `seamark:type=dumping_ground` und `explosives`.
- 24.12.2026, Image `c0869b5b0026592417322076a4145b010defdddf` (`seamark:name` ab z15, MapCSS v026): `render muster`
  mit beiden Musterkarten (2408 und 2544 Kacheln) und Ios-Süd v023 (1652) gleich mit dem Lauf auf servb.
  `nachrendern.py --namen` wählt 346 Gebiete; gerendert nur die 424 z12-Kacheln an den Flächenmitten, 00:35 bis
  07:09 Uhr, keine Fehler. Danach 402.847 Kacheln; 1925 geändert und 863 neu, alle z15 bis z18 an benannten Gebieten.
- 24.12.2026, Image jrender `df480176828872893329c388f6afb6726163a468`, jsearch `636305c13935380bcc06512d4e0700ca6ee3d87f`
  (große und mehrteilige Flächen): `render muster` gleich mit dem Lauf auf servb. Testgebiet: altes und neues jsearch
  verglichen, 482 Kacheldateien mit sichtbar anderem Inhalt nachgerendert (352 z12, 130 z9 bis z11), 12:14 bis 16:11 Uhr,
  keine Fehler. Danach 419.336 Kacheln: 16.489 neu, 3914 geändert, keine entfallen.
- 24.12.2026, Image jrender `75eb49bb652a8d5c14c620a66ed31a6f7afc4cea` (schmales violettes Band, MapCSS v028): `render muster`
  ohne Fehler. Testgebiet mit `nachrendern.py --uebungsgebiete`: 249 z12-Kacheln der vier Übungsgebiete, 16:12 bis 18:07 Uhr,
  keine Fehler, keine Kachel geändert: Alle vier tragen auch `restricted_area:category=military` und hatten damit schon das
  breite violette Band, das Vorrang vor dem schmalen hat.
- 25.12.2026, Image jrender `97a212856c90d7f90bd6bb67a9e0868848fdbcb2` (v037, Branch `jrender-INT1_J_N`), jsearch unverändert:
  `render muster` mit vier Musterkarten (2408, 2823, 2336 und 1192 Kacheln) und Ios-Süd (1715) ohne Fehler, alle 10.474 Kacheln
  gleich mit dem Lauf auf servb.
- 25./26.12.2026, `update testgebiet` mit v037: am 26.12.2026 nach rund 200 z12-Kacheln angehalten, weil v039 alles neu rendert.
  Die Kacheln von v028 liegen gesichert in `volumes/tiles_testgebiet_v028`.
- 26.12.2026, Image jrender `58ffa0e1b` (v039: Grenzen und Richtungspfeile der Verkehrstrennung voll deckend), jsearch unverändert:
  Ablauf `volumes/logging_v039/ablauf.sh` mit Musterkarten, Ios-Süd, ganzem Testgebiet (OSM-Daten vom 22.12.2026) und Vergleich mit v028.
  Fertig um 18:56 Uhr nach 17,5 Stunden ohne Fehler. Vergleich mit v028: 419.336 gegen 419.389 Kacheln, 71 entfallen, 124 neu (Texte unter
  den Ankersymbolen, Seegras-Muster), 289.476 geändert (Magenta), kein altes Violett, keine unerwarteten Änderungen in der Stichprobe.

Behoben am 24.12.2026: jsearch kommt jetzt aus josail/renderer, Branch `jsearch-large-areas` (`RENDERER_BRANCH` in
`docker-service.sh`, Stand im Image: `/workspace/jsearch.version`), dazu eine Korrektur in jrender (`jrender-n22`).
Vorher galt:
- jsearch schreibt z12-Kacheln nur im Umkreis von einer Kachel um einen Knoten (`Jsearch.java`). Liegt die Mitte einer
  großen Fläche weiter weg, fehlen dort Symbol und Name. Im Testgebiet: ways 173486733 (2138/1304), 461746380
  (2128/1300), 1279283316 (2177/1310) und 1279358005 (2193/1304).
- jrender verwirft Flächen mit mehreren Außenringen ganz (`sortGeom()` in `S57map.java`). Im Testgebiet: relations
  4662368, 8352144 und 16798918.
