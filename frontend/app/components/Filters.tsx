'use client';

import { usePropStore } from '@/store/propStore';
import { useState } from 'react';

export default function Filters() {
  const { filters, setFilters } = usePropStore();
  const [isOpen, setIsOpen] = useState(false);
  
  return (
    <div className="mb-6">
      <button
        onClick={() => setIsOpen(!isOpen)}
        className="px-4 py-2 bg-white border rounded-lg hover:bg-gray-50"
      >
        {isOpen ? 'Hide' : 'Show'} Filters
      </button>
      
      {isOpen && (
        <div className="mt-4 p-4 bg-white border rounded-lg grid grid-cols-1 md:grid-cols-3 gap-4">
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              Player
            </label>
            <input
              type="text"
              value={filters.player}
              onChange={(e) => setFilters({ player: e.target.value })}
              placeholder="Search player..."
              className="w-full px-3 py-2 border rounded-md"
            />
          </div>
          
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              Stat Type
            </label>
            <select
              value={filters.stat}
              onChange={(e) => setFilters({ stat: e.target.value })}
              className="w-full px-3 py-2 border rounded-md"
            >
              <option value="">All</option>
              <option value="Points">Points</option>
              <option value="Rebounds">Rebounds</option>
              <option value="Assists">Assists</option>
              <option value="Pts+Rebs">Pts+Rebs</option>
              <option value="Pts+Asts">Pts+Asts</option>
              <option value="Pts+Rebs+Asts">Pts+Rebs+Asts</option>
            </select>
          </div>
          
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              Min Win %
            </label>
            <input
              type="number"
              min="0"
              max="100"
              value={filters.win}
              onChange={(e) => setFilters({ win: Number(e.target.value) })}
              className="w-full px-3 py-2 border rounded-md"
            />
          </div>
        </div>
      )}
    </div>
  );
}

