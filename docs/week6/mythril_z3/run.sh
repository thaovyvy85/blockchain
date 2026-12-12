#!/bin/bash
# usage: run.sh <version> <dir> <bin> <timeout> <tag> [extra myth args...]
v=$1; d=$2; b=$3; t=$4; tag=$5; shift 5
s=$(date +%s)
docker run --rm -v $d:/w --entrypoint myth smartbugs/mythril:$v analyze -f /w/$b -o json --execution-timeout $t "$@" > $d/out_${tag}.json 2> $d/err_${tag}.txt
echo "exit=$? secs=$(( $(date +%s)-s ))" >> $d/err_${tag}.txt
