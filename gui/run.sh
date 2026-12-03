#!/usr/bin/env bash
set -e
cd "$(dirname "$0")"
if [ ! -f out/seqall/ui/Main.class ]; then
  mkdir -p out
  javac -d out src/seqall/ui/*.java
fi
java -cp out seqall.ui.Main