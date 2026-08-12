Billing Frontend — README

Overview

This repository contains the Billing frontend application (React + Vite). It provides the admin UI and customer portal components, lists (customers, invoices, payments), reports, and a variety of utility components (Toast, Skeleton, AuthProvider, centralized api client).

Quickstart

Prerequisites:
- Node.js 18+ (LTS recommended)
- npm
- Backend API running at http://localhost:8000 (the Vite dev server proxies /api to this address by default)

Install dependencies:

  npm install

Development server (runs Vite on port 3000 by default):

  npm run dev

Production build:

  npm run build
  npm run preview

Tests

Unit & component tests (Vitest + Testing Library):

  npm run test        # watch mode
  npm run test:run    # run once

Notes:
- Tests use the jsdom environment. If you see "Cannot find dependency 'jsdom'" install it: npm install --save-dev jsdom
- Tests live under frontend/src/__tests__

End-to-end tests (Playwright):

  npm run test:e2e

Playwright will start a local dev server, open a browser and run tests in frontend/tests/e2e. The Playwright config is at playwright.config.ts.

If E2E tests need backend interactions, ensure the backend is running on the proxied port (default http://localhost:8000). If you prefer deterministic tests without the backend, use Playwright route mocks in the tests.

Project layout (important files)

- src/
  - App.tsx                — main application shell and lazy-loaded sections
  - main.tsx               — app bootstrap (AuthProvider and ToastProvider)
  - api.ts                 — centralized API client, token handling, retry, download helper, caching
  - components/
    - AuthProvider.tsx     — auth context, signIn/signOut helpers, token decode
    - Toast.tsx            — accessible toast notifications
    - Skeleton.tsx         — loading skeleton UI
    - ...other reusable components
  - pages/                 — page components (CustomersList, InvoicesList, PaymentsList, etc.)
  - __tests__/             — unit and component tests
  - setupTests.ts          — test setup (jest-dom)

Notes & recommendations

- The app currently uses a simple anchor-based layout in App.tsx with lazy-loaded sections (React.lazy + Suspense). For robust route handling consider migrating to react-router.
- API calls are proxied through Vite to the backend. Confirm the backend base URL in frontend/vite.config.ts if needed.
- The api.ts client handles token refresh on 401 and retries transient network failures; use get/post/put/del/download helpers for all API interactions.

How to contribute

- Add unit tests alongside components under src/__tests__
- Add Playwright E2E specs to frontend/tests/e2e and update playwright.config.ts if you need new routes or servers
- Follow the existing styling conventions in src/styles.css for dark mode and accessibility

Contact / Authors

This workspace was scaffolded and improved using the Copilot CLI runtime in VS Code. For questions about the test harness or auth integration, inspect src/api.ts and src/components/AuthProvider.tsx.
