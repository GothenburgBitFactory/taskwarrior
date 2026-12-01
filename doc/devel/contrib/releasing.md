# Releasing Taskwarrior

To release Taskwarrior, follow this process:

- Examine the changes since the last version, and update `src/commands/CmdNews.cpp` accordingly.
  There are instructions at the top of the file. This is typically only required for minor and major
  versions.
- Create a release PR
    - Update version in CMakeLists.txt
    - Update Changelog
    - get this merged
- On `develop` after that PR merges, create a release tarball:
  - `git clone . release-tarball`
  - `cd release-tarball/`
  - `cmake -S. -Bbuild`
  - `make -Cbuild package_source`
  - copy build/task-*.tar.gz elsewhere and delete the `release-tarball` dir
  - NOTE: older releases had a `test-*.tar.gz` but it's unclear how to generate this
- Update `stable` to the released commit and push upstream
- Tag the commit as vX.Y.Z and push the tag upstream
- Find the tag under https://github.com/GothenburgBitFactory/taskwarrior/tags and create a release from it
  - Give it a clever title if you can think of one; refer to previous releases
  - Include the tarball from earlier
  - Publish the release
  - The `static-linux-binary` workflow then builds a static x86_64 Linux binary and attaches it
    (with its `.sha256`) to the release. Check that the assets appear; if the job failed, fix the
    cause and re-run it with "Re-run jobs" (assets are uploaded with `--clobber`). It refuses to
    attach a binary whose version differs from the tag, so the version in `CMakeLists.txt` must
    have been updated before tagging.
- Update https://github.com/GothenburgBitFactory/tw.org
  - Run `bin/tw-release vX.Y.Z` in that repository.
    It downloads the tarball from the published GitHub release and updates the relevant files accordingly
  - Create a PR `Update Taskwarrior to vX.Y.Z` from those changes
- Update various things, in a new PR:
  - `cargo update`
  - `git submodule update --remote --merge`
