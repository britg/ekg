## Issue

Closes #<!-- issue number -->

## Changes

- <!-- Short bullet summarizing a focused change -->

## End-to-end validation

- <!-- Top-level user-facing journey or command run (e.g., `make check`, `make test`) and observed result -->

## Material limitations

- <!-- Unverified paths, environment constraints, or follow-ups; write `None` if none -->

## Checklist

- [ ] Targets `main` from a non-`main` branch and links one focused issue with `Closes #<number>`
- [ ] Scoped to the linked issue and follows `CONTRIBUTING.md` (same rules for humans and agents)
- [ ] Validated via top-level user-facing end-to-end journeys only (no unit or implementation-shaped tests added)
- [ ] Ran `make check` and `make test` (or recorded any gap under Material limitations)
- [ ] No secrets, live credentials, or local machine paths in commits or PR text
- [ ] Ready for owner review of this exact head commit SHA (no self-merge; use a substantive review comment as the decision record if sharing the GitHub account)
