#!/usr/bin/env bash
# One run from this Mac: rent, upload, measure, copy back, verify, delete. MODE=direct runs the direct prefill check.
#   bash rent_run.sh <name> A100|H100|H200 <data center> [more data centers to try]
# The machine is deleted only after its archive matches, or when it produced none. Otherwise it is kept and reported.
set -uo pipefail
NAME=$1; DEVICE=$2; shift 2
cd "$(dirname "$0")"
R=/opt/homebrew/bin/runpodctl; LOG=rental-logs; MODE=${MODE:-full}
OUT=results; [ "$MODE" = direct ] && OUT=direct; [ "$MODE" = round2 ] && OUT=round2
mkdir -p $LOG $OUT
case $DEVICE in A100) GPU="NVIDIA A100-SXM4-80GB";; H100) GPU="NVIDIA H100 80GB HBM3";; H200) GPU="NVIDIA H200";; *) echo "bad device"; exit 2;; esac
say() { echo "$(date -u +%H:%M:%S) $NAME: $*"; }
field() { python3 -c "import json,sys; d=json.load(sys.stdin); print(d$1)" 2>/dev/null; }
pod_id() { $R pod list 2>/dev/null | python3 -c "import json,sys; print(next((p['id'] for p in json.load(sys.stdin) if p['name']=='$NAME'),''))" 2>/dev/null; }
delete() {
  local l
  for _ in $(seq 60); do
    $R pod delete "$ID" >/dev/null 2>&1
    l=$($R pod list 2>/dev/null) && [ "${l:0:1}" = "[" ] && ! echo "$l" | grep -q "$ID" && { say "machine deleted"; return 0; }
    sleep 20
  done
  say "WARNING: could not confirm deletion of $ID"; return 1
}
[ -z "$(pod_id)" ] || { say "a machine with this name already exists"; exit 1; }
BALANCE=$($R user 2>/dev/null | field "['clientBalance']")
python3 -c "import sys; sys.exit(0 if float('${BALANCE:-0}') >= 8 else 1)" || { say "balance ${BALANCE:-unknown} is too low to start"; exit 1; }

ID=
for DC in "$@"; do
  $R pod create --name "$NAME" --image runpod/pytorch:2.4.0-py3.11-cuda12.4.1-devel-ubuntu22.04 --gpu-id "$GPU" --gpu-count 1 \
    --cloud-type SECURE --container-disk-in-gb 80 --min-cuda-version 12.4 --ports 22/tcp --data-center-ids "$DC" \
    --wait --wait-timeout 8m > "$LOG/$NAME-pod.json" 2> "$LOG/$NAME-pod.err"
  OK=$?; ID=$(pod_id)
  [ $OK = 0 ] && [ -n "$ID" ] && break
  say "no usable machine in $DC: $(tail -1 "$LOG/$NAME-pod.err" | cut -c1-160)"
  [ -n "$ID" ] && delete; ID=
done
[ -n "$ID" ] || { say "FAILED: nothing available"; exit 1; }
IP=$(field "['ssh']['ip']" < "$LOG/$NAME-pod.json"); PORT=$(field "['ssh']['port']" < "$LOG/$NAME-pod.json")
say "rented $ID in $DC at \$$(field "['costPerHr']" < "$LOG/$NAME-pod.json") an hour"
START=$(date +%s)
pod() { ssh -i ~/.runpod/ssh/runpodctl-ssh-key -o IdentitiesOnly=yes -o StrictHostKeyChecking=accept-new -o LogLevel=ERROR \
  -o UserKnownHostsFile="$LOG/$NAME-hosts" -o ConnectTimeout=20 -o ServerAliveInterval=20 -o ServerAliveCountMax=3 -p "$PORT" "root@$IP" "$@"; }

UP=0
for _ in 1 2 3 4 5; do
  COPYFILE_DISABLE=1 tar --no-xattrs --exclude __pycache__ --exclude .pytest_cache --exclude tables --exclude results --exclude direct --exclude round2 --exclude rental-logs --exclude '._*' -czf - -C .. inferdes-timing \
    | pod 'cd /root && tar -xzf - --no-same-owner && cd inferdes-timing && sha256sum --quiet -c frozen/SHA256SUMS frozen2/SHA256SUMS' && { UP=1; break; }
  sleep 10
done
[ $UP = 1 ] || { say "FAILED: upload"; delete; exit 1; }
pod 'cd /root/inferdes-timing && { [ -e /root/run.log ] || (GPU_PROVIDER=runpod setsid nohup bash -c "bash pod_run.sh '"$DEVICE $MODE"'; echo RUN_EXIT \$?" > /root/run.log 2>&1 < /dev/null &); }'
say "started"

# Lost connections are retried. Two hours is far beyond a normal run of about 40 minutes.
SEEN=0
while :; do
  T=$(pod 'grep -aoE "RUN_EXIT [0-9]+|== measuring (grid|short)|async .* done" /root/run.log | tail -1' 2>/dev/null)
  case $T in RUN_EXIT*) break;; *grid*|*short*|async*) [ $SEEN = 0 ] && { say "board accepted, measuring"; SEEN=1; };; esac
  [ $(( $(date +%s) - START )) -gt 7200 ] && { say "over two hours, collecting what exists"; break; }
  sleep 20
done
pod 'cat /root/run.log' > "$LOG/$NAME-run.log"
A=$(pod 'cd /root/inferdes-timing/results 2>/dev/null && ls *.tar.gz 2>/dev/null | head -1'); RC=$?
if [ $RC = 255 ]; then say "KEPT $ID: cannot reach it"; exit 1; fi
if [ -z "$A" ]; then say "NO RESULTS: $(tr '\r' '\n' < "$LOG/$NAME-run.log" | grep -A3 'DO NOT USE' | tail -2 | tr '\n' ' ') ${T:-}"; delete; exit 1; fi
for _ in 1 2 3 4 5; do
  pod "cat /root/inferdes-timing/results/$A" > "$OUT/$A.part"
  W=$(pod "sha256sum /root/inferdes-timing/results/$A" | cut -d' ' -f1); G=$(shasum -a 256 "$OUT/$A.part" | cut -d' ' -f1)
  if [ -n "$W" ] && [ "$W" = "$G" ]; then
    mv "$OUT/$A.part" "$OUT/$A"; say "copied and verified $A, $T"; delete
    say "took $(( ($(date +%s) - START) / 60 )) minutes"; [ "$T" = "RUN_EXIT 0" ]; exit $?
  fi
  sleep 10
done
say "KEPT $ID: the copy did not match"; exit 1
