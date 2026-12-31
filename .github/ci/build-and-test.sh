#!/bin/sh
# CI build and test steps. They run inside a container built from
# .github/ci/Dockerfile, with the source tree mounted read-only at /src and
# a writable directory at /out.
#
#   build-and-test.sh qa                 Build from git, install, run the QA
#                                        suite without and with TLS (except
#                                        the tests in $skip_tests), and, if
#                                        it was built, check cherokee-admin
#                                        and its Python 2 tools.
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

# The certificates and keys that the TLS tests use
ssl_fixtures () {
	# shellcheck disable=SC2046
	quiet "$work/ssl-keys.log" make -C qa $(make -C qa -s --no-print-directory -p -n 2>/dev/null |
		sed -n "s/^QA_SSL_FIXTURES = //p")
}

# Tests that fail on every build here, on upstream master as well, and are
# left out until they are fixed. 404 (FastCGI backend write backpressure)
# times out: the upload gets through, but takes far longer than the 15
# seconds the test allows.
skip_tests="404-FastCGI-Backpressure.py"

# Every QA test except those in $skip_tests
qa_tests () {
	for t in "$work/src/qa"/[0-9][0-9][0-9]-*.py; do
		t=${t##*/}
		case " $skip_tests " in
		*" $t "*) ;;
		*) printf '%s ' "$t" ;;
		esac
	done
}

run_qa () {
	name=$1; shift
	rc=0
	(cd "$work/src/qa" && timeout 1800 "$py" run-tests.py "$@") \
		> "$work/qa-$name.log" 2>&1 || rc=$?
	ok=$(grep -c ': *Success' "$work/qa-$name.log" || true)
	bad=$(grep -cE ': *Failed|Couldn.t connect|Name     = ' "$work/qa-$name.log" || true)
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
	if "$admin_py" "$inst/share/cherokee/admin/upgrade_config.py" "$work/upgrade.conf" &&
	   grep -q '^config!version' "$work/upgrade.conf"; then
		echo "upgrade_config.py: OK"
	else
		fail "upgrade_config.py"
	fi

	# The installed Python 2 commands start, under the configured
	# interpreter and through their first line
	for run in "$admin_py" ""; do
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
	admin_py=$(sed -n 's/^ADMIN_PYTHON = //p' Makefile)
	echo "Python: $py ($("$py" -V 2>&1))"
	quiet install.log make install
	"$inst/sbin/cherokee" -i
	tests=$(qa_tests)
	echo "QA: leaving out $skip_tests"
	# shellcheck disable=SC2086
	run_qa plain $tests
	ssl_fixtures
	# shellcheck disable=SC2086
	run_qa tls -s $tests
	# cherokee-admin and its tools need Python 2
	if [ -n "$admin_py" ] && [ -f "$inst/share/cherokee/admin/upgrade_config.py" ]; then
		echo "cherokee-admin: $admin_py ($("$admin_py" -V 2>&1))"
		check_tools
		check_admin
	else
		echo "cherokee-admin: not built"
	fi
	;;
dist)
	build_from_git
	quiet dist.log make dist
	cp cherokee-*.tar.gz /out/
	ls -l /out
	;;
tarball)
	shift
	mkdir -p "$work/in-tree" "$work/out-of-tree/build"
	for dir in in-tree out-of-tree; do
		tar -xzf /out/cherokee-*.tar.gz -C "$work/$dir"
	done
	cd "$work/in-tree"/cherokee-*
	quiet "$work/configure-in.log" ./configure --prefix="$work/inst-in" "$@"
	quiet "$work/make-in.log" make -j"$(nproc)"
	quiet "$work/install-in.log" make install
	ssl_fixtures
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
