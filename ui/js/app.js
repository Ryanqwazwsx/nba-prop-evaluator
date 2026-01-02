const API_BASE = "/api";

// Allowed stat categories - only these will be shown
// Categories: Rebounds, Assists, Fantasy Score, Combo Stats (PRA), Turnovers, Points
const ALLOWED_CATEGORY_KEYWORDS = [
  // Rebounds
  "rebound", "rebs", "reb",
  // Assists
  "assist", "asts", "ast",
  // Fantasy Score
  "fantasy",
  // Combo Stats (PRA / Pts+Rebs+Ast)
  "pra", "pts+rebs+asts", "points+rebounds+assists",
  // Turnovers
  "turnover", "tov",
  // Points
  "point", "pts"
];

function isAllowedCategory(statType) {
  if (!statType) return false;
  
  const statLower = statType.toLowerCase().trim();
  const statNormalized = statLower.replace(/\s+/g, "").replace(/-/g, "").replace(/_/g, "").replace(/\+/g, "");
  
  // Check for exact keyword matches (handles plurals and variations)
  for (const keyword of ALLOWED_CATEGORY_KEYWORDS) {
    const keywordNormalized = keyword.replace(/\s+/g, "").replace(/-/g, "").replace(/_/g, "").replace(/\+/g, "");
    
    // Exact match (handles "Points", "points", "PTS", etc.)
    if (statLower === keyword || statLower === keyword + "s") {
      return true;
    }
    
    // Normalized match (handles "Pts+Rebs+Asts", "PRA", etc.)
    if (statNormalized === keywordNormalized || statNormalized === keywordNormalized + "s") {
      return true;
    }
    
    // Contains match (handles "Fantasy Score", "Total Points", etc.)
    if (statLower.includes(keyword) || statNormalized.includes(keywordNormalized)) {
      return true;
    }
  }
  
  // Special handling for PRA and combo stats variations
  if (statNormalized.includes("pra") || statNormalized.includes("ptsrebsasts")) {
    return true;
  }
  
  // Check for combo patterns (Points+Rebounds+Assists variations)
  if (statNormalized.includes("point") && statNormalized.includes("rebound") && statNormalized.includes("assist")) {
    return true;
  }
  
  return false;
}

const state = {
  props: [],
  filters: { stat: "", dir: "", win: 0, edge: 0, player: "" },
  sort: { field: "win", direction: "desc" },
  loading: false,
};

// Store current EventSource connection so we can close it on reload
let currentEventSource = null;

const el = (id) => document.getElementById(id);

function formatPct(p) {
  return `${(p * 100).toFixed(1)}%`;
}

function showLoading() {
  const list = el("props-list");
  const loading = el("loading-indicator");
  if (loading) {
    loading.classList.remove("hidden");
    // Ensure loading is visible even if list was cleared
    if (!list.contains(loading)) {
      list.appendChild(loading);
    }
  } else {
    // Create loading indicator if it doesn't exist
    const loadingDiv = document.createElement("div");
    loadingDiv.id = "loading-indicator";
    loadingDiv.className = "loading-container";
    loadingDiv.innerHTML = `
      <div class="spinner"></div>
      <div class="loading-text" id="loading-progress-text">Loading props...</div>
    `;
    list.appendChild(loadingDiv);
  }
}

function hideLoading() {
  const loading = el("loading-indicator");
  if (loading) {
    loading.classList.add("hidden");
  }
}

function updateProgressText(completed, total) {
  const progressText = el("loading-progress-text");
  if (progressText && total > 0) {
    const percent = Math.round((completed / total) * 100);
    progressText.textContent = `Loading props... ${completed}/${total} (${percent}%)`;
  } else if (progressText) {
    progressText.textContent = `Loading props... ${completed} processed`;
  }
}

function render() {
  const list = el("props-list");
  
  // Don't hide loading if we're still loading
  if (!state.loading) {
    hideLoading();
  }
  
  // Clear list but preserve loading indicator structure
  const loading = el("loading-indicator");
  list.innerHTML = "";
  if (loading && state.loading) {
    // Show loading indicator if we're still loading
    list.appendChild(loading);
    loading.classList.remove("hidden");
  } else if (loading) {
    // Hide loading indicator if we're done
    loading.classList.add("hidden");
  }
  
  let rows = [...state.props];
  rows = rows.filter((p) => {
    // Filter by allowed categories first
    if (!isAllowedCategory(p.statType)) {
      return false;
    }
    
    // Show ALL props, even without probabilities
    const winOver = p.probabilities?.over || 0;
    const winUnder = p.probabilities?.under || 0;
    const edgeOver = p.ev?.edge_over || 0;
    const edgeUnder = p.ev?.edge_under || 0;
    const maxWin = Math.max(winOver, winUnder);
    const maxEdge = Math.max(edgeOver, edgeUnder);

    // Basic filters
    if (state.filters.stat && p.statType.toLowerCase() !== state.filters.stat.toLowerCase()) return false;
    if (state.filters.player && !p.playerName.toLowerCase().includes(state.filters.player.toLowerCase())) return false;
    
    // Only apply probability-based filters if probabilities exist
    if (p.probabilities) {
      if (state.filters.dir === "MORE" && winOver < 0.5) return false;
      if (state.filters.dir === "LESS" && winUnder < 0.5) return false;
      if (state.filters.win && maxWin < state.filters.win / 100) return false;
      if (state.filters.edge && maxEdge < state.filters.edge / 100) return false;
    }
    return true;
  });
  
  // Sort rows
  rows.sort((a, b) => {
    const { field, direction } = state.sort;
    let valA, valB;
    
    if (field === "win") {
      valA = a.probabilities ? Math.max(a.probabilities.over || 0, a.probabilities.under || 0) : -1;
      valB = b.probabilities ? Math.max(b.probabilities.over || 0, b.probabilities.under || 0) : -1;
    } else if (field === "edge") {
      valA = a.ev ? Math.max(a.ev.edge_over || 0, a.ev.edge_under || 0) : -1;
      valB = b.ev ? Math.max(b.ev.edge_over || 0, b.ev.edge_under || 0) : -1;
    } else if (field === "ev") {
      valA = a.ev ? Math.max(a.ev.ev_over || 0, a.ev.ev_under || 0) : -1;
      valB = b.ev ? Math.max(b.ev.ev_over || 0, b.ev.ev_under || 0) : -1;
    } else if (field === "line") {
      valA = a.line || 0;
      valB = b.line || 0;
    } else if (field === "player") {
      valA = a.playerName.toLowerCase();
      valB = b.playerName.toLowerCase();
      if (valA < valB) return direction === "asc" ? -1 : 1;
      if (valA > valB) return direction === "asc" ? 1 : -1;
      return 0;
    } else {
      return 0;
    }
    
    if (direction === "asc") {
      return valA - valB;
    } else {
      return valB - valA;
    }
  });
  
  // Update sort indicators
  document.querySelectorAll(".sortable").forEach(el => {
    el.classList.remove("active", "asc", "desc");
    if (el.dataset.sort === state.sort.field) {
      el.classList.add("active", state.sort.direction);
    }
  });

  if (rows.length === 0) {
    list.innerHTML = `<div style="padding: 40px; text-align: center; color: #93a7c7; font-size: 14px;">No props match your filters.</div>`;
    return;
  }

  console.log(`[JS] Rendering ${rows.length} props (filtered from ${state.props.length} total)`);
  
  rows.forEach((p) => {
    const row = document.createElement("div");
    row.className = "row";
    
    // Handle props with and without probabilities
    // Check if probabilities object exists and has valid numeric values
    const hasProbabilities = p.probabilities && 
      (typeof p.probabilities.over === 'number' || typeof p.probabilities.under === 'number');
    
    const pOver = typeof p.probabilities?.over === 'number' ? p.probabilities.over : null;
    const pUnder = typeof p.probabilities?.under === 'number' ? p.probabilities.under : null;
    const evOver = typeof p.ev?.edge_over === 'number' ? p.ev.edge_over : null;
    const evUnder = typeof p.ev?.edge_under === 'number' ? p.ev.edge_under : null;
    
    // Check if this is a Demon or Goblin prop (can only be Over)
    const isDemon = p.statType?.toLowerCase().includes("demon") || p.playerName?.toLowerCase().includes("demon");
    const isGoblin = p.statType?.toLowerCase().includes("goblin") || p.playerName?.toLowerCase().includes("goblin");
    const isPromoOnlyOver = isDemon || isGoblin || (p.directionOptions && p.directionOptions.length === 1 && p.directionOptions[0] === "MORE");
    
    // Only determine recommendation if we have probabilities
    let recSide = "OVER";
    let bestWin = null;
    let bestEV = null;
    let direction = "—";
    
    if (hasProbabilities && pOver !== null && pUnder !== null && evOver !== null && evUnder !== null) {
      // For Demon/Goblin props, force Over recommendation
      if (isPromoOnlyOver) {
        recSide = "OVER";
        bestWin = pOver;
        bestEV = evOver;
        direction = "↑";
      } else {
        recSide = evOver >= evUnder ? "OVER" : "UNDER";
        bestWin = recSide === "OVER" ? pOver : pUnder;
        bestEV = recSide === "OVER" ? evOver : evUnder;
        direction = recSide === "OVER" ? "↑" : "↓";
      }
    }
    
    // Format matchup
    const matchup = p.opponent ? `${p.team || ""} vs ${p.opponent}` : (p.team || "");
    
    // Format game time in Pacific Time
    let gameTime = "";
    if (p.gameTime) {
      try {
        let gameDate = new Date(p.gameTime);
        if (!isNaN(gameDate.getTime())) {
          gameTime = gameDate.toLocaleTimeString("en-US", {
            timeZone: "America/Los_Angeles",
            hour: '2-digit',
            minute: '2-digit',
            hour12: true
          });
        }
      } catch (e) {
        gameTime = "";
      }
    }
    const matchupText = matchup ? `${matchup}${gameTime ? ` • ${gameTime}` : ""}` : "";
    
    const statName = p.statType.toLowerCase();
    const recText = hasProbabilities ? `${direction} ${recSide === "OVER" ? "O" : "U"} ${p.line}` : `${p.line}`;
    
    // Enhanced display with projected value and confidence
    const projectedValue = p.projected_value || p.monte_carlo_mean;
    const lineDiff = projectedValue ? (projectedValue - p.line).toFixed(1) : null;
    const lineDiffPct = projectedValue && p.line > 0 ? ((projectedValue - p.line) / p.line * 100).toFixed(1) : null;
    const confidence = p.model_confidence ? (p.model_confidence * 100).toFixed(0) : null;
    const confidenceClass = p.confidence_classification ? p.confidence_classification.toLowerCase() : "";
    const keyFactors = p.key_factors || [];
    
    // Build confidence indicator
    let confidenceBadge = "";
    if (confidence) {
      const confColor = confidence >= 70 ? "#4CAF50" : confidence >= 50 ? "#FF9800" : "#F44336";
      confidenceBadge = `<span class="badge" style="background: ${confColor}; font-size: 0.75em; padding: 2px 6px;">${confidence}%</span>`;
    }
    
    // Build key factors display
    let factorsDisplay = "";
    if (keyFactors.length > 0) {
      factorsDisplay = `<div class="factors" style="font-size: 0.85em; color: #666; margin-top: 4px;">${keyFactors.slice(0, 2).join(" • ")}</div>`;
    }
    
    // Projected value display
    let projectedDisplay = "";
    if (projectedValue && lineDiff) {
      const diffColor = parseFloat(lineDiff) > 0 ? "#4CAF50" : "#F44336";
      projectedDisplay = `<div class="projected" style="font-size: 0.9em; color: ${diffColor}; margin-top: 2px;">
        Proj: ${projectedValue.toFixed(1)} (${lineDiff > 0 ? "+" : ""}${lineDiff})
      </div>`;
    }
    
    row.innerHTML = `
      <div class="col player-col">
        <div class="player">${p.playerName}</div>
        <div class="stat">${recText} ${statName}</div>
        ${matchupText ? `<div class="meta">${matchupText}</div>` : ""}
        ${projectedDisplay}
        ${factorsDisplay}
      </div>
      <div class="col win-col">
        ${hasProbabilities && bestWin !== null ? `<span class="badge win">${formatPct(bestWin)}</span>` : `<span class="badge" style="opacity: 0.5;">N/A</span>`}
        ${confidenceBadge}
      </div>
      <div class="col ev-col">
        ${hasProbabilities && bestEV !== null ? `<span class="badge ${bestEV > 0 ? "edge positive" : "edge"}">${bestEV > 0 ? "+" : ""}${(bestEV * 100).toFixed(1)}%</span>` : `<span class="badge" style="opacity: 0.5;">N/A</span>`}
      </div>
      <div class="col line-col">
        <div class="line-text">${p.line}</div>
      </div>
      <div class="col rec-col">
        <div class="subtext">${p.rationale || "Insufficient data for analysis. Prop shown from PrizePicks."}</div>
      </div>
    `;
    list.appendChild(row);
  });
  el("last-updated").textContent = new Date().toLocaleTimeString();
}

async function loadProps() {
  console.log("[JS] loadProps called");
  
  // Close any existing EventSource connection before creating a new one
  if (currentEventSource) {
    console.log("[JS] Closing existing EventSource connection");
    currentEventSource.close();
    currentEventSource = null;
  }
  
  if (state.loading) {
    console.log("[JS] Already loading, skipping");
    return; // Prevent concurrent requests
  }
  
  state.loading = true;
  showLoading();
  console.log("[JS] Loading indicator shown, fetching props...");
  
  // DON'T clear existing props - keep them visible while loading new ones
  // This prevents the "No props match your filters" message during refresh
  // Props will be updated/added as they stream in
  
  try {
    const url = `${API_BASE}/props`;
    console.log(`[JS] Fetching from: ${url} (streaming with progress)`);
    
    // Use EventSource for Server-Sent Events (SSE) streaming with progress
    const eventSource = new EventSource(url);
    currentEventSource = eventSource; // Store reference
    let totalProps = 0;
    let receivedProps = 0;
    
    eventSource.onopen = () => {
      console.log("[JS] ✓ EventSource connection opened");
    };
    
    eventSource.onmessage = (event) => {
      try {
        // Parse SSE data (format: "data: {json}\n\n")
        const data = event.data;
        if (!data || data.trim() === '') return;
        
        // SSE format: "data: {json}\n\n" - EventSource automatically strips "data: " prefix
        const message = JSON.parse(data);
        
        if (message.type === 'start') {
          totalProps = message.total;
          console.log(`[JS] Streaming started: ${totalProps} props total`);
          // Update loading text with initial count
          updateProgressText(0, totalProps);
        } else if (message.type === 'prop') {
          // Add or update prop in state (deduplicate by playerId + statType + line)
          const newProp = message.data;
          const propKey = `${newProp.playerId}-${newProp.statType}-${newProp.line}`;
          
          // Find existing prop with same key
          const existingIndex = state.props.findIndex(p => 
            `${p.playerId}-${p.statType}-${p.line}` === propKey
          );
          
          if (existingIndex >= 0) {
            // Update existing prop (newer data)
            state.props[existingIndex] = newProp;
          } else {
            // Add new prop
            state.props.push(newProp);
          }
          
          receivedProps++;
          
          // Update progress text every prop (for real-time feel)
          if (totalProps > 0) {
            updateProgressText(receivedProps, totalProps);
          }
          
          // Re-render every 5 props for smooth updates
          if (receivedProps === 1 || receivedProps % 5 === 0 || receivedProps === totalProps) {
            render();
          }
        } else if (message.type === 'progress') {
          // Update progress from server
          receivedProps = message.completed;
          updateProgressText(receivedProps, message.total);
        } else if (message.type === 'complete') {
          // Streaming complete
          console.log(`[JS] Streaming complete: ${receivedProps} props received in ${message.elapsed?.toFixed(2) || 0}s`);
          eventSource.close();
          currentEventSource = null; // Clear reference
          state.loading = false;
          hideLoading();
          render(); // Final render
        } else if (message.type === 'error') {
          console.error("[JS] Server reported an error:", message.message);
          eventSource.close();
          currentEventSource = null; // Clear reference
          state.loading = false;
          hideLoading();
          const list = el("props-list");
          if (list) {
            if (state.props.length > 0) {
              render(); // Show what we got
            } else {
              list.innerHTML = `<div style="color:#ff8686;padding:40px;text-align:center;font-size:14px;background:#1a1f2e;border-radius:8px;border:1px solid #2a3441;">Server error: ${message.message || 'Unknown error'}<br><br>Refresh the page to try again.</div>`;
            }
          }
        }
      } catch (err) {
        console.error("[JS] Error parsing stream message:", err, "Raw data:", event.data);
      }
    };
    
    eventSource.onerror = (err) => {
      console.error("[JS] EventSource error:", err, "ReadyState:", eventSource.readyState);
      
      if (eventSource.readyState === EventSource.CLOSED) {
        console.log("[JS] EventSource connection closed");
        eventSource.close();
        currentEventSource = null; // Clear reference
        state.loading = false;
        hideLoading();
        
        const list = el("props-list");
        if (list) {
          if (state.props.length > 0) {
            render(); // Show what we got
          } else {
            // Wait a moment before showing error - might be reconnecting
            setTimeout(() => {
              if (state.props.length === 0 && !state.loading) {
                list.innerHTML = `<div style="color:#ff8686;padding:40px;text-align:center;font-size:14px;background:#1a1f2e;border-radius:8px;border:1px solid #2a3441;">
                  <div style="font-size:18px;margin-bottom:12px;">⚠️ Connection Issue</div>
                  <div>Unable to connect to the server. Please check:</div>
                  <ul style="text-align:left;display:inline-block;margin:16px 0;color:#93a7c7;">
                    <li>Server is running on port 8000</li>
                    <li>No firewall blocking the connection</li>
                    <li>Browser console for detailed errors</li>
                  </ul>
                  <button onclick="location.reload()" style="margin-top:16px;padding:10px 20px;background:#7f5af0;color:white;border:none;border-radius:6px;cursor:pointer;font-weight:600;">Refresh Page</button>
                </div>`;
              }
            }, 2000); // Wait 2 seconds before showing error
          }
        }
      } else if (eventSource.readyState === EventSource.CONNECTING) {
        // Connection is trying to reconnect - wait a bit
        console.log("[JS] EventSource reconnecting...");
      } else {
        // Connection error but not closed - might recover
        console.log("[JS] EventSource error but connection still open, waiting...");
      }
    };
    
    // Set a timeout to close the connection after 5 minutes
    const timeoutId = setTimeout(() => {
      if (eventSource.readyState !== EventSource.CLOSED) {
        console.log("[JS] Closing EventSource after 5 minutes (timeout)");
        eventSource.close();
        currentEventSource = null; // Clear reference
        state.loading = false;
        hideLoading();
        render(); // Show what we got
      }
    }, 300000); // 5 minutes
    
    // Store timeout ID so we can clear it if needed
    eventSource._timeoutId = timeoutId;
    
  } catch (err) {
    console.error("[JS] Failed to start streaming", err);
    currentEventSource = null; // Clear reference on error
    state.loading = false;
    const list = el("props-list");
    hideLoading();
    if (list) {
      list.innerHTML = `<div style="color:#ff8686;padding:40px;text-align:center;font-size:14px;background:#1a1f2e;border-radius:8px;border:1px solid #2a3441;">Failed to start streaming. ${err.message || "Unknown error."}<br><br>Refresh the page to try again.</div>`;
    }
  }
}

// Cleanup on page unload/reload
window.addEventListener('beforeunload', () => {
  console.log("[JS] Page unloading - closing EventSource");
  if (currentEventSource) {
    currentEventSource.close();
    currentEventSource = null;
  }
});

// Also cleanup on page visibility change (tab switch, etc.)
document.addEventListener('visibilitychange', () => {
  if (document.hidden && currentEventSource) {
    console.log("[JS] Page hidden - closing EventSource");
    currentEventSource.close();
    currentEventSource = null;
    state.loading = false;
  }
});

function attachEvents() {
  const filtersBtn = el("filters-btn");
  
  if (!filtersBtn) {
    console.error("Required elements not found");
    return;
  }
  
  filtersBtn.onclick = () => {
    const panel = el("filters-panel");
    if (panel) {
      panel.style.display = panel.style.display === "none" ? "grid" : "none";
    }
  };
  
  // Sortable column headers
  document.querySelectorAll(".sortable").forEach(header => {
    header.addEventListener("click", () => {
      const field = header.dataset.sort;
      if (state.sort.field === field) {
        // Toggle direction
        state.sort.direction = state.sort.direction === "asc" ? "desc" : "asc";
      } else {
        // New field, default to desc
        state.sort = { field, direction: "desc" };
      }
      render();
    });
  });
  
  // Filter inputs
  const statFilter = el("filter-stat");
  const winFilter = el("filter-win");
  const edgeFilter = el("filter-edge");
  const playerFilter = el("filter-player");
  
  if (statFilter) {
    statFilter.onchange = (e) => { 
      state.filters.stat = e.target.value; 
      render(); 
    };
    // Populate stat filter dropdown with unique stat types
    const uniqueStats = [...new Set(state.props.map(p => p.statType).filter(Boolean))].sort();
    uniqueStats.forEach(stat => {
      const option = document.createElement("option");
      option.value = stat;
      option.textContent = stat;
      statFilter.appendChild(option);
    });
  }
  if (winFilter) winFilter.oninput = (e) => { state.filters.win = Number(e.target.value || 0); render(); };
  if (edgeFilter) edgeFilter.oninput = (e) => { state.filters.edge = Number(e.target.value || 0); render(); };
  if (playerFilter) playerFilter.oninput = (e) => { state.filters.player = e.target.value; render(); };
  
  // Re-populate stat filter when props are loaded
  const originalLoadProps = loadProps;
  loadProps = async function() {
    await originalLoadProps();
    // Update stat filter dropdown after props load
    if (statFilter && state.props.length > 0) {
      const currentValue = statFilter.value;
      statFilter.innerHTML = '<option value="">All</option>';
      const uniqueStats = [...new Set(state.props.map(p => p.statType).filter(Boolean))].sort();
      uniqueStats.forEach(stat => {
        const option = document.createElement("option");
        option.value = stat;
        option.textContent = stat;
        statFilter.appendChild(option);
      });
      statFilter.value = currentValue; // Restore previous selection
    }
  };
}

// Try both DOMContentLoaded and window.onload
document.addEventListener("DOMContentLoaded", () => {
  console.log("[JS] DOMContentLoaded fired");
  try {
    attachEvents();
    console.log("[JS] Events attached");
    loadProps();
    // Refresh props every 1 minute to get updated lines (but don't clear existing props)
    setInterval(() => {
      if (!state.loading) {
        loadProps();
      }
    }, 60000); // 1 minute
  } catch (err) {
    console.error("[JS] Error initializing app:", err);
    const list = el("props-list");
    if (list) {
      list.innerHTML = `<div style="color:#ff8686;padding:40px;text-align:center;font-size:14px;">JavaScript error: ${err.message}<br><br>Check the browser console for details.</div>`;
    }
  }
});

// Also try window.onload as fallback
window.onload = () => {
  console.log("[JS] window.onload fired");
  // Only call if DOMContentLoaded didn't fire (shouldn't happen, but just in case)
  if (state.props.length === 0 && !state.loading && !currentEventSource) {
    console.log("[JS] window.onload fallback - loading props");
    loadProps();
  }
};

