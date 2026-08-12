Routing Documentation — Frontend

Overview

The current frontend uses a single-page layout where the main application shell (src/App.tsx) arranges sections and lazy-loads page components. Rather than a route-based router (e.g., react-router), the app uses section IDs and anchor navigation for quick internal jumps. The routing design is intentionally simple to keep the demo shell compact, but this document describes current behavior and recommendations for migrating to a proper client-side router.

Current behavior

- App.tsx registers many sections with id attributes (e.g., id="customers", id="invoices", id="payments", id="reports", id="portal").
- Top control-bar buttons call document.getElementById('...')?.scrollIntoView(...) to jump to sections.
- The app renders Login, and when authenticated, lazy-loaded pages are shown inside the same DOM tree (the code uses React.lazy + Suspense for code splitting).
- There is no URL-driven navigation for page state; the app does not update the browser history or path for section selection (some pages still use hash fragments for legacy links in a few places, e.g., window.location.assign('/#profile?' + id)).

Auth gating

- App reads auth state via useAuth() and conditionally renders the admin/billing sections only when signedIn is true.
- Unauthenticated users see a notice asking them to sign in.

API endpoints referenced by pages (common)

- /api/v1/hello — health/hello check used in App to show backend message
- /api/v1/auth/login — login
- /api/v1/auth/refresh — refresh tokens
- /api/v1/auth/logout — logout
- /api/v1/customers[?...] — customer list, filters, individual customer endpoints (/customers/:id, /customers/:id/notes, /customers/export.csv)
- /api/v1/invoices[?...] — invoice list and actions (/invoices/:id/download, /invoices/export.csv, /invoices/:id/send, /invoices/:id/mark-paid)
- /api/v1/payments[?...] — payments and receipts (/payments/:id/receipt, /payments/:id/refund)
- /api/v1/reports/... — various reports and export endpoints

Recommendations for migrating to route-based navigation

1. Add react-router (v6) and define a route table (AppRoutes.tsx)
   - /login
   - /customers (list)
   - /customers/:id (profile)
   - /invoices
   - /invoices/:id
   - /payments
   - /reports
   - /admin/*

2. Replace scrollIntoView anchors with Link/NavLink for route navigation and use useNavigate for programmatic navigation.

3. Persist minimal UI state in the URL (search, filters, pagination) using query params so lists are shareable and bookmarkable, e.g. /customers?page=2&search=acme&archived=true

4. Protect routes with an AuthRoute wrapper that checks useAuth() and redirects to /login if not signed in.

5. Gradually map existing anchor IDs to route paths and update internal links to use navigate() or Link components. Keep lazy-loading of page bundles via React.lazy for code-splitting.

Example: Protecting a route

  <Route path="/customers" element={<AuthRoute><CustomersList /></AuthRoute>} />

Where AuthRoute is roughly:

  function AuthRoute({ children }){
    const auth = useAuth()
    if(!auth.signedIn) return <Navigate to="/login" replace />
    return children
  }

Notes about deep linking and downloads

- Some components currently open direct backend URLs (window.open('/api/v1/invoices/:id/download')) — when migrating to routes, prefer using the api.download helper or a route that triggers a secure download that honors auth and refresh flows.
- When using a CSR router, ensure server-side redirect (in preview/production) serves index.html for unknown routes

Testing & routing

- Add E2E tests for core route flows: login -> customers list -> open profile, invoices list -> download invoice, payments -> refund flow.
- For deterministic E2E tests use Playwright route mocks or a seeded test backend.

Transition plan (short)

1. Add react-router and an AppRoutes component.
2. Implement AuthRoute wrapper.
3. Migrate top navigation to Links and update the control-bar to use route navigation.
4. Convert page-level query/state to URL query params (optional incremental migration per page).
5. Add unit tests for route guards and E2E tests for common navigation paths.

This document should be kept with the frontend docs and updated when routes are added or architecture changes.
