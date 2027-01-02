#!/bin/sh
# rift-kernel-setup hands everything to Raye Linux's raye-kernel-setup:
# arguments, standard input, output and exit code. The switch itself is
# tested with raye-kernel-setup.
#
#   sh release/kernel/tests/test-rift-kernel-setup.sh
set -eu
here=$(cd "$(dirname "$0")" && pwd)
root=$(mktemp -d)
trap 'rm -rf "$root"' EXIT
mkdir -p "$root/usr/libexec"
cat > "$root/usr/libexec/raye-kernel-setup" <<'STUB'
#!/bin/sh
echo "$# $* $(cat)"
exit 2
STUB
chmod +x "$root/usr/libexec/raye-kernel-setup"
rc=0
out=$(echo secret | RAYE_KERNEL_TEST_ROOT=$root sh "$here/../rift-kernel-setup" status key) || rc=$?
[ "$out" = "2 status key secret" ] && [ "$rc" = 2 ] || { echo "FAIL: '$out' rc=$rc"; exit 1; }
echo "ok"
