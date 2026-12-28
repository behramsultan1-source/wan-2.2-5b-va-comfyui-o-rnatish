#!/bin/bash
# redo.sh FULL WORK PY : re-render frames with a black wall, in short fresh processes, until none are left
cd "$(dirname "$0")"; F=$1; W=$2; PY=$3; mkdir -p $W/bad $W/new
for pass in 1 2 3; do
  L=$($PY badframes.py $F | sed -n 2p | tr -d '[],'); [ -z "$L" ] && break
  echo "pass $pass: $(echo $L | wc -w) frames"
  echo $L | xargs -n 10 | while read -r c; do
    T=$(for f in $c; do $PY -c "print($f/24)"; done | paste -sd,)
    RES=576x1024 SPP=9 $PY -W ignore film.py $W/new "$T" </dev/null >>$W/redo.log 2>&1
    $PY -W ignore chk.py $W/new
    for f in $c; do n=$(printf %04d $f); [ -f $W/new/$n.jpg ] && { cp -n $F/$n.jpg $W/bad/; mv $W/new/$n.jpg $F/$n.jpg; }; done
  done
done
$PY badframes.py $F
