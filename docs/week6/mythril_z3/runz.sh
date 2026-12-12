#!/bin/bash
# usage: runz.sh <image> <z3 version> <tag>
img=$1; z=$2; tag=$3; W=$(dirname $0); s=$(date +%s)
docker run --rm -v $W/pk:/pk:ro -v ${D:-$W/ubank}:/w --user root --entrypoint bash $img -c \
 "pip install -q --no-deps /pk/z3_solver-$z-*.whl 2>/dev/null; python3 -c 'import z3;print(z3.get_version_string())'; myth version; myth analyze -f /w/${BIN:-U_BANK.bin} -o json --execution-timeout 900 > /w/out_$tag.json" > ${D:-$W/ubank}/err_$tag.txt 2>&1
echo "exit=$? secs=$(( $(date +%s)-s ))" >> ${D:-$W/ubank}/err_$tag.txt
