#!/system/bin/sh
# scanr.sh - randomized read-only memory scan for an int32 value via mstd.
#
# Why randomized: a fixed 64KB stride with no delay is a perfectly periodic
# access pattern. A game that measures frame-time jitter or samples its own
# /proc/self/statm between frames can see it. This version:
#   - varies chunk size 16K..64K
#   - sleeps a random 1..30 ms between chunks
#   - randomizes region order
#   - never writes (writes break COW pages: observable via Private_Dirty)
#
# usage: sh scanr.sh <PID> <VALUE> [DEV]
set -u

CTL=${CTL:-/data/local/tmp/appmemctl}
PID=$1
VALUE=$2
DEV=${3:-/dev/mstd}

[ -n "$PID" ] && [ -n "$VALUE" ] || { echo "usage: $0 PID VALUE [DEV]" >&2; exit 2; }

# int32 little-endian hex byte string
v=$(printf '%08x' "$VALUE")
LE=$(printf '%s' "$v" | awk '{s=""; for(i=length($0);i>=1;i-=2) s=s substr($0,i-1,2); print s}')

rnd() {  # rnd MAX -> 0..MAX-1
	m=$(($1))
	[ "$m" -le 1 ] && { echo 0; return; }
	awk -v m="$m" 'BEGIN{srand(); printf "%d\n", int(rand()*m)}'
}

# rw regions, shuffled
awk '$2 ~ /^rw/ {n=split($1,a,"-"); print a[1], a[2]}' "/proc/$PID/maps" \
	| awk 'BEGIN{srand()} {print rand(), $0}' | sort -n | cut -d' ' -f2- \
	| while read -r s e; do
	sz=$(( 16#$e - 16#$s ))
	off=0
	while [ "$off" -lt "$sz" ]; do
		n=$(( 16384 + $(rnd 49152) ))
		[ $(( off + n )) -gt "$sz" ] && n=$(( sz - off ))
		addr=$(( 16#$s + off ))
		hex=$("$CTL" -d "$DEV" "$PID" read "$addr" "$n" 2>/dev/null)
		if [ -n "$hex" ]; then
			echo "$hex" | grep -b -o "$LE" | while IFS=: read -r bo _; do
				printf 'FOUND 0x%x  (maps %s-%s +0x%x)\n' \
					$(( addr + bo / 2 )) "$s" "$e" $(( off + bo / 2 ))
			done
		fi
		off=$(( off + n ))
		sleep 0.0$(( $(rnd 3) + 1 ))    # ~1..30 ms; busybox sleep takes decimals
	done
done
