# Maintain one full source fork with a linear patch series

Keep the complete Bitcoin Core tree and one buildable sequence of Viacoin patches per tracked release. Contributors can trace every caller in the same checkout that release tooling builds. Keep each change with its declarations, callers, build rules and tests.

Prefer Viacoin-owned files and existing extension points, then small explicit hooks. Edit shared code directly where necessary to keep consensus and serialization visible. Regenerate mechanical branding changes separately with checked match counts. Exclude units, protocol identifiers, wallet paths and validation.

Review every upgrade with `git range-diff`, including split and unmatched commits. Inspect reused conflict resolutions before staging. Audit new upstream assumptions even in untouched files, including header sizes, indexes, timing, monetary limits and script defaults. A clean replay can still produce incorrect transaction offsets.

## Alternatives

A separate overlay would still patch 206 existing paths in the original 30.x series and would require assembling a complete source tree for release archives. Rebuilding the fork from scratch loses the patch history needed to spot omissions. The stock v32.1 kernel header interface takes 80 bytes, so it cannot represent a full merged-mined header with its proof. Shadow copies of shared validation code would hide upstream fixes.
