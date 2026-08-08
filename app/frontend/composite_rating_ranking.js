const DATA_QUALITY_LABELS={HIGH:"WYSOKA",MEDIUM:"ŚREDNIA",LOW:"NISKA",INSUFFICIENT:"NIEWYSTARCZAJĄCE"};
function qualityLabel(x){return x?.data_quality_label||DATA_QUALITY_LABELS[x?.data_quality_status]||"—";}
const score=v=>Number.isFinite(Number(v))?Number(v).toFixed(1):"—";
const pct=v=>Number.isFinite(Number(v))?`${Number(v).toFixed(0)}%`:"—";
const labels={STRONG_BUY:"MOCNE KUP",BUY:"KUP",HOLD:"TRZYMAJ",REDUCE:"REDUKUJ",SELL:"SPRZEDAJ",INCOMPLETE:"NIEPEŁNY"};
export function renderCompositeRatingRanking(root,data){
  const items=Array.isArray(data?.items)?data.items:[];
  if(!items.length){root.innerHTML='<div class="composite-ranking__empty">Brak spółek spełniających kryteria rankingu.</div>';return;}
  root.innerHTML=`<div class="composite-ranking__summary"><span>Ranking <strong>${data.count}</strong></span><span>Universe <strong>${data.universe_count}</strong></span><span>Błędy <strong>${data.error_count}</strong></span></div>
  <div class="composite-ranking__table-wrap"><table class="composite-ranking__table"><thead><tr><th>#</th><th>Spółka</th><th>Rynek</th><th>Score</th><th>Rating</th><th>Coverage</th><th>Confidence</th><th>Jakość danych</th><th>Valuation</th><th>Fin. Health</th><th>Growth</th><th>Quality</th></tr></thead><tbody>${items.map((x,i)=>`<tr><td>${i+1}</td><td><strong>${x.ticker}</strong><small>${x.name||""}</small></td><td>${x.market}</td><td class="composite-ranking__score">${score(x.score)}</td><td>${labels[x.rating]||x.rating}</td><td>${pct(x.coverage_pct)}</td><td>${pct(x.confidence_pct)}</td><td title="${x.data_quality_reason||""}"><strong>${qualityLabel(x)}</strong></td><td>${score(x.valuation_score)}</td><td>${score(x.financial_health_score)}</td><td>${score(x.growth_score)}</td><td>${score(x.quality_score)}</td></tr>`).join("")}</tbody></table></div>`;
}
export function renderCompositeRatingRankingError(root,msg){root.innerHTML=`<div class="composite-ranking__empty">${msg||"Nie udało się pobrać rankingu."}</div>`;}
