# NBA Prop Evaluator - Next.js Frontend

Modern React frontend for the NBA Prop Evaluator application.

## Setup

```bash
# Install dependencies
npm install

# Run development server
npm run dev

# Build for production
npm run build

# Start production server
npm start
```

## Features

- **Next.js 14** - React framework with App Router
- **TypeScript** - Type-safe development
- **Zustand** - State management
- **Server-Sent Events** - Real-time prop updates
- **Responsive Design** - Mobile-friendly UI

## Development

The frontend runs on `http://localhost:3000` and proxies API requests to the FastAPI backend at `http://localhost:8000`.

## Migration from Vanilla JS

The original UI in `ui/` is being migrated to this Next.js application. Key components:

- `app/page.tsx` - Main prop listing page
- `app/components/` - React components
- `app/store/` - Zustand state management
- `app/hooks/` - Custom React hooks

