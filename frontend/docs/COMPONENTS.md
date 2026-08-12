Frontend Component Documentation

Overview

This document describes the primary shared components and utilities in the frontend, their purpose, public APIs, and testing/accessibility notes.

AuthProvider (src/components/AuthProvider.tsx)
- Purpose: Central auth context that stores access and refresh tokens, decodes the JWT to expose user identity, and offers signIn/signOut helpers.
- API (context):
  - signedIn: boolean
  - userId: string | null
  - signIn(accessToken: string, refreshToken: string): void
  - signOut(): Promise<void>
- Storage: stores tokens in localStorage under access_token and refresh_token.
- Tests: covered by AuthProvider.test.tsx (reads tokens from localStorage, signOut behavior).
- Notes: signOut calls POST /api/v1/auth/logout if refresh token is present. The component decodes the JWT client-side; ensure decoding logic matches backend token structure.

api client (src/api.ts)
- Purpose: centralizes fetch logic for attaching Authorization headers, handling 401 refresh flow, retrying network failures, and file downloads.
- Public helpers:
  - get(path)
  - post(path, body)
  - put(path, body)
  - del(path)
  - download(path, filename, opts?)
- Behavior:
  - Adds Authorization header from localStorage access_token when available
  - On 401: tries refreshTokens() once by POSTing to /api/v1/auth/refresh using refresh_token; on refresh success retries the original request
  - Retries transient network failures (TypeError / NetworkError) up to MAX_NETWORK_RETRIES
  - Caches GET responses for CACHE_TTL ms (simple memory cache via Map)
- Tests: mock request flow in unit tests; integration tests should run against a test backend or use Playwright request interceptions.

ToastProvider (src/components/Toast.tsx)
- Purpose: Accessible, screen-reader-friendly toasts.
- API (context): push(message, type = 'info'), remove(id)
- Implementation notes:
  - Toasts announced with aria-live="polite" and role="status"
  - Each toast auto-dismisses after 5s; users can dismiss manually
  - Uses React.memo for toast items to avoid re-renders
- Tests: interactions can be tested by rendering in test harness and asserting DOM presence.

Skeleton (src/components/Skeleton.tsx)
- Purpose: lightweight placeholder while content loads
- Props: rows?: number (default 4)
- Implementation: memoized component to avoid re-rendering

Pages (src/pages/*)
- Each page implements its own loading/error/empty state patterns, uses api.get/post/del/download to interact with backend and uses useToast for feedback.
- Notable pages:
  - CustomersList.tsx — search, filters, pagination, bulk export, archive/restore/delete
  - InvoicesList.tsx — search, status filter, sorting, download/email/mark-paid/cancel actions
  - PaymentsList.tsx — search, status filter, refund, receipt download
  - InvoiceDetails.tsx — invoice actions and preview/download
  - CustomerProfile.tsx — notes, documents, timeline, archive/restore/delete
- Testing: pages are covered by unit tests in src/__tests__ using mocked api calls. End-to-end flows are in frontend/tests/e2e.

Accessibility & Keyboard
- Buttons and inputs include ARIA attributes where appropriate (aria-label on sort checkboxes, aria-busy on sections during loading).
- Toasts use aria-live and role=status.
- Ensure focus management for dialogs/modals if introduced (not in scope currently).

Performance & Memoization
- Frequently rendered presentational components are memoized (Skeleton, Toast items).
- App uses React.lazy + Suspense to lazy-load large page bundles for code splitting.
- api.ts includes a small GET cache; expand to a more robust cache if needed.

Testing guidance
- Unit tests: use vitest + @testing-library/react; mock api functions via vi.mock
- E2E tests: use Playwright and mock network with page.route or run against a test backend

Maintenance notes
- Keep pages using centralized api helpers to ensure consistent auth/refresh behavior
- When adding new components, include a small unit test that mocks api and verifies rendering and interactions
