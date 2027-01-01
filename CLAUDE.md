# Language app

A web app for learning any language by chatting with Claude, reading the news and reviewing flashcards. Every word in a chat reply or an article can be tapped for its meaning in that sentence and saved as a card. Cards are scheduled with FSRS. One learner for now (Ian), on a phone and a laptop browser.

Specs live in `../docs/`, next to this repo and outside it. Each sprint has a folder, and each story has one file with its acceptance criteria, sub-tasks and checks. **Read the story's spec before you write code, and build only what it lists.**

## Repo

```
app/        Vite + React + TypeScript app (the specs call it `web/`)
api/        FastAPI app, Alembic migrations, pytest tests
docker-compose.yml   Postgres for local dev and tests
```

## Commands

Run from the repo root unless noted.

| What | Command |
| --- | --- |
| Start Postgres | `docker compose up -d db` (on host port 5433, see below) |
| Start app and API together | `npm run dev` (app on http://127.0.0.1:5173, API on http://127.0.0.1:8000, `/api` proxied) |
| Migrate | `cd api && uv run alembic upgrade head` |
| Seed reference data | `cd api && uv run python -m app.seed` |
| API tests | `cd api && uv run pytest` |
| API lint and format | `cd api && uv run ruff check . && uv run ruff format --check .` |
| App typecheck | `npm --prefix app run typecheck` |
| App lint | `npm --prefix app run lint` |
| App tests | `npm --prefix app run test` |

A sub-task is done only when every check above that touches its code passes.

## Stack

- **Web:** React, TypeScript (strict), Vite, TanStack Router (file-based routes), TanStack Query v5, Mantine v7, Zod, Vitest and Testing Library.
- **API:** Python 3.12, FastAPI, Pydantic v2, pydantic-settings, SQLAlchemy 2 (async, asyncpg), Alembic, pytest, ruff. Dependencies are managed with `uv`.
- **Database:** Postgres 16.
- **AI:** the Anthropic Python SDK, from Sprint 1, and the OpenAI SDK as a second provider (S1-06). `AI_PROVIDER` in `api/.env` picks one (`anthropic`, the default, or `openai`); it's never guessed from the key. Everything calls the model through the `LLM` interface in `api/app/llm.py` (`stream_text` and `parse`), got with the `get_llm` dependency; `app/llm_openai.py` is the OpenAI version. Tests use `FakeLLM` and never call a real provider. Called only from the API.

Don't add a dependency that isn't in the story's spec without asking first.

## TypeScript conventions

- No semicolons, single quotes, 2-space indent (Prettier enforces this).
- Components are arrow functions. **Exception:** in TanStack Router route files, components are `function` declarations, because a `const` component used before its declaration in `createFileRoute(...)` is a bug.
- No `any`. Watch the overloads that return `any`: `JSON.parse`, `res.json()`, `Object.fromEntries`, `array.reduce`. Parse with Zod instead, and give `map` callbacks explicit return types where inference widens.
- Use discriminated unions over optional fields: `{ kind: 'idiom', ... } | { kind: 'plain', ... }`, not `isIdiom?: boolean`.
- **Three layers of types:** Zod schemas in `app/src/api/schemas/` describe the API's JSON exactly (snake_case). Adapters in `app/src/api/adapters/` turn parsed rows into domain types (camelCase) in `app/src/domain/`. Domain code imports nothing from React, Mantine or TanStack.
- **Server state lives in TanStack Query.** Query keys are built by factories in `app/src/api/keys.ts`. Data that belongs to one language includes the current `userLanguageId` in its key, so switching language refetches by itself. Don't copy query data into `useState`.
- **Pages follow five layers:** Page (route, loader, params) → Skeleton (loading state) → View (lays out panels) → Panel (one feature, owns its query) → dumb leaves (props only). No god pages.
- Never sort a cached array in place. Use `toSorted()`.
- Don't edit `app/src/routeTree.gen.ts`: the router plugin writes it.

## Screen layout

- **One breakpoint: 1024px.** It's defined once, in `app/src/styles/breakpoints.json`. CSS modules use it as `$desktop` (`@media (min-width: $desktop)`), and TypeScript as `DESKTOP` / `DESKTOP_QUERY` from `styles/breakpoints.ts`. Never write 1024px or 64em anywhere else.
- **One set of routes and components for both sizes.** No `DesktopX`/`MobileX` pairs. Layout that only looks different belongs in CSS at `$desktop`. Use `useIsDesktop()` only where a component must render something different, and keep anything with state (the page, a dialog) mounted at both sizes, so crossing 1024px never loses it.
- **The shell** (`components/shell/Shell.tsx`) is a Mantine AppShell. Below 1024px: the page in a phone-width column and the tab bar. From 1024px: three cards on the lavender ground, 13px apart: the sidebar (`Sidebar`: the language switcher, the places from `navItems.ts` with their counts, Profile at the bottom), the main panel, and the route's right column if it has one.
- **Right column:** a route that sets `staticData.aside: true` renders its own `RightColumn` (AppShell.Aside, 240px) with its own panels, such as Home's `HomeAside`. Its data stays in that route. `RightColumn` renders nothing below 1024px.
- **Full screen:** `staticData.fullScreen: 'always'` (practice) takes the whole screen at both sizes: no sidebar, no tab bar, no panel card. `'phone'` (the chat) does that below 1024px only, and keeps the sidebar from 1024px. `useIsFullScreen()` answers for the current size.
- **Desktop scale:** sizes come from the tokens in `app/src/styles/scale.css` (`--fs-*`, `--page-x/y/gap`, `--hero-*`), which switch to a smaller scale at `$desktop`, together with Mantine's font sizes, spacing and control heights. Never use CSS `zoom` or `transform: scale` to shrink a layout, and no text under 12px. `app/tests/styles.test.ts` fails on either.
- **Dialogs** go through `ResponsiveDialog` (`components/dialog/`): one Mantine Modal that CSS makes a bottom sheet below 1024px and a centred 384px dialog from 1024px. Never swap a Modal for a Drawer. Its buttons go in `DialogActions`. The one Add a language dialog lives in `AddLanguageProvider` in the shell; open it with `useOpenAddLanguage()`.
- **Practice** screens use `PracticeLayout` (`components/practice/`): End practice and the progress on top, a centred column, a bottom bar with `KeyHint` (desktop only), and `ResultBand` in its place after Check.
- **No shared header.** `HomeHeader` (the language switcher, and the streak and XP pill that opens Profile) appears on Home and Profile below 1024px and nowhere else; from 1024px the sidebar holds the switcher. A route's `staticData.title` names the browser tab.
- **Info pages** (Chats, News, Cards, and later tabs like them) use `InfoPage` from `app/src/components/info/`. It holds `HeroAction` (a title, one line, a circle in the area's tone, and Start with its XP), then a divider, then the page. Pass `start` as a link or a button; leave it out when there's nothing to start, and the page then never collapses.
- **Collapsing:** once Start scrolls under the top, `CollapsedBar` slides in. Below 1024px `ActionFab`, a round Start, appears above the tab bar; from 1024px the bar holds a small Start instead. One `useIntersection` hook watches the Start button, with the bar's height as the top margin. While away, both are `inert` and `aria-hidden`, and under reduced motion they don't animate. Don't build another scroll listener for this.
- **Colour scheme:** System (the default), Light or Dark, picked on Profile's Appearance card and kept per device under the key in `app/src/colorScheme.ts`. An inline script in `app/index.html` applies it before the first paint, so dark mode never flashes light; keep its key in step (a test checks). Every colour, shadow included, is a token in `app/src/styles/tokens.css` with a light and a dark value. Components use `var(--token)` only: no hex, `rgb()` or `light-dark()`. `app/tests/styles.test.ts` fails on any.
- **Tones:** `--practice` (orange), `--chats` (purple) and `--news` (pink) in `app/src/styles/tokens.css`, the same in light and dark. An area's colour comes from its tone token, never a hex in a component.
- **Empty states:** a tab whose sprint hasn't landed shows its `InfoPage` hero with a `ComingSoon` note ("Arrives in Sprint N"). Home and Practice keep the plain `EmptyState`.

## Python conventions

- Single quotes (ruff format, `quote-style = 'single'`), type hints everywhere, async all the way down.
- Pydantic models at every boundary. Models that parse what Claude or a client sends use `ConfigDict(extra='forbid')`.
- Responses use `response_model_exclude_none=True`, because Zod's `.optional()` rejects `null`.
- Routers live in `api/app/routers/`, one per area. DB access goes through `api/app/db.py` (engine, session dependency). Settings live in `api/app/settings.py`.
- **Migrations are reviewed by hand.** Autogenerate is a draft, never the final file. Every migration must downgrade cleanly.
- Constraint names follow the naming convention set on `MetaData` in `api/app/models/base.py`.

## Text and data rules

- Store text in NFC. Character positions inside a sentence are UTF-16 code units, the same units JavaScript's `text.slice()` uses, so the browser can cut words out of the text directly.
- `ANTHROPIC_API_KEY`, `OPENAI_API_KEY` and every other secret live only in `api/.env`. Never in `app/`, and never behind a `VITE_` prefix: Vite inlines those into the bundle.
- Use `127.0.0.1`, not `localhost`. On Windows, `localhost` can resolve to IPv6 and miss the server.
- `crypto.randomUUID()` exists only on HTTPS or `localhost`. When the app is opened from a phone over the LAN (`http://192.168…`), use the `uuid` package instead.

## Branches

The repo follows gitflow.

| Branch | What it holds |
| --- | --- |
| `main` | Releases only. Nothing is committed or merged here except a release. |
| `dev` | The integration branch. Every finished story is merged here. |
| `feature/<story-name>` | One branch per story, made from `dev`. The name is the story's title in kebab case, like `feature/free-chat`. |

- Start each story on a new feature branch made from the latest `dev`. Never commit straight to `dev` or `main`.
- Commits on a feature branch keep the sub-task key prefix (`LOCAL-0601 …`).
- A finished story goes into `dev` with a merge commit (`--no-ff`), only after its checks pass. Then delete its feature branch, locally and on GitHub.
- Work that isn't a story, such as a docs or tooling change, also gets its own short-lived branch made from `dev`.

## How to work in this repo

1. Read `CLAUDE.md`, the sprint's `README.md` and the story's spec. Make the story's feature branch from `dev`.
2. Plan the story first and show the plan before writing code.
3. Build one sub-task at a time. After each one, run its checks and commit. The commit message starts with the sub-task key, like `LOCAL-0101 Scaffold web/ with Vite, TanStack Router and Mantine`.
4. If the spec is ambiguous or contradicts this file, stop and ask. Don't guess, and don't widen the scope.
5. At the end of a story, go through its **Done when** list and say what passed and what didn't.

Dev environment: Windows with Docker Desktop and VS Code. Commands run natively on Windows (PowerShell or Git Bash) with the Windows installs of Node 22, uv and Docker, not inside WSL. Keep scripts shell-neutral (no POSIX-only syntax in npm scripts), and keep files LF (`.gitattributes`). CI runs on Linux, which catches anything that only works on Windows. A Windows Postgres 18 service holds port 5432 on the dev PC, so Docker Postgres is published on `127.0.0.1:5433` (CI uses its own service on 5432).
