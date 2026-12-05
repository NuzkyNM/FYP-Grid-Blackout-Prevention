# Grid Blackout Prevention – Login Portal

This folder contains the React + Vite frontend for the **AI-Powered Grid Blackout Prevention System**. It provides the user-facing login portal and communicates with the project's Flask authentication API.

For the complete project overview, Python environment setup, grid simulation, AI models, Streamlit dashboard, and integrated controller instructions, see the [main project README](../README.md).

## Technology Stack

- React
- JavaScript
- Vite
- Tailwind CSS
- npm

## Prerequisites

- Node.js (use a version compatible with the Vite version in `package.json`)
- npm
- The project's Flask authentication API, when testing the login flow

Check your installed versions:

```bash
node --version
npm --version
```

## Installation

Open a terminal in this `login-portal` directory and install the frontend dependencies:

```bash
npm install
```

Keep `package-lock.json` in version control. Do not commit the generated `node_modules/` directory.

## Run the Development Server

From this directory, run:

```bash
npm run dev
```

Vite prints the local development URL in the terminal. It is commonly:

```text
http://localhost:5173
```

Open that address in your browser. Keep the terminal running while using the development version.

## Flask API Connection

The login portal relies on the Flask authentication API provided by the main project. Start the API using the instructions in the [main README](../README.md).

If the frontend cannot communicate with the API, check:

1. The Flask API is running.
2. The API address and port configured in the frontend source match the address where Flask is running.
3. The browser console and Flask terminal for network, CORS, or API errors.

The authentication implementation is intended for a local academic demonstration. Do not expose demonstration credentials, fixed tokens, or the current demo authentication flow as production authentication.

## Production Build

To create an optimised frontend build, run:

```bash
npm run build
```

Vite writes the generated production files to the `dist/` directory by default.

To preview the production build locally:

```bash
npm run preview
```

## Main Files

- `public/` – static public assets
- `src/` – React application source code
- `index.html` – Vite HTML entry point
- `package.json` – project metadata and npm scripts
- `package-lock.json` – locked npm dependency tree
- `vite.config.js` – Vite configuration
- `tailwind.config.js` – Tailwind CSS configuration

Your actual folder may contain additional configuration files.

## Troubleshooting

| Issue | What to check |
|---|---|
| `npm` or `node` is not recognised | Install Node.js, reopen the terminal, and check the versions. |
| Dependencies fail to install | Check your internet connection and Node.js compatibility with the Vite version in `package.json`. |
| Port 5173 is already in use | Use the alternative local URL printed by Vite, or stop the process using that port. |
| Login request fails | Confirm the Flask API is running and the frontend is configured with the correct API address. |
| Changes do not appear | Check the browser console and Vite terminal for errors, then refresh the page. |
| Production build fails | Read the first error reported by `npm run build` and resolve missing dependencies or source-code errors. |

## License

This frontend is part of the main project and is distributed under the terms of the [MIT License](../LICENSE), subject to any separate licences that apply to third-party components or assets.

---

For the full application setup and usage instructions, return to the [main project README](../README.md).
