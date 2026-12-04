# Releasing Taskwarrior

To release Taskwarrior, follow this process:

- Examine the changes since the last version, and update `src/commands/CmdNews.cpp` accordingly.
  There are instructions at the top of the file. This is typically only required for minor and major
  versions.
- Create a release PR
    - Update version in CMakeLists.txt
    - Update Changelog
    - get this merged
- Update `stable` to the released commit and push upstream
- Tag the commit as vX.Y.Z and push the tag upstream
- Find the tag under https://github.com/GothenburgBitFactory/taskwarrior/tags and create a release from it
  - Give it a clever title if you can think of one; refer to previous releases
  - Publish the release
  - Two workflows then build the assets and attach them to the release:
    - `source-tarball` builds the source tarball, `task-X.Y.Z.tar.gz`
    - `static-linux-binary` builds a static x86_64 Linux binary (with its `.sha256`)

    Check that the assets appear; if a job failed, fix the cause and re-run it with "Re-run jobs"
    (assets are uploaded with `--clobber`). They refuse to attach a file whose version differs from
    the tag, so the version in `CMakeLists.txt` must have been updated before tagging.
  - To make the source tarball by hand instead, in a fresh clone of the tag: `cmake -S. -Bbuild`,
    `make -Cbuild package_source`, and upload `build/task-*.tar.gz` to the release.
  - NOTE: older releases had a `test-*.tar.gz` but it's unclear how to generate this
- Update https://github.com/GothenburgBitFactory/tw.org
  - Run `bin/tw-release vX.Y.Z` in that repository, once the source tarball is attached to the release.
    It downloads the tarball from the published GitHub release and updates the relevant files accordingly
  - Create a PR `Update Taskwarrior to vX.Y.Z` from those changes
- Update various things, in a new PR:
  - `cargo update`
  - `git submodule update --remote --merge`
