# Repository rules

GitHub does not apply these files by itself. Import each one under **Settings → Rules → Rulesets →
New ruleset → Import a ruleset**, review it, then click **Create**.

Push these files and the CI `branch-name` job to `main` **before** importing, because afterwards
`main` only accepts pull requests.

| File                  | Effect                                                                 |
| --------------------- | ---------------------------------------------------------------------- |
| `main.json`           | Pull request, owner approval and passing CI; squash only; no force push or delete |
| `branch-names.json`   | Only the prefixes in [CONTRIBUTING](../../CONTRIBUTING.md) can be created |
| `work-branches.json`  | No force pushes on prefixed branches                                   |
| `tags-create.json`    | Only repository admins create tags, so only they can release           |
| `tags-immutable.json` | No one moves or deletes a tag                                          |

`main.json` needs one approval, which must come from the owner in [CODEOWNERS](../CODEOWNERS).
GitHub doesn't let you approve your own pull request, so repository admins can bypass the rule from
the pull request page. That bypass skips CI too, so check that it passed before you use it.

## Settings that rulesets don't cover

- **General → Pull Requests:** allow squash merging only, and delete head branches automatically.
- **Actions → General:** require approval for workflows from all external contributors; set workflow
  permissions to read-only; don't let Actions create or approve pull requests.
- **Advanced Security:** turn on secret scanning with push protection, Dependabot alerts and private
  vulnerability reporting.
