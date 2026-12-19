# Team manifest — Safeisol migration

Lead: this session (root agent). The Lead owns architecture, integration, gates, and the final
verification. No member self-approves or merges.

| Member | Target | Role | Write scope | Deliverable / handoff |
|---|---|---|---|---|
| content-curator | content-curator | Migrate content and static assets | content/**, frontend/public/static/** | content/*.json, content/README.md, content/validate.mjs, copied static tree |
| api-engineer | api-engineer | FastAPI backend | backend/** | FastAPI app, Alembic migrations, tests, env example, Dockerfile, backend/README.md |
| frontend-engineer | frontend-engineer | Nuxt 3 frontend | frontend/** except frontend/public/static/** | Nuxt 3 app with preserved pages, SEO, tracker, Metrika, generated static routes |
| qa-reviewer | qa-reviewer | Independent verification | qa/** | qa/qa-report.md with evidence; no product-code edits |

Shared read-only inputs: docs/migration-architecture.md, legacy Django app, content/**, legacy static.
No member may modify legacy Django files, content outside its scope, git history, production
services, or deploy anything. Deployment is explicitly blocked until owner review.

Workflow: parallel-1 content+API+frontend scaffolding; Lead gates; frontend integration follow-up;
qa-reviewer; Lead fixes/gates; local check by owner.
