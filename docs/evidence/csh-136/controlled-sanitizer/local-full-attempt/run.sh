#!/bin/sh
set -eu
for entry in Makefile Dockerfile include src tests tools docs; do
  cp -R "/source/$entry" /work/
done
chown -R cshell:cshell /work
uname -a > /evidence/identity.txt
gcc --version >> /evidence/identity.txt
sha256sum tools/host-profile/test.c tests/host_utilities.py tests/host_permissions.py >> /evidence/identity.txt
export ASAN_OPTIONS=halt_on_error=1:detect_leaks=0 UBSAN_OPTIONS=halt_on_error=1
flags='-std=c99 -Wall -Wextra -Wpedantic -Wshadow -Werror -g -O1 -fsanitize=address,undefined -fno-omit-frame-pointer'
runuser -u cshell -- make clean > /evidence/controlled-build.log 2>&1
runuser -u cshell -- make -j2 cshell host-catalog-fixtures build/tests/host_utility_helper build/tests/host_printf_faults "CFLAGS=$flags" LDFLAGS=-fsanitize=address,undefined >> /evidence/controlled-build.log 2>&1
python3 tests/host_utilities.py ./cshell build/tests/host_utility_helper --path "/work/build/host-profile/bin:$(getconf PATH)" --locale-path /work/build/host-profile/locales --strict-gaps --boundaries --printf-faults build/tests/host_printf_faults --controlled-identities --sanitizer --record /evidence/controlled-utilities.json > /evidence/controlled-utilities.log 2>&1
python3 tests/host_permissions.py ./cshell --path "/work/build/host-profile/bin:$(getconf PATH)" --controlled-identities --sanitizer --record /evidence/controlled-permissions.json > /evidence/controlled-permissions.log 2>&1
cp build/host-profile/manifest.json /evidence/controlled-manifest.json
runuser -u cshell -- make clean > /evidence/unprivileged-full.log 2>&1
runuser -u cshell -- make -j2 test test-pty test-host-profile "CFLAGS=$flags" LDFLAGS=-fsanitize=address,undefined >> /evidence/unprivileged-full.log 2>&1
cp build/tests/host-profile-results.json /evidence/unprivileged-profile.json
cp build/tests/host-permissions-results.json /evidence/unprivileged-permissions.json
cp build/host-profile/manifest.json /evidence/unprivileged-manifest.json
echo 'All controlled and unprivileged sanitizer commands passed.'
