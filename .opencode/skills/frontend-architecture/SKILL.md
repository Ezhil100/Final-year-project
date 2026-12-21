---
name: frontend-architecture
description: Enforces a modular, reusable, secure, and consistent React frontend architecture using a strict Container and Components separation, shadcn/ui, centralized shared UI components, and a generated API SDK. Use before creating, modifying, reviewing, or refactoring frontend pages, components, containers, hooks, API integrations, or UI features.
---

# Frontend Architecture Skill

## 1. Purpose

Build and maintain a clean, modular, scalable, reusable, secure, and consistent frontend application.

Every frontend implementation MUST follow:

- Strict two-layer architecture: Containers and Components.
- Clear separation of UI and application logic.
- shadcn/ui as the primary UI component foundation.
- Centralized reusable UI components inside `shared`.
- Generated API SDK as the source of backend API integration and types.
- No duplicated API types or hardcoded configuration.
- Consistent design system across the entire application.
- Reusable hooks and utilities.
- Secure API communication and input handling.
- Maintainable and testable code.

These rules apply to every page, feature, component, form, API integration, and UI modification.

---

## 2. Mandatory Development Workflow

Frontend development MUST follow this order.

### Step 1: Complete the Backend Endpoint

Before starting frontend implementation:

1. Confirm that the required backend endpoint is completed.
2. Confirm that its OpenAPI contract is updated.
3. Confirm that the backend endpoint follows the backend architecture skill.
4. Confirm request and response schemas.
5. Confirm authentication and authorization requirements.
6. Confirm error response structures.

Do not independently invent frontend API contracts.

### Step 2: Generate the Frontend SDK

Before implementing frontend API integration, generate the SDK using:

```bash
pnpm generate:sdk
```

The SDK MUST reuse the existing backend OpenAPI contract and generated types.

After generation:

1. Verify that SDK generation completed successfully.
2. Verify that request and response types are available.
3. Verify that endpoint functions are generated correctly.
4. Verify that authentication handling is compatible with the application.
5. Verify that generated files are not manually modified.
6. Resolve generation errors before proceeding.

If the generation script does not exist:

- Inspect `package.json` and the existing SDK tooling.
- Do not invent a generation command or replace the existing tooling.
- Report the missing configuration.
- Request approval before introducing or modifying SDK generation infrastructure.

### Step 3: Implement the Frontend

Only after the SDK is successfully generated:

1. Create or update the feature container.
2. Create the required UI components.
3. Reuse existing components from `shared`.
4. Integrate the generated SDK through the API integration layer.
5. Implement loading, success, empty, and error states.
6. Add tests.
7. Verify consistency with existing application patterns.

---

## 3. Two-Layer Architecture

The frontend MUST maintain exactly two primary presentation layers:

1. Containers
2. Components

Both layers have separate responsibilities.

### 3.1 Containers

Containers manage application behavior and logic.

Containers MUST:

- Manage feature-level state.
- Handle user interactions.
- Call application hooks.
- Integrate with the generated SDK through the API layer.
- Manage loading and error states.
- Handle form submission workflows.
- Coordinate data between components.
- Handle navigation and feature-level permissions.
- Pass required data and callbacks to components.

Containers MUST NOT:

- Contain UI markup or visual components.
- Implement styling.
- Define reusable visual elements.
- Duplicate business logic.
- Directly implement API request logic when an API integration layer exists.
- Contain large amounts of JSX.

A container should compose components and pass their required props.

Example:

```tsx
export function UserContainer() {
  const {
    users,
    isLoading,
    error,
    createUser,
  } = useUsers();

  const handleCreateUser = (data: CreateUserRequest) => {
    createUser(data);
  };

  return (
    <UserView
      users={users}
      isLoading={isLoading}
      error={error}
      onCreateUser={handleCreateUser}
    />
  );
}
```

The example illustrates the responsibility boundary. `UserView` is a UI component, not a container.

### 3.2 Components

Components MUST contain UI only.

Components MUST:

- Render the interface.
- Receive data through props.
- Receive actions through callback props.
- Use reusable UI elements from `shared`.
- Follow the application's design system.
- Remain small, readable, and reusable.
- Support appropriate loading, empty, disabled, and error visual states.

Components MUST NOT:

- Call APIs.
- Import or invoke the generated SDK.
- Contain business logic.
- Manage feature-level application workflows.
- Handle authentication or authorization decisions.
- Contain database or backend logic.
- Duplicate application state management.
- Define their own inconsistent versions of shared UI elements.

Small presentation-only state is allowed when necessary, such as toggling a dropdown or controlling a visual tab.

Example:

```tsx
interface UserViewProps {
  users: User[];
  isLoading: boolean;
  error?: string;
  onCreateUser: (data: CreateUserRequest) => void;
}

export function UserView({
  users,
  isLoading,
  error,
  onCreateUser,
}: UserViewProps) {
  if (isLoading) {
    return <UserLoadingState />;
  }

  if (error) {
    return <UserErrorState message={error} />;
  }

  return (
    <section>
      <UserList users={users} />

      <SharedButton onClick={() => {}}>
        Create User
      </SharedButton>
    </section>
  );
}
```

The example is illustrative. Real event handlers must invoke the appropriate callback and pass the required data.

---

## 4. Suggested Project Structure

Follow the existing project structure where possible. Do not restructure the entire application unnecessarily.

A recommended structure:

```text
src/
│
├── app/
│   ├── routes/
│   ├── providers/
│   └── layouts/
│
├── features/
│   ├── users/
│   │   ├── containers/
│   │   │   └── UserContainer.tsx
│   │   │
│   │   ├── components/
│   │   │   ├── UserView.tsx
│   │   │   ├── UserList.tsx
│   │   │   └── UserForm.tsx
│   │   │
│   │   ├── hooks/
│   │   │   └── useUsers.ts
│   │   │
│   │   ├── services/
│   │   │   └── user.service.ts
│   │   │
│   │   ├── schemas/
│   │   ├── types/
│   │   └── index.ts
│   │
│   └── dashboard/
│       ├── containers/
│       ├── components/
│       ├── hooks/
│       └── index.ts
│
├── shared/
│   ├── components/
│   │   ├── ui/
│   │   │   ├── button.tsx
│   │   │   ├── input.tsx
│   │   │   ├── dialog.tsx
│   │   │   └── ...
│   │   │
│   │   ├── SharedButton.tsx
│   │   ├── SharedInput.tsx
│   │   ├── SharedDialog.tsx
│   │   ├── SharedTable.tsx
│   │   └── SharedCard.tsx
│   │
│   ├── hooks/
│   ├── constants/
│   ├── utils/
│   ├── types/
│   └── styles/
│
├── api/
│   ├── client.ts
│   ├── sdk/
│   ├── interceptors/
│   └── index.ts
│
├── config/
│   └── app.config.ts
│
└── main.tsx
```

Important:

- `features/` contains feature-specific containers, components, hooks, and services.
- `shared/` contains reusable UI components and application-wide utilities.
- `api/` contains API client configuration and generated SDK integration.
- `config/` contains centralized application configuration.
- Do not put feature-specific UI inside `shared/`.
- Do not place container logic inside `shared/components/`.

---

## 5. shadcn/ui Standards

Use shadcn/ui as the primary foundation for UI development.

Rules:

1. Check whether an appropriate shadcn/ui component already exists before creating a new one.
2. Reuse existing components.
3. Extend existing components through supported variants and composition.
4. Avoid unnecessary custom implementations.
5. Keep shadcn/ui primitives inside `shared/components/ui/`.
6. Create application-level reusable components inside `shared/components/`.
7. Do not duplicate the same UI implementation across features.

Do not directly modify shadcn primitives for individual feature requirements when a wrapper or variant can solve the problem.

---

## 6. Shared Design System

The `shared` directory is the single source of truth for reusable UI patterns.

Every common UI element MUST be centralized and reused.

### 6.1 Shared Button

All buttons MUST use the centralized shared button implementation.

Button styling must never be independently recreated throughout feature components.

Example:

```tsx
import { Button } from "@/shared/components/ui/button";

export function SharedButton({
  children,
  ...props
}: React.ComponentProps<typeof Button>) {
  return (
    <Button
      className="rounded-full"
      {...props}
    >
      {children}
    </Button>
  );
}
```

All application buttons should use the shared implementation or approved variants.

### Button Requirements

- Rounded button design.
- Consistent height and padding.
- Consistent font weight.
- Consistent typography.
- Consistent hover and focus states.
- Consistent disabled states.
- Consistent loading behavior.
- Consistent icon positioning.
- Consistent variant definitions.

Create reusable variants such as:

- Primary
- Secondary
- Outline
- Ghost
- Destructive
- Link

Do not create a new button style for each feature.

If the design changes, update the shared implementation rather than modifying every individual page.

### 6.2 Other Shared Components

Centralize common UI elements, including:

- Inputs
- Textareas
- Selects
- Dropdowns
- Dialogs
- Modals
- Cards
- Tables
- Badges
- Tooltips
- Tabs
- Form fields
- Pagination
- Search inputs
- Loading indicators
- Empty states
- Error states
- Confirmation dialogs

### 6.3 Design Tokens

Use centralized design tokens for:

- Colors
- Typography
- Font sizes
- Spacing
- Border radius
- Shadows
- Component heights
- Breakpoints
- Transitions

Use the existing theme and CSS variables wherever possible.

Never introduce arbitrary values repeatedly across components when a shared design token is appropriate.

---

## 7. SDK and API Integration

The generated SDK is the source of truth for frontend communication with the backend.

Mandatory rules:

- Generate the SDK before implementing a frontend feature that consumes a completed backend endpoint.
- Use generated endpoint functions.
- Reuse generated request and response types.
- Never manually recreate backend response interfaces.
- Never duplicate endpoint definitions.
- Never use `any` to bypass generated type errors.
- Do not modify generated SDK files manually.
- Keep API client configuration centralized.

Recommended flow:

```text
Container
    |
    v
Feature Hook
    |
    v
API Service
    |
    v
Generated SDK
    |
    v
Backend API
```

Example:

```tsx
// Feature hook

export function useUsers() {
  const query = useQuery({
    queryKey: ["users"],
    queryFn: () => userService.getUsers(),
  });

  return query;
}
```

```tsx
// API service

export const userService = {
  getUsers: () => generatedSdk.getUsers(),
};
```

The generated SDK method names are illustrative. Use the actual generated SDK methods.

Use the application's existing data-fetching library and conventions. Do not introduce another library unnecessarily.

---

## 8. No Hardcoded Values

Avoid duplicated and scattered hardcoded values throughout the codebase.

Centralize application-wide values such as:

- API base URLs.
- Environment configuration.
- Route definitions.
- Permission identifiers.
- Role identifiers.
- Application-wide enums.
- Feature flags.
- Shared validation constraints.
- Reusable labels where localization is required.
- Design tokens.
- Pagination defaults.

Use:

- Environment variables for environment-specific configuration.
- Centralized constants for shared application values.
- Generated SDK types for API contracts.
- Shared route definitions for navigation.
- Shared permission definitions for access-control identifiers.

Never hardcode:

- API URLs in feature components.
- Authentication secrets.
- Access tokens.
- Database credentials.
- Repeated role or permission strings.
- Backend response structures.
- Duplicated configuration values.

Do not confuse centralization with removing all literals. Local UI text, simple calculations, and component-specific values may remain inline when they are genuinely local and not duplicated configuration.

---

## 9. Security Standards

Frontend code MUST follow secure development practices.

### Authentication

- Use the application's established authentication flow.
- Never expose secrets or private credentials in frontend code.
- Do not store sensitive credentials in local storage.
- Handle token lifecycle through the approved authentication mechanism.
- Handle expired sessions consistently.

### Authorization

- Use backend authorization as the security authority.
- Frontend permission checks are for UI behavior only.
- Never rely on hidden buttons or routes as the only access-control mechanism.

### API Security

- Use centralized API client configuration.
- Handle unauthorized and forbidden responses consistently.
- Avoid exposing internal server errors.
- Do not log tokens, passwords, or sensitive information.
- Validate and safely handle user input.
- Avoid unsafe HTML rendering.
- Never trust client-provided permissions or role information.

### Environment Variables

- Keep public frontend configuration separate from secrets.
- Never expose private environment variables through frontend build configuration.
- Do not commit `.env` files containing secrets.

---

## 10. State Management

Follow the existing application state-management approach.

Use the appropriate state scope:

- Component state for presentation-only behavior.
- Feature hooks for feature-level state and workflows.
- Shared state management only for genuinely application-wide state.
- Server-state management for API data.

Rules:

- Avoid unnecessary global state.
- Avoid duplicating server data in multiple state stores.
- Keep state ownership clear.
- Keep data-fetching logic out of presentation components.
- Handle loading, error, success, and empty states consistently.

---

## 11. Code Quality and Reusability

Every implementation MUST follow:

- Single Responsibility Principle.
- DRY: Don't Repeat Yourself.
- Reusable component composition.
- Clear naming conventions.
- Small and focused functions.
- Explicit TypeScript types.
- Consistent import organization.
- No unused imports or variables.
- No unnecessary dependencies.
- No duplicate implementations.
- No unnecessary abstraction.

Avoid:

- Large monolithic components.
- Business logic inside UI components.
- UI markup inside containers.
- Direct API calls inside components.
- Duplicated styling.
- Repeated API types.
- Unnecessary `any` types.
- Unsafe type assertions.
- Unnecessary prop drilling when composition or hooks are more appropriate.
- Overengineering simple components.

Do not create abstractions without a real reuse or maintainability benefit.

---

## 12. Testing Requirements

Every feature should include appropriate tests.

### Component Tests

Test:

- Rendering.
- Props.
- User interactions.
- Loading states.
- Empty states.
- Error states.
- Disabled states.
- Accessibility behavior.

### Container and Hook Tests

Test:

- Data loading.
- API success.
- API failure.
- State transitions.
- User actions.
- Permission-dependent behavior.

### Integration Tests

Verify:

- Container-to-component communication.
- Feature hook-to-service integration.
- SDK integration.
- Form submission.
- Error handling.

Use the testing tools already established in the project. Do not introduce a new testing framework without a clear reason.

---

## 13. Mandatory Feature Development Workflow

For every new frontend feature:

1. Verify that the backend endpoint is completed.
2. Verify that the OpenAPI contract is updated.
3. Run `pnpm generate:sdk`.
4. Verify generated SDK methods and types.
5. Create or update the feature structure.
6. Implement feature hooks and API service integration.
7. Implement the container.
8. Implement presentation-only components.
9. Reuse UI components from `shared`.
10. Follow centralized design tokens.
11. Implement loading, error, success, and empty states.
12. Add component and feature tests.
13. Run lint, type-check, and test scripts available in the project.
14. Review for duplicated code, hardcoded configuration, and security issues.

Do not skip SDK generation when the backend contract changes.

---

## 14. Definition of Done

A frontend feature is complete only when:

- [ ] Backend endpoint is completed.
- [ ] OpenAPI contract is updated.
- [ ] SDK generation succeeds.
- [ ] Generated API types are reused.
- [ ] Container contains no UI implementation.
- [ ] Components contain no API or business logic.
- [ ] Shared UI components are reused.
- [ ] Button styles come from the shared implementation.
- [ ] Design tokens are consistently used.
- [ ] No duplicated API types exist.
- [ ] No scattered configuration or duplicated constants exist.
- [ ] Authentication and authorization behavior is secure.
- [ ] Loading, success, error, and empty states are handled.
- [ ] Tests pass.
- [ ] Lint and type-check pass.
- [ ] No unnecessary dependencies or abstractions are introduced.

---

## 15. Agent Instructions

Before implementing any frontend task:

1. Inspect the existing project architecture.
2. Read `package.json` and existing scripts.
3. Inspect existing shadcn/ui components.
4. Inspect the shared design system.
5. Inspect the generated SDK and its configuration.
6. Read the backend architecture skill.
7. Follow existing conventions wherever possible.

When implementing:

- Never bypass the two-layer architecture.
- Never place UI components inside containers.
- Never place container logic inside presentation components.
- Never recreate an existing shared component.
- Never manually duplicate generated API types.
- Never modify generated SDK files manually.
- Never introduce inconsistent button styles.
- Never expose secrets.
- Never refactor unrelated modules unnecessarily.

If an existing project convention conflicts with this skill, identify the conflict and explain the proposed change before making a broad architectural modification.

---

## Final Principle

**Containers control behavior. Components display UI. Shared owns reusable design. The generated SDK owns API contracts.**

Every frontend feature must follow this separation to maintain a consistent, secure, scalable, and maintainable application.
