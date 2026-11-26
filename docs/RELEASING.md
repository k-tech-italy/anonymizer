# Versioning and releases

`VERSION` holds the app version shown in the footer. The project uses `MAJOR.MINOR.PATCH` and annotated Git tags with the `v` prefix, such as `v0.1.0`.

- **Patch** for backward-compatible fixes.
- **Minor** for new features. Before `1.0.0`, document breaking changes in the changelog and bump at least the minor version.
- **Major** for breaking changes from `1.0.0` onward.

To release a new version:

1. Verify the workflow you changed. If you touched the recovery format, check compatibility with earlier recovery files.
2. Update `VERSION`. In the [changelog](../CHANGELOG.md), move the entries from **Unreleased** into a heading with the version and date. Leave a new **Unreleased** section open.
3. Create the release commit and the corresponding tag, for example `git tag -a v0.1.1 -m "Anonymizer 0.1.1"`. The tag must point to the commit with that value in `VERSION`.
4. Verify the tag with `git show v0.1.1:VERSION` and `git log -1 v0.1.1`. Publish to the remote only when requested.

To inspect a historical version while keeping the current checkout intact, run `git worktree add --detach ../anonymizer-0.1.0 v0.1.0`. The recovery format uses its own identifier, `anon-recovery-v1`. An app release does not require changing it.
