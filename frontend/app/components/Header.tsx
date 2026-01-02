'use client';

import { usePropStore } from '@/store/propStore';

export default function Header() {
  const { loading } = usePropStore();
  
  return (
    <header className="bg-white shadow-sm border-b">
      <div className="container mx-auto px-4 py-4">
        <div className="flex items-center justify-between">
          <h1 className="text-2xl font-bold text-gray-900">NBA Props</h1>
          <div className="flex items-center gap-4">
            <button className="px-4 py-2 text-sm font-medium text-gray-700 hover:text-gray-900">
              Filters
            </button>
            {loading && (
              <span className="text-sm text-gray-500">Loading...</span>
            )}
          </div>
        </div>
      </div>
    </header>
  );
}

