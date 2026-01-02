'use client';

import { Prop } from '@/store/propStore';

interface PropCardProps {
  prop: Prop;
}

export default function PropCard({ prop }: PropCardProps) {
  // Helper to safely get numeric value, handling null, undefined, and NaN
  const safeNumber = (val: number | null | undefined): number | null => {
    if (val === null || val === undefined) return null;
    if (typeof val !== 'number' || isNaN(val) || !isFinite(val)) return null;
    return val;
  };
  
  const winOver = safeNumber(prop.probabilities?.over);
  const winUnder = safeNumber(prop.probabilities?.under);
  const edgeOver = safeNumber(prop.ev?.edge_over);
  const edgeUnder = safeNumber(prop.ev?.edge_under);
  
  const hasProbabilities = winOver !== null || winUnder !== null;
  const hasEV = edgeOver !== null || edgeUnder !== null;
  
  const maxWin = winOver !== null && winUnder !== null ? Math.max(winOver, winUnder) : (winOver ?? winUnder ?? null);
  const maxEdge = edgeOver !== null && edgeUnder !== null ? Math.max(edgeOver, edgeUnder) : (edgeOver ?? edgeUnder ?? null);
  const direction = (winOver ?? 0) > (winUnder ?? 0) ? 'MORE' : 'LESS';
  const winPct = direction === 'MORE' ? winOver : winUnder;
  const edgePct = direction === 'MORE' ? edgeOver : edgeUnder;
  
  const formatPct = (p: number | null) => {
    if (p === null || isNaN(p) || !isFinite(p)) return 'N/A';
    return `${(p * 100).toFixed(1)}%`;
  };
  const formatEdge = (e: number | null) => {
    if (e === null || isNaN(e) || !isFinite(e)) return 'N/A';
    return `${e >= 0 ? '+' : ''}${(e * 100).toFixed(1)}%`;
  };
  
  const getTierColor = (tier?: string) => {
    switch (tier) {
      case 'elite': return 'bg-green-100 text-green-800';
      case 'strong': return 'bg-blue-100 text-blue-800';
      case 'caution': return 'bg-yellow-100 text-yellow-800';
      case 'avoid': return 'bg-red-100 text-red-800';
      default: return 'bg-gray-100 text-gray-800';
    }
  };
  
  return (
    <div className="bg-white border rounded-lg p-4 hover:shadow-md transition-shadow">
      <div className="flex items-start justify-between mb-2">
        <div>
          <h3 className="font-semibold text-gray-900">{prop.playerName}</h3>
          <p className="text-sm text-gray-600">{prop.statType}</p>
        </div>
        {prop.recommendation_tier && (
          <span className={`px-2 py-1 text-xs font-medium rounded ${getTierColor(prop.recommendation_tier)}`}>
            {prop.recommendation_tier}
          </span>
        )}
      </div>
      
      <div className="mb-3">
        <div className="flex items-center gap-2">
          <span className={`text-lg font-bold ${direction === 'MORE' ? 'text-green-600' : 'text-red-600'}`}>
            {direction === 'MORE' ? '↑' : '↓'}
          </span>
          <span className="text-lg font-bold">{prop.line}</span>
          <span className="text-sm text-gray-500">
            {prop.team} vs {prop.opponent}
          </span>
        </div>
      </div>
      
      {hasProbabilities || hasEV ? (
        <div className="space-y-2">
          {hasProbabilities && (
            <div className="flex justify-between text-sm">
              <span className="text-gray-600">Win %</span>
              <span className="font-semibold">{formatPct(winPct)}</span>
            </div>
          )}
          {hasEV && (
            <div className="flex justify-between text-sm">
              <span className="text-gray-600">Edge</span>
              <span className={`font-semibold ${edgePct !== null && edgePct >= 0 ? 'text-green-600' : 'text-red-600'}`}>
                {formatEdge(edgePct)}
              </span>
            </div>
          )}
          {prop.rationale && (
            <p className="text-xs text-gray-500 mt-2 line-clamp-2">{prop.rationale}</p>
          )}
        </div>
      ) : (
        <div className="text-sm text-gray-500">
          {prop.data_source === 'insufficient_data' || prop.rationale?.includes('cannot compute')
            ? prop.rationale || 'Insufficient data for prediction'
            : 'Calculating probabilities...'}
        </div>
      )}
    </div>
  );
}

