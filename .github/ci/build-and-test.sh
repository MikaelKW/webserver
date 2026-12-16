#!/bin/sh
# CI build and test steps. They run inside a container built from
# .github/ci/Dockerfile, with the source tree mounted read-only at /src and
# a writable directory at /out.
#
#   build-and-test.sh qa                 Build from git, install, run the QA
#                                        suite without and with TLS, and check
#                                        the Python tools and cherokee-admin.
#                                        $CONFIGURE_FLAGS is passed to
#                                        configure.
#   build-and-test.sh dist               Make a release tarball in /out.
#   build-and-test.sh tarball [OPTIONS]  Build the tarball in /out in and out
#                                        of the source tree, with configure
#                                        OPTIONS.

set -eu

work=$HOME/ci
inst=$work/inst
status=0

fail () {
	echo "FAILED: $*"
	status=1
}

# Run a build step quietly, showing its output only if it fails
quiet () {
	log=$1; shift
	if ! "$@" > "$log" 2>&1; then
		tail -n 80 "$log"
		echo "FAILED: $*"
		exit 1
	fi
}

build_from_git () {
	mkdir -p "$work"
	cp -R /src "$work/src"
	cd "$work/src"
	# shellcheck disable=SC2086
	quiet autogen.log ./autogen.sh --prefix="$inst" --sysconfdir="$inst/etc" \
		--localstatedir="$inst/var" ${CONFIGURE_FLAGS:-}
	# The configuration summary
	sed -n '/^=====/,/^=====/p' autogen.log
	quiet make.log make -j"$(nproc)"
	echo "Compiler warnings: $(grep -c 'warning:' make.log || true)"
	grep 'warning:' make.log | sort -u || true
}

run_qa () {
	name=$1; shift
	rc=0
	(cd "$work/src/qa" && timeout 1800 "$py" run-tests.py "$@") \
		> "$work/qa-$name.log" 2>&1 || rc=$?
	ok=$(grep -c ': *Success' "$work/qa-$name.log" || true)
	bad=$(grep -cE ': *Failed|Couldn.t connect' "$work/qa-$name.log" || true)
	echo "QA $name: $ok passed, $bad failed, exit status $rc"
	if [ "$rc" != 0 ] || [ "$bad" != 0 ] || [ "$ok" = 0 ]; then
		grep -E ': *Failed|Couldn.t connect' "$work/qa-$name.log" || true
		tail -n 60 "$work/qa-$name.log"
		fail "QA $name"
	fi
}

check_tools () {
	# The configuration upgrade described in doc/basics_upgrade.txt. The
	# sample configuration has no version, so it is upgraded.
	cp "$inst/etc/cherokee/cherokee.conf" "$work/upgrade.conf"
	if "$py" "$inst/share/cherokee/admin/upgrade_config.py" "$work/upgrade.conf" &&
	   grep -q '^config!version' "$work/upgrade.conf"; then
		echo "upgrade_config.py: OK"
	else
		fail "upgrade_config.py"
	fi

	# The installed Python commands start, under the configured
	# interpreter and, where Python 3 is installed, through their
	# first line
	for run in "$py" ""; do
		if [ -z "$run" ] && ! command -v python3 >/dev/null; then
			continue
		fi
		for cmd in "cherokee-tweak -h" "cherokee-admin-launcher --help"; do
			# shellcheck disable=SC2086
			if PATH="$inst/sbin:$PATH" $run "$inst/bin/"$cmd > "$work/cmd.log" 2>&1 &&
			   ! grep -q Traceback "$work/cmd.log"; then
				echo "${run:-direct}: $cmd: OK"
			else
				cat "$work/cmd.log"
				fail "${run:-direct}: $cmd"
			fi
		done
	done
}

check_admin () {
	# Start cherokee-admin without authentication and load its main page
	# and every page it links to
	cp "$inst/etc/cherokee/cherokee.conf" "$work/admin.conf"
	"$inst/sbin/cherokee-admin" -u -b127.0.0.1 -p9090 -C "$work/admin.conf" \
		> "$work/admin.log" 2>&1 &
	admin=$!
	"$py" - <<'PY' || fail "cherokee-admin pages"
from __future__ import print_function
import re, sys, time
try:
    from urllib.request import urlopen
    from urllib.error import HTTPError
except ImportError:
    from urllib2 import urlopen, HTTPError

base = 'http://127.0.0.1:9090'
for i in range(60):
    try:
        index = urlopen(base + '/').read().decode('utf-8', 'replace')
        break
    except Exception:
        time.sleep(1)
else:
    sys.exit('cherokee-admin did not answer')

links = sorted(set(re.findall(r'href="(/[^"#?]*)"', index)))
links = [l for l in links if l != '/' and not l.startswith('/static/')]
bad = 0
for link in ['/'] + links:
    try:
        code = urlopen(base + link).getcode()
    except HTTPError as e:
        code = e.code
    print('cherokee-admin: %s %s' % (code, link))
    if code != 200:
        bad += 1
if not links or bad:
    sys.exit('cherokee-admin: %d of %d pages failed' % (bad, len(links) + 1))
PY
	kill "$admin" 2>/dev/null || true
	wait "$admin" 2>/dev/null || true
	if grep -q Traceback "$work/admin.log"; then
		cat "$work/admin.log"
		fail "cherokee-admin log has a traceback"
	fi
}

case "${1:-}" in
qa)
	build_from_git
	py=$(sed -n 's/^PYTHON = //p' Makefile)
	echo "Python: $py ($("$py" -V 2>&1))"
	quiet install.log make install
	"$inst/sbin/cherokee" -i
	run_qa plain
	quiet "$work/ssl-keys.log" make -C qa ssl-keys/set-1.pem
	run_qa tls -s
	check_tools
	check_admin
	;;
dist)
	build_from_git
	quiet dist.log make dist
	cp cherokee-*.tar.gz /out/
	ls -l /out
	;;
tarball)
	shift
	if [ "$*" = "--without-python" ]; then
		for p in python3 python python2; do
			if command -v "$p" >/dev/null; then
				echo "FAILED: $p is installed in this image"
				exit 1
			fi
		done
	fi
	mkdir -p "$work/in-tree" "$work/out-of-tree/build"
	for dir in in-tree out-of-tree; do
		tar -xzf /out/cherokee-*.tar.gz -C "$work/$dir"
	done
	cd "$work/in-tree"/cherokee-*
	quiet "$work/configure-in.log" ./configure --prefix="$work/inst-in" "$@"
	quiet "$work/make-in.log" make -j"$(nproc)"
	quiet "$work/install-in.log" make install
	quiet "$work/ssl-keys.log" make -C qa ssl-keys/set-1.pem
	"$work/inst-in/sbin/cherokee" -i
	cd "$work/out-of-tree/build"
	quiet "$work/configure-out.log" ../cherokee-*/configure --prefix="$work/inst-in" "$@"
	quiet "$work/make-out.log" make -j"$(nproc)"
	quiet "$work/install-out.log" make install DESTDIR="$work/inst-out"
	(cd "$work/inst-in" && find . -type f | sort) > "$work/files-in"
	(cd "$work/inst-out/$work/inst-in" && find . -type f | sort) > "$work/files-out"
	if cmp -s "$work/files-in" "$work/files-out"; then
		echo "In and out of tree: the same $(wc -l < "$work/files-in") files installed"
	else
		diff "$work/files-in" "$work/files-out" || true
		fail "in-tree and out-of-tree installs differ"
	fi
	;;
*)
	echo "Usage: $0 qa | dist | tarball [CONFIGURE OPTIONS]"
	exit 2
	;;
esac

exit $status
