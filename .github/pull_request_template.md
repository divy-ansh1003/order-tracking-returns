## What changed

<!-- One or two sentences: what this pull request does and why. -->

## How it was tested

- [ ] `uv run pytest` passes (backend)
- [ ] `npm run lint` and `npm run build` pass (frontend)
- [ ] Clicked through the affected screens, or tried the endpoint in Swagger

## Docs kept up to date

- [ ] CHANGELOG entry added under "Unreleased"
- [ ] PRD / HLD updated if behaviour, the API or the data model changed
- [ ] `docs/code-walkthrough.md` updated if the code structure changed
- [ ] README updated if setup, configuration or commands changed

## Safe to release

- [ ] Database migration (if any) is expand-only: it adds, never renames or drops in the same release
- [ ] No secrets in the code; new settings come from the environment and are listed in `.env.example`
