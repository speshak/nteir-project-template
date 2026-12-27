---
applyTo: "client/**"
---

# Guidelines

- Frontend is a React app served by Flask.
- Frontend code is under the `client` directory.
- Use functional components and React hooks.
- Inline CSS is prohibited — use Tailwind CSS utility classes where appropriate.
- Prefer shared styles used across components over component-specific styles.
- Use pnpm for package management.
- Follow best practices for accessibility (a11y).
- Ensure frontend code is modular and reusable.
- Source files should be limited to a single React component per file.

## TypeScript Guidelines

- Prefer using nullish coalescing operator (`??`) instead of a logical or (`||`)
- Prefer the static Number and String methods (e.g. `Number.isNaN()`, `String.prototype.includes()`) over global functions (e.g. `isNaN()`, `String.includes()`).

## Component Library Usage

- Use UI components from HeroUI v3 library.
- All Form components should be within a Surface component.

## Data-Fetching Patterns

- API calls live in `client/src/api/` — one module per resource, typed request/response interfaces.
- Data-fetching hooks live in `client/src/hooks/` and use `useApiClient()`; never call `fetch` directly from components.
- Use the `ApiError` type from `client/src/api/errors.ts` for surfaced errors.

## Usability Guidelines

- All destructive actions must have a confirmation step.
- Don't use emoji characters in the UI. Use iconify icons instead.

# Testing and Linting

- Create tests for all components.
- Use ESLint and Prettier for linting and formatting.
- Use stylelint for CSS linting and formatting.
- Use `tsc` for type checking and ensure no TypeScript errors before committing.
