# seamarkrenderer auf servb, Stand 22.12.2026

Der Container `seamark_renderer` erzeugt Seezeichen-Kacheln mit unserem jrender (josail/josm-plugins, Branch
`jrender-n22`). Er schreibt nur in lokale Ordner und lädt nichts hoch.

## Befehle (im Ordner `~/projekte/seamarkrenderer`)

```
sudo /etc/init.d/docker start                    # Docker-Dienst (startet auch beim Hochfahren)
sudo ./docker-service.sh build                   # Image mit dem aktuellen Stand von jrender-n22 auf GitHub bauen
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

## Änderungen gegenüber dem Original (Branch `servb-jrender-n22`)

- `Docker/dockerfile`: Java 21 (`eclipse-temurin`) statt Java 8 auf Debian stretch (Paketquellen abgeschaltet);
  jrender aus dem Git-Fork statt aus dem SVN (dort falscher Pfad `seachart`); Schrift Noto Sans.
- `Docker/fonts-local.conf`: Noto Sans als Standardschrift. Java kennt „Arial“ nicht und nimmt die Standardschrift;
  mit DejaVu Sans waren die Texte breiter als auf servb.
- `Docker/jrender.sh`: mehrere Kacheln gleichzeitig, Fehler werden protokolliert statt verworfen.
- `Docker/run.sh`, `update.sh`: neuer Befehl `render`, Fehlerstatus wird weitergegeben.
- `docker-service.sh`: Name je Lauf, Dateien gehören dem aufrufenden Benutzer, Ordner werden angelegt.
- `testgebiet.py`, `volumes/query/overpass-api-testgebiet.ql`: Daten für das Testgebiet.

## Prüfung

- 22.12.2026, Stand im Image: `a5b1936e0929c910f1ea277ec43014ab763b7684` (jrender-n22).
- 22.12.2026, `render muster`: Musterkarte 2167 und Ios 1491 Kacheln, alle pixelgleich mit
  `jrender_test/kacheln/n22v017` (auf servb gerendert). Dauer rund 3 Minuten mit `JOBS=2`.
- 23.12.2026, Image neu gebaut, Stand `39a3699a2ffeecc3e9d09a8fa4b96d94d86eae12` (jrender-n22: N31.1/N31.2).
  `render muster` mit Musterkarte (2164 Kacheln), Musterkarte N30–N34 (`2102-1300-12.osm`, 949) und Ios (1491): ohne
  Fehler, beide Musterkarten pixelgleich mit dem Lauf auf servb. Gegenüber v017 geändert sind nur die Flächen mit
  `category=military` ohne `restriction=no_entry` (Musterkarte Fall 22, Ios way -4472 und -6374).
  Der Testgebiet-Lauf darunter verwendet noch das Image vom 22.12. (`a5b1936e0`).
- 22.12.2026, `update testgebiet` (rund 2700 z12-Kacheln, `JOBS=3`): jsearch 21 Minuten; Rendern noch nicht
  abgeschlossen, nach den ersten 39 z12-Kacheln auf rund 7 Stunden geschätzt.
