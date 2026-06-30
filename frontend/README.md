# Smart Debugger - React Frontend

Modern React-based frontend for the AI-Powered GitHub Codebase Context Builder & RCA Platform.

## Features

- **Project Management**: Create and manage multiple projects
- **GitHub Integration**: Webhook setup for automatic repository sync
- **Issue Cards**: Visual display of GitHub issues with filtering
- **RCA Analysis**: AI-powered root cause analysis with detailed insights
- **Responsive Design**: Works on desktop and mobile devices

## Installation

```bash
cd frontend_react
npm install
```

## Development

```bash
npm run dev
```

The app will be available at `http://localhost:3000`

## Build for Production

```bash
npm run build
```

The built files will be in the `dist` directory.

## Project Structure

```
frontend_react/
├── src/
│   ├── components/       # Reusable components
│   │   ├── IssueCard.jsx
│   │   ├── ProjectForm.jsx
│   │   └── RCAPanel.jsx
│   ├── pages/           # Page components
│   │   ├── Dashboard.jsx
│   │   ├── ProjectPage.jsx
│   │   └── IssueDetails.jsx
│   ├── services/        # API services
│   │   └── api.js
│   ├── App.jsx          # Main app component
│   └── main.jsx         # Entry point
├── index.html
├── package.json
└── vite.config.js
```

## API Integration

The frontend communicates with the FastAPI backend running on `http://localhost:8001`.

All API calls are proxied through Vite's dev server for development.

## Workflow

1. **Dashboard**: View all projects or create a new one
2. **Project Page**: View GitHub issues as cards, filter by state, run RCA analysis
3. **Issue Details**: View detailed issue information and RCA results
