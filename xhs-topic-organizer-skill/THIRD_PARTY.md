# Third-Party Runtime

The bootstrapper installs these packages into `.runtime/`; their source code is not
copied into this repository.

- `@jackwener/opencli` 1.8.6, Apache-2.0, https://github.com/jackwener/opencli
- `@larksuite/cli` 1.0.70, MIT, https://github.com/larksuite/cli
- Node.js 22.23.1 when no suitable local Node is available, Node.js license,
  https://nodejs.org/

Each user supplies their own browser login and Feishu authorization. This package does
not contain cookies, access tokens, application secrets, or account sessions.
