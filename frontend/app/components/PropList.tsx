'use client';

import { usePropStore, Prop } from '@/store/propStore';
import PropCard from './PropCard';

interface PropListProps {
  props: Prop[];
}

export default function PropList({ props }: PropListProps) {
  const { filters, sort } = usePropStore();
  
  // Filter props
  const filteredProps = props.filter((p) => {
    const winOver = p.probabilities?.over || 0;
    const winUnder = p.probabilities?.under || 0;
    const edgeOver = p.ev?.edge_over || 0;
    const edgeUnder = p.ev?.edge_under || 0;
    const maxWin = Math.max(winOver, winUnder);
    const maxEdge = Math.max(edgeOver, edgeUnder);

    if (filters.stat && p.statType.toLowerCase() !== filters.stat.toLowerCase()) return false;
    if (filters.player && !p.playerName.toLowerCase().includes(filters.player.toLowerCase())) return false;
    
    if (p.probabilities) {
      if (filters.dir === 'MORE' && winOver < 0.5) return false;
      if (filters.dir === 'LESS' && winUnder < 0.5) return false;
      if (filters.win && maxWin < filters.win / 100) return false;
      if (filters.edge && maxEdge < filters.edge / 100) return false;
    }
    return true;
  });
  
  // Sort props
  const sortedProps = [...filteredProps].sort((a, b) => {
    const aWin = Math.max(a.probabilities?.over || 0, a.probabilities?.under || 0);
    const bWin = Math.max(b.probabilities?.over || 0, b.probabilities?.under || 0);
    
    if (sort.field === 'win') {
      return sort.direction === 'desc' ? bWin - aWin : aWin - bWin;
    }
    return 0;
  });
  
  if (sortedProps.length === 0) {
    return (
      <div className="text-center py-12 text-gray-500">
        No props match your filters
      </div>
    );
  }
  
  return (
    <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
      {sortedProps.map((prop) => (
        <PropCard key={`${prop.playerId}-${prop.statType}-${prop.line}`} prop={prop} />
      ))}
    </div>
  );
}

