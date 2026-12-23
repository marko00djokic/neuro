# Themes and visual polish

Status: done
Issue: #35

## Goal
The user picks the look of `neuro` with `app.theme` in the config.

## Scope
Phase 4 of `docs/ROADMAP.md`. Not included: custom colors in the config, light themes, changing the theme while the app runs.

## Acceptance criteria
- [x] `matrix`, `amber` and `ice` can be selected; `matrix` stays the default with the same colors
- [x] Panels, charts, heatmap, status line and dialog all follow the theme
- [x] Text has enough contrast in every theme, checked by a test
- [x] An unknown theme gives an error that lists the valid ones
