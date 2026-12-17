# Contributing to the FennexFox fork

Use **develop** for everyday work. Open fork PRs against develop explicitly.
The fork default branch remains main. Here origin means FennexFox/Atmosphere_Overhaul
and upstream means h7lu/Atmosphere_Overhaul.

| Branch | Purpose | Base or destination |
| --- | --- | --- |
| main | Upstream synchronization | Track upstream/main |
| develop | Long-lived fork integration, agent settings and [research notes](dev-docs/README.md) | Accept fork work and updates from upstream-ready |
| feature/*, fix/*, experiment/* | Scoped changes and trials | Branch from and return to develop |
| upstream-ready | Reviewed changes for upstream submission | Integrate selected stage branches |
| stageN/* | One reviewable submission | Start from upstream-ready and target upstream-ready for fork review |
| archive/phase35-trial-final | Historical research and evidence | Preserve separately |

The former phase35-trial branch is now `archive/phase35-trial-final` at `3799027`.
The older `archive/phase35-trial` tag preserves `823b920`. Use the branch for the final snapshot.

## Start a fork change

From a clean checkout, replace the example name with your topic.

```sh
git fetch origin
git switch -c feature/duct-check origin/develop
```

Keep implementation and tests separate from fork tooling and research commits.
Describe the problem, reproduction steps, verification and remaining limits in the PR.

## Prepare an upstream submission

1. Fetch both remotes. Review what upstream-ready already adds to upstream/main.
   A new stage inherits those changes. If they are unrelated, use a separate
   branch from upstream/main for an independent PR.
2. Create a stage branch from origin/upstream-ready. Cherry-pick the reviewed
   implementation and test commits in dependency order with git cherry-pick -x.
   Split mixed changes before submission. Never merge develop or archive/phase35-trial-final
   into a stage or upstream-ready.
3. Run the relevant tests on the submission branch. Review the full upstream
   diff and check whitespace. The final command should print nothing.

```sh
git diff --stat upstream/main...HEAD
git diff --check upstream/main...HEAD
git diff --name-only upstream/main...HEAD -- AGENTS.md CLAUDE.md .codex .claude dev-docs
```

4. After fork review, integrate the stage into upstream-ready. Open the upstream
   PR against h7lu/main from a reviewed stage or upstream-ready whose **entire**
   diff belongs in that PR. Keep an open PR's source stable during review.
5. Merge upstream-ready back into develop and verify the combined result.
   Fork integration alone does not indicate upstream acceptance or release.

## Existing clones

The former develop tip is preserved at 1831b72 as the starting point of
upstream-ready. The new develop continues from that same commit. Run
`git fetch origin` and check `git branch -vv`. A clean develop without local
commits can use `git pull --ff-only origin develop`. If you have local work,
preserve it on a topic branch before integrating. Create a local submission
branch with `git switch --track origin/upstream-ready` if needed.
