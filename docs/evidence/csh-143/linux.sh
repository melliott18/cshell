#!/bin/sh
# Reuse CSH-142's exact driver, provider image and bounded unprivileged mounts.
set -eu
mkdir -p build/csh143-validation
export CSH142_IMAGE_RECORD=build/csh143-validation/linux-image.json
export CSH142_CONTAINER_NAME=cshell-csh143-validation
exec sh docs/evidence/csh-142/linux.sh
