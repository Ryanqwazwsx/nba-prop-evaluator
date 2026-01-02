import { create } from 'zustand';

export interface Prop {
  playerId: string;
  playerName: string;
  statType: string;
  line: number;
  team?: string;
  opponent?: string;
  gameTime?: string;
  probabilities?: {
    over?: number;
    under?: number;
    data_source?: string;
  };
  ev?: {
    edge_over?: number;
    edge_under?: number;
  };
  rationale?: string;
  model_confidence?: number;
  recommendation_tier?: string;
  data_source?: string;
}

interface PropStore {
  props: Prop[];
  loading: boolean;
  progress: { completed: number; total: number; percent: number };
  filters: {
    stat: string;
    dir: string;
    win: number;
    edge: number;
    player: string;
  };
  sort: { field: string; direction: 'asc' | 'desc' };
  setProps: (props: Prop[]) => void;
  addProp: (prop: Prop) => void;
  setLoading: (loading: boolean) => void;
  setProgress: (progress: { completed: number; total: number; percent: number }) => void;
  setFilters: (filters: Partial<PropStore['filters']>) => void;
  setSort: (sort: Partial<PropStore['sort']>) => void;
  loadProps: () => void;
}

export const usePropStore = create<PropStore>((set, get) => ({
  props: [],
  loading: false,
  progress: { completed: 0, total: 0, percent: 0 },
  filters: {
    stat: '',
    dir: '',
    win: 0,
    edge: 0,
    player: '',
  },
  sort: { field: 'win', direction: 'desc' },
  
  setProps: (props) => set({ props }),
  
  addProp: (prop) => set((state) => ({ props: [...state.props, prop] })),
  
  setLoading: (loading) => set({ loading }),
  
  setProgress: (progress) => {
    const percent = progress.total > 0 
      ? Math.round((progress.completed / progress.total) * 100) 
      : 0;
    set({ progress: { ...progress, percent } });
  },
  
  setFilters: (filters) => set((state) => ({
    filters: { ...state.filters, ...filters }
  })),
  
  setSort: (sort) => set((state) => ({
    sort: { ...state.sort, ...sort }
  })),
  
  loadProps: () => {
    const state = get();
    if (state.loading) return; // Prevent multiple connections
    
    set({ loading: true, props: [], progress: { completed: 0, total: 0, percent: 0 } });
    
    const eventSource = new EventSource('/api/props');
    
    eventSource.onmessage = (event) => {
      try {
        // #region agent log
        fetch('http://127.0.0.1:7244/ingest/46499982-3387-4595-9983-bc9bbc90da77',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({location:'propStore.ts:89',message:'SSE event received',data:{eventDataLength:event.data?.length,eventDataPreview:event.data?.substring(0,200),eventDataType:typeof event.data},timestamp:Date.now(),sessionId:'debug-session',runId:'run1',hypothesisId:'JSON_PARSE'})}).catch(()=>{});
        // #endregion
        const data = JSON.parse(event.data);
        // #region agent log
        fetch('http://127.0.0.1:7244/ingest/46499982-3387-4595-9983-bc9bbc90da77',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({location:'propStore.ts:92',message:'JSON parse success',data:{dataType:data.type,hasData:!!data.data},timestamp:Date.now(),sessionId:'debug-session',runId:'run1',hypothesisId:'JSON_PARSE'})}).catch(()=>{});
        // #endregion
        
        if (data.type === 'start') {
          set({ progress: { completed: 0, total: data.total, percent: 0 } });
        } else if (data.type === 'progress') {
          set({ 
            progress: { 
              completed: data.completed, 
              total: data.total, 
              percent: data.percent || 0 
            } 
          });
        } else if (data.type === 'prop') {
          get().addProp(data.data);
        } else if (data.type === 'complete') {
          set({ loading: false });
          eventSource.close();
        }
      } catch (error) {
        // #region agent log
        fetch('http://127.0.0.1:7244/ingest/46499982-3387-4595-9983-bc9bbc90da77',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({location:'propStore.ts:110',message:'JSON parse error',data:{error:String(error),eventData:event.data?.substring(0,500),eventDataLength:event.data?.length},timestamp:Date.now(),sessionId:'debug-session',runId:'run1',hypothesisId:'JSON_ERROR'})}).catch(()=>{});
        // #endregion
        console.error('Error parsing SSE data:', error, 'Raw data:', event.data?.substring(0, 200));
      }
    };
    
    eventSource.onerror = (error) => {
      console.error('SSE error:', error);
      set({ loading: false });
      eventSource.close();
    };
  },
}));

