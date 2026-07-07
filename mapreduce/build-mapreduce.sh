#!/usr/bin/env bash
set -euo pipefail

if [ -z "${HADOOP_HOME:-}" ]; then
  echo "HADOOP_HOME is not set. Example: export HADOOP_HOME=/opt/hadoop" >&2
  exit 1
fi

ROOT_DIR="$(cd "$(dirname "$0")" && pwd)"
BUILD_DIR="$ROOT_DIR/build"
CLASS_DIR="$BUILD_DIR/classes"
JAR_FILE="$ROOT_DIR/energy-mr.jar"

rm -rf "$BUILD_DIR"
mkdir -p "$CLASS_DIR"

javac -encoding UTF-8 -classpath "$($HADOOP_HOME/bin/hadoop classpath)" \
  -d "$CLASS_DIR" \
  "$ROOT_DIR"/src/main/java/*.java

if [ -n "${MYSQL_CONNECTOR_JAR:-}" ]; then
  if [ ! -f "$MYSQL_CONNECTOR_JAR" ]; then
    echo "MYSQL_CONNECTOR_JAR does not exist: $MYSQL_CONNECTOR_JAR" >&2
    exit 1
  fi
  echo "Embedding MySQL connector: $MYSQL_CONNECTOR_JAR"
  (cd "$CLASS_DIR" && jar xf "$MYSQL_CONNECTOR_JAR")
  rm -f "$CLASS_DIR"/META-INF/*.SF "$CLASS_DIR"/META-INF/*.DSA "$CLASS_DIR"/META-INF/*.RSA
fi

jar cf "$JAR_FILE" -C "$CLASS_DIR" .
echo "Built $JAR_FILE"
