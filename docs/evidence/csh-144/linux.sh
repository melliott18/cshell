#!/bin/sh
# Execute on the isolated VM's Docker engine; do not restart a shared daemon.
set -euC
image=${CSH144_IMAGE:-sha256:78737251d7b568e1b88cfdb03050e7417859381091358b85600a85376c53a817}
output="$PWD/build/csh144-linux"
mkdir -p "$output"
docker image inspect "$image" > build/csh144-image.json
docker run --name cshell-csh144-validation --init --network none \
  --tmpfs /tmp:rw,exec,nosuid,size=512m \
  --tmpfs /work/build/tests:rw,exec,nosuid,size=512m,uid=10001,gid=10001 \
  --mount "type=bind,src=$PWD/src,dst=/work/src,readonly" \
  --mount "type=bind,src=$PWD/include,dst=/work/include,readonly" \
  --mount "type=bind,src=$PWD/tools,dst=/work/tools,readonly" \
  --mount "type=bind,src=$PWD/tests,dst=/work/tests,readonly" \
  --mount "type=bind,src=$PWD/docs,dst=/work/docs,readonly" \
  --mount "type=bind,src=$PWD/Makefile,dst=/work/Makefile,readonly" \
  --mount "type=bind,src=$output,dst=/work/build/csh142-validation" \
  "$image" python3 docs/evidence/csh-144/validate.py
