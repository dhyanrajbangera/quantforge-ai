# Google sign-in setup

The site has a public entry screen, a separate Google sign-in screen, and an authenticated research
workspace. The API verifies Google ID-token signatures and audience, requires a verified email,
checks a per-login nonce, then creates a signed, HTTP-only, same-site session cookie. Research API
routes return `401` until that session is present. No Google password or client secret is handled
by this app.

## Local setup

1. In Google Cloud Console, configure an OAuth **Web application** client and add these authorized
   JavaScript origins: `http://localhost:5173` and `http://127.0.0.1:5173`.
2. Copy `.env.example` to `.env` and set `GOOGLE_CLIENT_ID` and a random `SESSION_SECRET`.
3. Copy `frontend/.env.example` to `frontend/.env.local`; set `VITE_GOOGLE_CLIENT_ID` to the same
   client ID.
4. Restart the API and Vite dev server, then open `http://127.0.0.1:5173` and choose **Sign in**.

Install server dependencies with `python -m pip install -e .` before starting the API. This installs
the Google token verifier and signed-cookie middleware.

The local `.env` files are ignored by Git. To create a strong session secret with Python, run
`python -c "import secrets; print(secrets.token_urlsafe(48))"` and place the output in `.env`.

For deployment, add the production HTTPS origin to Google Cloud Console, set `COOKIE_HTTPS_ONLY=true`,
use a private strong `SESSION_SECRET`, and provide the client ID through the server and frontend
environment. Do not commit either local env file. Sessions last up to 12 hours and are signed by the
API; without a configured session secret, the server generates an ephemeral one at startup and
sessions expire when that process restarts.
