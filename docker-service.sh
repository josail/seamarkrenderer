#!/bin/bash
# Info:DE
# Baut und startet den Container "seamark_renderer" (Aufruf im Ordner seamarkrenderer, auf servb mit sudo).
# build: Image mit dem aktuellen Stand von PLUGINS_BRANCH (jrender) und RENDERER_BRANCH (jsearch) bauen; update: jsearch + jrender auf volumes/osm/xapi.osm;
# render: nur jrender auf die .osm-Dateien in tmp. Mit [name] nutzen update/render eigene Ordner volumes/tmp_<name>,
# tiles_<name> und logging_<name>, sonst volumes/tmp, tiles, logging. JOBS=n: gleichzeitige jrender-Prozesse.
#
# Info:EN
# Builds and starts the container "seamark_renderer" (call in the directory seamarkrenderer, on servb with sudo).
# build: build the image from the current state of PLUGINS_BRANCH (jrender) and RENDERER_BRANCH (jsearch); update: jsearch + jrender on volumes/osm/xapi.osm;
# render: jrender only on the .osm files in tmp. With [name] update/render use their own directories
# volumes/tmp_<name>, tiles_<name> and logging_<name>, otherwise volumes/tmp, tiles, logging. JOBS=n: parallel jrender.

cd "$(dirname "$0")" || exit 1

IMAGE_NAME="seamark_renderer"
PLUGINS_REPO="${PLUGINS_REPO:-https://github.com/josail/josm-plugins.git}"
PLUGINS_BRANCH="${PLUGINS_BRANCH:-jrender-INT1_J_N}"
RENDERER_REPO="${RENDERER_REPO:-https://github.com/josail/renderer.git}"
RENDERER_BRANCH="${RENDERER_BRANCH:-jsearch-large-areas}"
JOBS="${JOBS:-$(nproc)}"

NAME="$2"
if [[ -n "$NAME" && ! "$NAME" =~ ^[A-Za-z0-9_.-]+$ ]]; then
  echo "invalid name: $NAME" >&2
  exit 1
fi
SUFFIX="${NAME:+_$NAME}"
CONTAINER_NAME="$IMAGE_NAME$SUFFIX"

# the files belong to the calling user, also when called with sudo
RUN_UID="${SUDO_UID:-$(id -u)}"
RUN_GID="${SUDO_GID:-$(id -g)}"

VOLUMES=$(pwd)/volumes
RUN_OPTS=(--rm --name "$CONTAINER_NAME" --user "$RUN_UID:$RUN_GID" -e "JRENDER_JOBS=$JOBS"
          -v "$VOLUMES/tmp$SUFFIX:/workspace/tmp"
          -v "$VOLUMES/tiles$SUFFIX:/workspace/tiles"
          -v "$VOLUMES/osm:/workspace/osm"
          -v "$VOLUMES/logging$SUFFIX:/workspace/logging"
          -v "$VOLUMES/query:/workspace/query")

prepare() {
  # docker would create missing directories as root
  install -d -o "$RUN_UID" -g "$RUN_GID" "$VOLUMES"/{tmp,tiles,logging}"$SUFFIX" "$VOLUMES/osm"
}

set -x

case "$1" in
  start)
    prepare
    docker run --detach "${RUN_OPTS[@]}" "$IMAGE_NAME" run
  ;;
  stop)
    docker container kill "$CONTAINER_NAME"
  ;;
  restart|force-reload)
    docker container kill "$CONTAINER_NAME"
    sleep 1
    prepare
    docker run --detach "${RUN_OPTS[@]}" "$IMAGE_NAME" run
  ;;
  build)
    COMMIT=$(git ls-remote "$PLUGINS_REPO" "refs/heads/$PLUGINS_BRANCH" | cut -f1)
    if [ -z "$COMMIT" ]; then
      echo "branch $PLUGINS_BRANCH not found in $PLUGINS_REPO" >&2
      exit 1
    fi
    RCOMMIT=$(git ls-remote "$RENDERER_REPO" "refs/heads/$RENDERER_BRANCH" | cut -f1)
    if [ -z "$RCOMMIT" ]; then
      echo "branch $RENDERER_BRANCH not found in $RENDERER_REPO" >&2
      exit 1
    fi
    docker build -t "$IMAGE_NAME" --build-arg "PLUGINS_REPO=$PLUGINS_REPO" \
      --build-arg "PLUGINS_BRANCH=$PLUGINS_BRANCH" --build-arg "PLUGINS_COMMIT=$COMMIT" \
      --build-arg "RENDERER_REPO=$RENDERER_REPO" --build-arg "RENDERER_BRANCH=$RENDERER_BRANCH" \
      --build-arg "RENDERER_COMMIT=$RCOMMIT" ./Docker
  ;;
  connect)
    docker exec -i -t "$CONTAINER_NAME" /bin/bash
  ;;
  update)
    prepare
    # first run: an empty world.osm makes jsearch treat all objects as new
    [ -e "$VOLUMES/osm/world.osm" ] || install -o "$RUN_UID" -g "$RUN_GID" -m 664 /dev/null "$VOLUMES/osm/world.osm"
    docker run "${RUN_OPTS[@]}" "$IMAGE_NAME" update
  ;;
  render)
    prepare
    docker run "${RUN_OPTS[@]}" "$IMAGE_NAME" render
  ;;
  *)
    echo "Usage: docker-service.sh {build|start|stop|restart|connect|update|render} [name]" >&2
    exit 1
  ;;
esac
