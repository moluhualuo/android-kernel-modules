#!/system/bin/sh
# gate-ladder.sh — 逐层定位 insmod 失败点（每层失败即停，保留 dmesg 原文）
# usage: su -c 'sh /data/local/tmp/gate-ladder.sh'
D=/data/local/tmp
LOG=$D/gate-ladder.log
: > "$LOG"

log() { echo "$@" | tee -a "$LOG"; }

probe() {
    mod=$1; shift
    dmesg -c >/dev/null 2>&1
    out=$(insmod "$D/$mod.ko" "$@" 2>&1); rc=$?
    log "### $mod rc=$rc ${out:+msg=$out}"
    dmesg | tail -10 | tee -a "$LOG"
    if [ $rc -ne 0 ]; then
        log "STOP at $mod (rc=$rc)"
        log "TAINTED=$(cat /proc/sys/kernel/tainted 2>/dev/null)"
        exit $rc
    fi
    log "OK $mod"
}

log "uname=$(uname -r)"
log "tainted_before=$(cat /proc/sys/kernel/tainted 2>/dev/null)"
log "selinux=$(getenforce 2>/dev/null)"
log "sig_enforce=$(cat /sys/module/module/parameters/sig_enforce 2>/dev/null)"
log "modules_before=$(wc -l < /proc/modules)"

log "--- L0 hello (only module_layout) ---"
probe hello

log "--- L1 hello_misc (misc_register/kobject/param_ops) ---"
probe hello_misc

log "--- L2 modhide (register_kprobe) ---"
probe modhide

log "--- L3 mstd (full) ---"
probe mstd hide_on_load=1 scrub_on_hide=1 devname=mstd

log "--- state ---"
lsmod | grep -E 'hello|hello_misc|modhide|mstd' | tee -a "$LOG"
ls -d /sys/module/hello /sys/module/hello_misc /sys/module/modhide /sys/module/mstd 2>/dev/null | tee -a "$LOG"
ls -l /dev/modhide /dev/mstd 2>/dev/null | tee -a "$LOG"
log "TAINTED_AFTER=$(cat /proc/sys/kernel/tainted 2>/dev/null)"