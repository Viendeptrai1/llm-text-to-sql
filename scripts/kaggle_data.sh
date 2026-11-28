#!/usr/bin/env bash
# Assemble ViBIRD data on a Kaggle host from the private dataset:
#
#   phanvin/vits-bird     ViBIRD questions + BIRD dev/train databases
#
# Mount phanvin/vits-bird, then on the host:
#   source scripts/kaggle_data.sh                     # BIRD dev
#   WITH_BIRD_TRAIN=1 source scripts/kaggle_data.sh   # also BIRD train
#
# Databases are COPIED to local disk: queries read straight from /kaggle/input
# are so slow that 300 of 1534 ViBIRD dev gold queries hit the 30 s timeout
# (EX 80.4% instead of 99.9%). Question files are small and only linked.
#
# Each piece is found by a marker inside it rather than by a fixed path, since
# Kaggle's mount layout has changed over time.

DATA_DIR=${DATA_DIR:-/root/vits-data}
mkdir -p "$DATA_DIR"

parent_of() {  # folder containing the first file or folder named $1 under /kaggle/input
  local hit
  hit=$(find /kaggle/input -maxdepth 6 -name "$1" -print -quit 2>/dev/null)
  [ -n "$hit" ] && dirname "$hit"
}

ok=1
link() {  # link() <name> <marker>
  local src
  src=$(parent_of "$2") || { echo "kaggle_data: cannot find $2 (dataset not mounted?)" >&2; ok=0; return; }
  ln -sfn "$src" "$DATA_DIR/$1"
  echo "kaggle_data: $DATA_DIR/$1 -> $src"
}
copy() {  # copy() <name> <marker> <subfolder>...
  local src name=$1 marker=$2
  shift 2
  src=$(parent_of "$marker") || { echo "kaggle_data: cannot find $marker (dataset not mounted?)" >&2; ok=0; return; }
  mkdir -p "$DATA_DIR/$name"
  for sub in "$@"; do
    if [ -d "$DATA_DIR/$name/$sub" ]; then
      echo "kaggle_data: have $DATA_DIR/$name/$sub"
    else
      local t=$SECONDS
      cp -r "$src/$sub" "$DATA_DIR/$name/$sub.part" && mv "$DATA_DIR/$name/$sub.part" "$DATA_DIR/$name/$sub"
      echo "kaggle_data: copied $name/$sub in $((SECONDS - t)) s"
    fi
  done
}

[ -L "$DATA_DIR/bird" ] && rm "$DATA_DIR/bird"
link vibird vibird_dev.json
if [ "${WITH_BIRD_TRAIN:-0}" = 1 ]; then
  copy bird dev_databases dev_databases train_databases
else
  copy bird dev_databases dev_databases
fi

export VITS_DATA_DIR="$DATA_DIR"
[ "$ok" = 1 ] && echo "kaggle_data: VITS_DATA_DIR=$VITS_DATA_DIR"
