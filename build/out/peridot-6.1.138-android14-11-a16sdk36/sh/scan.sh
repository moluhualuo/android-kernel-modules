#!/system/bin/sh
# scan.sh - scan a process's rw memory regions for an int32 value (little-endian)
# via the mstd kernel module. Run as root on the device.
#
# usage: sh scan.sh <PID> <VALUE> [DEV]
#   PID    target process id
#   VALUE  integer to find, decimal or 0x-prefixed (interpreted as int32)
#   DEV    misc device, default /dev/mstd
#
# Each appmemctl call opens, binds, reads one <=64KB chunk and closes, so a
# full scan of ~500MB of rw memory takes a few minutes. Narrow the range by
# scanning one maps line when you can: sh scan.sh PID VALUE   # full rw scan
CTL=${CTL:-/data/local/tmp/appmemctl}
PID=$1
VALUE=$2
DEV=${3:-/dev/mstd}
CHUNK=65536

[ -n "$PID" ] && [ -n "$VALUE" ] || { echo "usage: $0 PID VALUE [DEV]" >&2; exit 2; }

# int32 -> little-endian hex byte string: 5432 (0x00001538) -> "38150000"
v=$(printf '%08x' "$VALUE")
LE=$(printf '%s' "$v" | awk '{s=""; for(i=length($0);i>=1;i-=2) s=s substr($0,i-1,2); print s}')

total=0
hits=0
awk '$2 ~ /^rw/ {n=split($1,a,"-"); print a[1], a[2]}' "/proc/$PID/maps" |
while read -r s e; do
	sz=$(( 16#$e - 16#$s ))
	off=0
	while [ "$off" -lt "$sz" ]; do
		n=$CHUNK
		[ $(( off + n )) -gt "$sz" ] && n=$(( sz - off ))
		addr=$(( 16#$s + off ))
		hex=$("$CTL" -d "$DEV" "$PID" read "$addr" "$n" 2>/dev/null)
		if [ -n "$hex" ]; then
			total=$(( total + n ))
			# grep -b reports byte offset in the hex string; /2 = memory offset
			echo "$hex" | grep -b -o "$LE" | while IFS=: read -r bo _; do
				hits=$(( hits + 1 ))
				printf 'FOUND 0x%x  (maps %s-%s +0x%x)\n' \
					$(( addr + bo / 2 )) "$s" "$e" $(( off + bo / 2 ))
			done
		fi
		off=$(( off + n ))
	done
done
echo "scan done (rw regions of pid $PID, value $VALUE)"
