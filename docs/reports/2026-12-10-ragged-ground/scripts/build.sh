#!/bin/zsh
# usage: build.sh REPO OUTDIR  -> scratch build + share folder
set -e
REPO=$1; W=$2
PY=${PY:-python}
mkdir -p $W/share/campus
cd $REPO
$PY tools/gen_campus.py --world $W/campus.sdf --no-cart --truth-json $W/truth.json --ground-model-out $W/models \
  --levels-out $W/levels.npz --route-json $W/route.json --graph $W/pnw_hammond.geojson --map $W/map.png > $W/gen.log 2>&1
ln -sf $W/levels.npz $W/share/campus/levels.npz
ln -sf $W/truth.json $W/share/campus/truth.json
ln -sf $W/pnw_hammond.geojson $W/share/campus/pnw_hammond.geojson
ln -sf $W/route.json $W/share/campus/route_sulb_calumet.json
ln -sfn $W/models $W/share/models
echo built $W
