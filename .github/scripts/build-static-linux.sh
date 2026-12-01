#!/bin/sh
# Build a fully static x86_64 Linux `task` and package it, with the rest of the
# install tree (manual pages, themes, holiday files, shell completions, ...), as
#
#   build-static-linux/dist/task-<version>-linux-x86_64-static.tar.gz
#
# plus a matching .sha256 file.
#
# Run from the repository root, with submodules checked out, in a rust:alpine
# container. That is what the static-linux-binary workflow does, and it can be
# reproduced locally with:
#
#   docker run --rm -v "$PWD":/src -w /src rust:alpine sh .github/scripts/build-static-linux.sh
#
# Why Alpine (musl) and not `-static` on glibc: a static glibc binary still needs
# the matching shared glibc at runtime for getaddrinfo and getpwnam/getpwuid, so it
# is not actually portable.
#
# The tarball holds what `cmake --install` installs, so it is unpacked like an
# install prefix, anywhere. The binary is built for /usr/local, but also looks for
# its rc directory (default.theme and so on) relative to the executable.
set -eu

BUILD=${BUILD:-build-static-linux}
PREFIX=/usr/local

if command -v apk >/dev/null 2>&1; then
  apk add --no-cache build-base cmake git ninja util-linux-dev util-linux-static
  # The checkout is owned by a different uid than the container's root.
  git config --global --add safe.directory '*'
fi

# The finished files belong to root; hand them back to the user running docker.
SHIM=$(mktemp -d)
cleanup() {
  rm -rf "$SHIM"
  if [ -n "${HOST_UID:-}" ] && [ -n "${HOST_GID:-}" ]; then
    chown -R "$HOST_UID:$HOST_GID" .
  fi
}
trap cleanup EXIT

# Absolute path of a file the compiler finds, or an error; -print-file-name just
# echoes the bare name back when the file is not found.
find_lib() {
  path=$(gcc -print-file-name="$1")
  case $path in
    /*) echo "$path" ;;
    *) echo "error: $1 not found" >&2; exit 1 ;;
  esac
}

# find_library() would pick libuuid.so, which cannot be linked into a static binary.
UUID_A=$(find_lib libuuid.a)

# On musl, Rust's standard library asks the final linker for a static `-lunwind`.
# When rustc links an executable itself it finds that in its toolchain, but here
# the final link is done by g++, which cannot see it (and glibc targets ask for the
# shared `gcc_s`, which `-static` cannot use). `gcc -static` already links libgcc_eh,
# which provides the same _Unwind_* functions, so point those names at it.
LIBGCC_EH=$(find_lib libgcc_eh.a)
for lib in unwind gcc_s; do
  ln -s "$LIBGCC_EH" "$SHIM/lib$lib.a"
done

cmake -S . -B "$BUILD" -G Ninja \
  -DCMAKE_BUILD_TYPE=Release \
  -DCMAKE_INSTALL_PREFIX="$PREFIX" \
  -DCMAKE_EXE_LINKER_FLAGS="-static -L$SHIM" \
  -DUUID_LIBRARY="$UUID_A"
cmake --build "$BUILD" --target task_executable

VERSION=$("$BUILD/src/task" --version)
NAME="task-${VERSION}-linux-x86_64-static"
DIST="$PWD/$BUILD/dist" # absolute, since it is also given to `cmake --install --prefix`

rm -rf "$DIST"
mkdir -p "$DIST"
cmake --install "$BUILD" --prefix "$DIST/$NAME" --strip

# Fail the build if the result is not actually static (a dynamic executable has an
# INTERP program header naming its loader).
TASK="$DIST/$NAME/bin/task"
if readelf -lW "$TASK" | grep -q INTERP; then
  echo "error: $TASK is dynamically linked" >&2
  readelf -dW "$TASK" | grep NEEDED >&2 || true
  exit 1
fi
if [ "$("$TASK" --version)" != "$VERSION" ]; then
  echo "error: the installed task does not report version $VERSION" >&2
  exit 1
fi

tar -C "$DIST" -czf "$DIST/$NAME.tar.gz" "$NAME"
(cd "$DIST" && sha256sum "$NAME.tar.gz" > "$NAME.tar.gz.sha256")
rm -rf "${DIST:?}/$NAME"

echo "built $BUILD/dist/$NAME.tar.gz"
