#!/bin/bash
# Info:DE
# Rendert alle tmp/<x>-<y>-<z>.osm mit jrender nach tiles/ und löscht fertige Eingabedateien. Aufgerufen von run.sh
# (render) und update.sh. JRENDER_JOBS (Standard 1) Kacheln laufen gleichzeitig. Bei einem Fehler bleibt die
# .osm-Datei in tmp/ liegen, die Meldung steht in logging/errors.txt, und das Skript endet mit 1.
#
# Info:EN
# Renders all tmp/<x>-<y>-<z>.osm with jrender to tiles/ and removes finished input files. Called by run.sh (render)
# and update.sh. JRENDER_JOBS (default 1) tiles run at the same time. On an error the .osm file stays in tmp/, the
# message is in logging/errors.txt, and the script exits with 1.

#   tmp/   - input directory, application expect to find osm
#            file in this folder
#   tiles/ - output directory, application stores generated
#            tile files in this folder

render_tile() {
  file="$1"
  IFS=- read -r tx ty z <<< "${file%.osm}"
  echo "$(date) jrender.jar: rendering $z $tx $ty" >> logging/log.txt

  # start render application; it may report an exception although it exits with 0
  if meldung=$(java -Xmx1g -jar jrender.jar tmp/ tiles/ "$z" "$tx" "$ty" 2>&1 >/dev/null) \
      && ! grep -q "Exception\|Error" <<< "$meldung"; then
    # remove the processed osm file
    rm "tmp/$file"
  else
    echo "$(date) jrender.jar: ERROR $z $tx $ty: $meldung" >> logging/errors.txt
    return 1
  fi
}
export -f render_tile

echo "$(date) jrender.jar: start ($(cat jrender.version), ${JRENDER_JOBS:-1} jobs)" >> logging/log.txt

# loop over all osm files in directory tmp
find tmp -maxdepth 1 -name "*.osm" -printf "%f\0" | sort -z \
  | xargs -0 -r -n 1 -P "${JRENDER_JOBS:-1}" bash -c 'render_tile "$0"'
status=$?

echo "$(date) jrender.jar: process is done (status $status)" >> logging/log.txt
[ "$status" -eq 0 ]
