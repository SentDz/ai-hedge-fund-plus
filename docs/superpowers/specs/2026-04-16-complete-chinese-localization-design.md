# Complete Chinese Localization Design

**Goal:** Convert the web application into a fully Chinese experience without changing core product behavior. This includes fixed UI copy, node and sidebar labels, well-known investor names, status text, placeholders, and default template wording. It also adds a strong default instruction so model-generated analysis is returned in Simplified Chinese.

**Non-Goals:** Do not change backend API contracts, flow persistence formats, business logic, routing structure, model selection mechanics, or the semantics of hedge-fund/backtest execution.

**Recommended Approach:** Centralize Chinese-facing copy in the frontend presentation layer, replace remaining hard-coded English and existing mojibake, and add a Chinese-output constraint at the prompt boundary where analysis requests are assembled. This keeps the change low-risk and avoids runtime translation layers that could distort trading terminology.

## Scope

- Frontend fixed copy:
  buttons, tabs, dialogs, tooltips, placeholders, empty states, toast messages, settings panels, sidebar labels, node titles, status labels, and built-in flow/template copy
- Domain term localization:
  investor names, analyst labels, portfolio terms, node labels, and other visible finance/product terminology rendered by the app
- Encoding cleanup:
  replace existing garbled Chinese strings with valid Simplified Chinese text
- Model output constraint:
  add a default instruction requiring Simplified Chinese output for analysis, summaries, tables, and conclusions

## Architecture

### Presentation Layer

Move visible copy toward a small number of frontend text sources instead of scattering one-off literals. Existing helper mappings such as `src/utils/chinese-ui.ts` should be corrected and expanded rather than bypassed. Where a component has highly local copy, keep it in the component if that is the existing pattern, but normalize wording so the UI reads consistently in Chinese.

### Model Prompt Boundary

Add a stable Chinese-language requirement where run/backtest requests are prepared for the model-facing pipeline. The instruction should explicitly require Simplified Chinese, Chinese headings, and Chinese conclusions, while preserving ticker symbols, model IDs, and structured machine-readable fields when needed by existing flows.

## Components Affected

- `app/frontend/src/components/**`
- `app/frontend/src/nodes/**`
- `app/frontend/src/data/**`
- `app/frontend/src/hooks/use-toast-manager.ts`
- `app/frontend/src/utils/chinese-ui.ts`
- model/prompt assembly code in the existing request path used by hedge-fund and backtest execution

## Data Flow

1. User opens the app and sees fully Chinese navigation, sidebars, nodes, settings, and feedback text.
2. User starts a run or backtest with unchanged execution behavior.
3. The frontend/backend prompt assembly includes a Chinese-output instruction before the model is called.
4. The model returns analysis in Simplified Chinese by default, and the UI renders it using the already-localized chrome.

## Error Handling

- Keep existing error flows and toast behavior unchanged.
- Translate user-visible error text to Chinese, but do not change internal error keys, API status handling, or console/debug payloads unless they are surfaced directly to the user.
- Preserve technical identifiers such as ticker codes, provider IDs, and raw JSON field names when they are required for correct behavior.

## Testing

- Add or update focused frontend tests for localization helpers and any prompt-builder logic touched by the Chinese-output constraint.
- Run targeted frontend tests first to validate the newly localized behavior.
- Run `npm run build` in `app/frontend` to ensure the localization pass does not break the app.
- If prompt logic is covered by Python tests, run the relevant focused tests for that path after adding the Chinese-output requirement.

## Success Criteria

- No obvious English UI copy remains in the normal product surface except unavoidable technical identifiers.
- Existing mojibake is removed.
- Investor names and major domain labels are shown in standard Chinese forms, for example "Warren Buffett" should display in a standard Chinese translation rather than English.
- Hedge-fund and backtest runs still work through the same flows.
- Model output is strongly biased to Simplified Chinese by default.

## Risks And Mitigations

- Risk: hidden English strings remain in rarely opened dialogs.
  Mitigation: audit all frontend source files that render visible text and verify through build plus spot checks.
- Risk: over-localizing machine-readable values breaks logic.
  Mitigation: localize only rendered labels, not internal enum values or API contract fields.
- Risk: model output still occasionally mixes English.
  Mitigation: place the Chinese requirement in the core prompt path rather than in optional UI hints.
