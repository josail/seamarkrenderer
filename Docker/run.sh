#!/bin/sh
# Info:DE
# Startpunkt des Containers (ENTRYPOINT im dockerfile), aufgerufen über docker-service.sh.
# run: Container nur offen halten; update: jsearch und jrender (update.sh); render: nur jrender für tmp/*.osm.
#
# Info:EN
# Entry point of the container (ENTRYPOINT in the dockerfile), called via docker-service.sh.
# run: just keep the container alive; update: jsearch and jrender (update.sh); render: jrender only for tmp/*.osm.

if [ "$#" -ne 1 ]; then
    echo "usage: <run|update|render>"
    echo "commands:"
    echo "    run:     just start container (for debugging purposes)"
    echo "    update : start update procedure (jsearch and jrender)"
    echo "    render : render the osm files in tmp/ only (jrender)"
    echo ""
    exit 1
fi

cd /workspace || exit 1

case "$1" in
  run)
    while :
      do
        sleep 1
      done
  ;;
  update)
    exec update.sh
  ;;
  render)
    exec jrender.sh
  ;;
esac

echo "unknown command: $1" >&2
exit 1
