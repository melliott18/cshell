#!/bin/sh
# Run from the repository root. Reuse the pinned predecessor's built providers;
# mount current inputs read-only and rebuild changed source with Linux tools.
set -eu
image=${CSH140_BASE_IMAGE:-cshell-test:csh-119}
mkdir -p build/csh140-linux build/csh140-validation
docker image inspect "$image" > "${CSH140_IMAGE_RECORD:-build/csh140-validation/linux-image.json}"
docker run --name "${CSH140_CONTAINER_NAME:-cshell-csh140-validation}" --init \
  --tmpfs /tmp:rw,exec,nosuid,size=512m \
  --tmpfs /work/build/tests:rw,exec,nosuid,size=512m,uid=10001,gid=10001 \
  --mount "type=bind,src=$PWD/src,dst=/work/src,readonly" \
  --mount "type=bind,src=$PWD/include,dst=/work/include,readonly" \
  --mount "type=bind,src=$PWD/tools,dst=/work/tools,readonly" \
  --mount "type=bind,src=$PWD/tests,dst=/work/tests,readonly" \
  --mount "type=bind,src=$PWD/docs,dst=/work/docs,readonly" \
  --mount "type=bind,src=$PWD/Makefile,dst=/work/Makefile,readonly" \
  --mount "type=bind,src=$PWD/build/csh140-linux,dst=/work/build/csh140-validation" \
  "$image" python3 "${CSH140_VALIDATION_SCRIPT:-docs/evidence/csh-140/validate.py}" linux
