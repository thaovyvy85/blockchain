#!/bin/bash
# usage: runv.sh <mythril version from pk/> <timeout> <tag>
v=$1; t=$2; tag=$3; W=$(dirname $0); s=$(date +%s)
docker run --rm -v $W/pk:/pk:ro -v $W/ubank:/w --user root --entrypoint bash ${BASE:-smartbugs/mythril:0.24.8} -c \
 "pip install -q --no-deps --no-build-isolation /pk/mythril-$v.tar.gz >/tmp/pip.log 2>&1 || { cat /tmp/pip.log; exit 9; }; myth version; myth analyze -f /w/U_BANK.bin -o json --execution-timeout $t > /w/out_$tag.json" > $W/ubank/err_$tag.txt 2>&1
echo "exit=$? secs=$(( $(date +%s)-s ))" >> $W/ubank/err_$tag.txt
