#!/bin/sh
# Run from the repository root. Reuse the pinned predecessor's built providers;
# mount current inputs read-only and rebuild changed source with Linux tools.
set -eu
image=${CSH142_BASE_IMAGE:-cshell-test:csh-119}
mkdir -p build/csh142-linux build/csh142-validation
docker image inspect "$image" > "${CSH142_IMAGE_RECORD:-build/csh142-validation/linux-image.json}"
docker run --name "${CSH142_CONTAINER_NAME:-cshell-csh142-validation}" --init \
  --tmpfs /tmp:rw,exec,nosuid,size=512m \
  --tmpfs /work/build/tests:rw,exec,nosuid,size=512m,uid=10001,gid=10001 \
  --mount "type=bind,src=$PWD/src,dst=/work/src,readonly" \
  --mount "type=bind,src=$PWD/include,dst=/work/include,readonly" \
  --mount "type=bind,src=$PWD/tools,dst=/work/tools,readonly" \
  --mount "type=bind,src=$PWD/tests,dst=/work/tests,readonly" \
  --mount "type=bind,src=$PWD/docs,dst=/work/docs,readonly" \
  --mount "type=bind,src=$PWD/Makefile,dst=/work/Makefile,readonly" \
  --mount "type=bind,src=$PWD/build/csh142-linux,dst=/work/build/csh142-validation" \
  "$image" python3 "${CSH142_VALIDATION_SCRIPT:-docs/evidence/csh-142/validate.py}" linux
