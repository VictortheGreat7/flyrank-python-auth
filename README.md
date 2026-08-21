# FlyRank Python Auth API

A FastAPI-based authentication and protected-resource API backed by Supabase Auth.
The project demonstrates email/password sign-up and sign-in flows, token-based access control with Bearer tokens, and protected endpoints for authenticated users. Interactive API available through Swagger UI (/docs).

## Setup Instructions

- Create a free account at [Supabase](https://supabase.com/) and spin up a new project.
- Install [uv](https://docs.astral.sh/uv/getting-started/installation/).
- Install `curl` for testing the API endpoints.

### Project Environment Setup

- Verify the `uv` installation:

```bash
uv --version
```

- From inside the project directory, install the dependencies and create the project virtual environment:

```bash
uv sync
```

### Environment Variables Setup

1. Create your local environment file from the example:

```bash
cp .env.example .env
```

2. Update .env with your Supabase values:

```env
SUPABASE_URL=your_project_url
SUPABASE_KEY=your_anon_key
```

#### Variable details:

- SUPABASE_URL: Your Supabase project URL.
- SUPABASE_KEY: Your Supabase anon/public API key.
- PORT: Local development port used by the FastAPI dev server.

### Run The App (One Command)

Use this single command to start the FastAPI development server:

```bash
uv run fastapi dev main.py --port 3000
```

After startup, use these to view in the browser:

- Swagger UI: http://localhost:3000/docs
- OpenAPI JSON: http://localhost:3000/openapi.json

## API Reference

The table below covers five core endpoints and whether authentication is required.

| Method | Endpoint | Purpose | Auth Required |
|---|---|---|---|
| POST | /auth/signup | Register a new user account | No |
| POST | /auth/login | Sign in and receive access/refresh tokens | No |
| POST | /auth/logout | Log out and revokes the current session's refresh token | Yes (Bearer token) |
| GET | /public/info | Public info endpoint | No |
| GET | /protected/profile | Return current authenticated user profile | Yes (Bearer token) |

## Swagger Screenshot

![Swagger UI](screenshots/swagger_ui.png)

## Lessons

- A JWT contains a header (with information on the signing algorithm), payload of claims (such as a user's email, the issuer, issuance date, expiry date, e.t.c), and a signature for verifying the JWT's authenticity and integrity.
- Because the payload is only encoded, not encrypted, anyone who has the token can decode and read it, so you should never put passwords, API keys, or other sensitive secrets inside a JWT.
- Supabase default expiry for JWT tokens is one hour.
- Logging out only revokes the refresh token. For stateless JWTs like the one used here, the API server, by default, still accepts unexpired access tokens.