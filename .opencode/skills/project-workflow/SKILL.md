---
name: project-workflow
description: Master development governance skill for the Kinetix application. Must be read before starting any coding task. Enforces project analysis, backend and frontend architecture skills, feature implementation workflow, security, testing, Git practices, and CI/CD requirements.
---

# Master Project Workflow Skill

## 1. Purpose

This skill defines the mandatory development workflow for the entire project.

Every coding agent MUST read and follow this skill before creating, modifying, refactoring, reviewing, or deleting application code.

The objective is to maintain a:

- Modular architecture.
- Consistent codebase.
- Secure application.
- Reusable implementation.
- Contract-first API.
- Maintainable frontend and backend.
- Reliable testing process.
- Standardized Git workflow.
- Automated CI/CD pipeline.

This skill is the central entry point for all project development rules.

## 2. Mandatory Pre-Development Analysis

Before writing or modifying code, the agent MUST:

1. Read this master skill completely.
2. Inspect the existing project structure.
3. Read the relevant backend architecture skill.
4. Read the relevant frontend architecture skill.
5. Read any feature-specific workflow or supporting skills.
6. Inspect package.json and available scripts.
7. Inspect existing dependencies and configurations.
8. Inspect related existing implementations.
9. Identify reusable components, services, hooks, repositories, and utilities.
10. Understand the existing database schema and API contracts when relevant.
11. Identify security, validation, and testing requirements.
12. Prepare an implementation plan.

Do not begin implementation before understanding the existing architecture.

Do not assume that a feature or utility does not exist without searching the codebase.

## 3. Skill Hierarchy

Follow the skills in this order:

1. Project Workflow Skill - overall rules and development process.
2. Backend Architecture Skill - backend implementation standards.
3. Frontend Architecture Skill - frontend implementation standards.
4. Feature Workflow Skill - complete feature implementation and integration.
5. Git Workflow Skill - safe branching, commits, and pull requests.

Additional feature-specific skills may extend these rules.

If two skills conflict:

- Follow security requirements first.
- Follow this master skill for project-wide decisions.
- Follow the relevant architecture skill for layer-specific implementation.
- Identify unresolved conflicts before making architectural changes.

Never silently bypass a mandatory rule.

## 4. Project Architecture Rules

Every implementation MUST:

- Follow the existing modular architecture.
- Maintain clear separation of responsibilities.
- Reuse existing implementations.
- Avoid duplicated code.
- Avoid unnecessary dependencies.
- Avoid unnecessary abstractions.
- Use explicit TypeScript types.
- Follow consistent naming conventions.
- Keep functions and modules focused.
- Centralize reusable configuration.
- Follow established error-handling conventions.
- Include appropriate tests.

Never introduce a new architectural pattern for an individual feature without a clear reason and approval.

## 5. Backend Development Workflow

For every backend feature (Python + FastAPI — see the backend architecture skill):

1. Read the backend architecture skill.
2. Inspect existing routes, DTOs, services, repositories, transformers, and ports; reuse before creating.
3. Define the contract in code: Pydantic DTOs plus the route signature (`response_model`, status code, documented error responses) — FastAPI generates the OpenAPI document from these; never hand-write OpenAPI files.
4. Implement in layer order: ports/adapters (if new infrastructure) → repository → service → transformer → thin route handler wired through `api/deps.py`.
5. Keep runtime validation in Pydantic/FastAPI and errors in the centralized `AppError` handlers.
6. Add unit and integration tests for the touched layers.
7. Export the generated spec (`python scripts/export_openapi.py` from `backend/`) and regenerate the frontend SDK (`pnpm generate:sdk` from the repo root); inspect the generated diff.
8. Run the quality gates that actually exist in `pyproject.toml`: `ruff check`, `ruff format --check`, `mypy app`, `pytest`.

Mandatory layer separation (dependency direction):

Routes → Middleware → Services → Repositories / Infrastructure ports, with Transformers mapping entities to DTOs at the HTTP boundary

Responsibilities MUST follow the backend architecture skill.

The service layer handles business logic only.

The repository layer handles database operations only.

Infrastructure adapters handle third-party libraries (FAISS, BM25, embeddings, LLM, extraction) only, behind service-defined ports.

The transformer handles data mapping only.

Never duplicate API types manually — DTOs are defined once as Pydantic models, and the frontend consumes the generated SDK.

## 6. Frontend Development Workflow

For every frontend feature:

1. Read the frontend architecture skill.
2. Confirm the backend endpoint is completed.
3. Confirm the OpenAPI contract is updated.
4. Generate the frontend SDK using `pnpm generate:sdk`.
5. Verify the generated SDK and types.
6. Inspect reusable components in `shared`.
7. Implement feature hooks and API service integration.
8. Implement containers.
9. Implement presentation components.
10. Add loading, empty, success, and error states.
11. Add component and feature tests.
12. Run available lint, type-check, test, and build scripts.

Mandatory frontend separation:

Containers → Application logic and feature coordination.

Components → UI presentation only.

Shared → Reusable UI and design system.

API SDK → Generated backend contract integration.

Never put API logic inside presentation components.

Never put UI implementation inside containers.

Never create duplicate API types.

## 7. Complete Feature Workflow

A complete feature may require both backend and frontend work.

Follow this sequence:

1. Understand the feature requirements.
2. Inspect existing implementations.
3. Identify database and API changes.
4. Design or update the API contract (DTOs + route signatures; FastAPI generates OpenAPI from them).
5. Implement backend functionality.
6. Test the backend endpoint.
7. Generate the frontend SDK.
8. Implement frontend functionality.
9. Integrate frontend and backend.
10. Test the complete user workflow.
11. Verify authentication and authorization.
12. Verify error handling and validation.
13. Run all applicable quality checks.
14. Review the final changes.

Do not begin frontend API integration before the backend contract and endpoint are ready.

If the task is frontend-only and the required backend endpoint already exists, verify its contract and generate the SDK before implementation.

If the task is backend-only, do not create unnecessary frontend changes.

## 8. Security Requirements

Security is mandatory across the project.

- Never expose secrets.
- Never commit credentials.
- Validate untrusted input.
- Enforce authorization on the backend.
- Never rely exclusively on frontend permission checks.
- Avoid unsafe data handling.
- Use centralized authentication and error handling.
- Do not expose database errors or internal stack traces to clients.
- Follow secure dependency and configuration practices.

## 9. Code Quality Requirements

Before completing a task, verify:

- No duplicated functionality.
- No unnecessary hardcoded configuration.
- No manually duplicated API types.
- No unused imports or variables.
- No unsafe `any` usage without justification.
- No unnecessary dependencies.
- No unrelated changes.
- No accidental generated-file modifications.
- No architecture violations.
- No security issues.

Follow the project's established formatter, linter, and TypeScript configuration.

## 10. Testing Requirements

Choose tests according to the implementation.

Backend:
- OpenAPI validation.
- Repository tests.
- Service unit tests.
- Route endpoint integration tests.
- CRUD behavior tests.

Frontend:
- Component tests.
- Hook and container tests.
- API integration tests.
- User interaction tests.

Integration:
- End-to-end feature workflows.
- Authentication and authorization.
- Error and validation scenarios.

Never claim tests passed unless they were actually executed successfully.

## 11. Git and Pull Request Workflow

Follow the Git Workflow Skill.

- Check the current branch before starting.
- Do not work directly on protected branches.
- Use feature branches.
- Review changes before staging.
- Never stage unrelated user changes.
- Never force-push or perform destructive Git operations without explicit approval.
- Create meaningful commits.
- Raise a pull request against the configured target branch.
- Ensure the CI pipeline passes before merging.

## 12. CI Requirements

Every pull request MUST run the applicable automated checks.

The CI pipeline must progressively validate:

- OpenAPI specification.
- Generated types and SDK.
- Formatting.
- Linting.
- Type checking.
- Unit tests.
- Integration tests.
- Frontend build.
- Backend build.
- Security and dependency checks.

Not every check needs to be enabled before its corresponding project implementation exists.

The initial CI pipeline must validate the currently implemented project scope.

Do not create placeholder tests or fake build scripts merely to make CI pass.

## 13. Agent Execution Rules

Before coding, provide a short implementation plan containing:

1. Requirement understanding.
2. Existing files and modules affected.
3. Skills and architecture rules being applied.
4. Backend changes required.
5. Frontend changes required.
6. Tests and validations required.

During implementation:

- Follow the relevant skill completely.
- Reuse existing code.
- Avoid unrelated refactoring.
- Do not skip required generation steps.
- Do not silently change architecture.
- Ask for approval before destructive or broad structural changes.

After implementation, report:

1. Files created or modified.
2. Architecture followed.
3. API or database changes.
4. Tests executed and results.
5. Lint, format, type-check, and build results.
6. Any unresolved issues.

## Final Principle

Analyze first. Follow the architecture. Implement in the correct order. Reuse existing code. Test every change. Never bypass project rules for convenience.
