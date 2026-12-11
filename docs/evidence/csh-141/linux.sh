#!/bin/sh
# Run from the repository root. Reuse the pinned predecessor's built providers;
# mount current inputs read-only and rebuild changed source with Linux tools.
set -eu
image=${CSH141_BASE_IMAGE:-cshell-test:csh-119}
mkdir -p build/csh141-linux build/csh141-validation
docker image inspect "$image" > "${CSH141_IMAGE_RECORD:-build/csh141-validation/linux-image.json}"
docker run --name "${CSH141_CONTAINER_NAME:-cshell-csh141-validation}" --init \
  --tmpfs /tmp:rw,exec,nosuid,size=512m \
  --tmpfs /work/build/tests:rw,exec,nosuid,size=512m,uid=10001,gid=10001 \
  --mount "type=bind,src=$PWD/src,dst=/work/src,readonly" \
  --mount "type=bind,src=$PWD/include,dst=/work/include,readonly" \
  --mount "type=bind,src=$PWD/tools,dst=/work/tools,readonly" \
  --mount "type=bind,src=$PWD/tests,dst=/work/tests,readonly" \
  --mount "type=bind,src=$PWD/docs,dst=/work/docs,readonly" \
  --mount "type=bind,src=$PWD/Makefile,dst=/work/Makefile,readonly" \
  --mount "type=bind,src=$PWD/build/csh141-linux,dst=/work/build/csh141-validation" \
  "$image" python3 "${CSH141_VALIDATION_SCRIPT:-docs/evidence/csh-141/validate.py}" linux
