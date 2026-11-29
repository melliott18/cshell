#!/bin/sh
# Preserve the original container's compiled providers; retry with current inputs.
set -eu
docker commit cshell-csh135-validation cshell-test:csh-135-recovery > build/csh135-validation/linux-recovery-image-id.txt
docker image inspect cshell-test:csh-135-recovery > build/csh135-validation/linux-recovery-image.json
docker run --name cshell-csh135-recovery --init \
  --tmpfs /tmp:rw,exec,nosuid,size=512m \
  --tmpfs /work/build/tests:rw,exec,nosuid,size=512m,uid=10001,gid=10001 \
  --mount "type=bind,src=$PWD/src,dst=/work/src,readonly" \
  --mount "type=bind,src=$PWD/include,dst=/work/include,readonly" \
  --mount "type=bind,src=$PWD/tools,dst=/work/tools,readonly" \
  --mount "type=bind,src=$PWD/tests,dst=/work/tests,readonly" \
  --mount "type=bind,src=$PWD/docs,dst=/work/docs,readonly" \
  --mount "type=bind,src=$PWD/Makefile,dst=/work/Makefile,readonly" \
  --mount "type=bind,src=$PWD/build/csh135-linux,dst=/work/build/csh135-validation" \
  cshell-test:csh-135-recovery python3 docs/evidence/csh-135/recover-linux.py
