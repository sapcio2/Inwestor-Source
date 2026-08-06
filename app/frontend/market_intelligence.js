const fmt=(v,d=2)=>v===null||v===undefined||v===""?"—":Number(v).toLocaleString("pl-PL",{maximumFractionDigits:d});
const money=(v,c="PLN")=>v===null||v===undefined?"—":`${fmt(v)} ${c||""}`.trim();
const esc=v=>String(v??"").replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
export class MarketIntelligenceView {
 constructor(documentRef,api){this.d=documentRef;this.api=api;this.items=[];this.bind();}
 bind(){
  this.d.querySelector("#mi-refresh-all")?.addEventListener("click",()=>this.refreshAll());
  this.d.querySelector("#mi-search")?.addEventListener("input",()=>this.render());
  this.d.querySelector("#mi-fv-missing")?.addEventListener("click",()=>this.batch("MISSING"));
  this.d.querySelector("#mi-fv-all")?.addEventListener("click",()=>this.batch("ALL"));
  this.d.querySelector("#mi-refresh-view")?.addEventListener("click",()=>this.load());
 }
 async load(){
  try{const [status,data]=await Promise.all([this.api.getStatus(),this.api.getFundamentals()]);this.items=data.items||[];this.renderStatus(status);this.render();this.message("");}
  catch(e){this.message(e.message||"Nie udało się pobrać danych Market Intelligence.","error");}
 }
 renderStatus(s){
  const e=this.d.querySelector("#mi-status");
  if(e)e.innerHTML=`<div><strong>${s.cached_count}/${s.target_count}</strong><span>spółek z danymi</span></div><div><strong>${s.complete_count}</strong><span>kompletnych</span></div><div><strong>${s.pending_count}</strong><span>do aktualizacji</span></div><div><strong>${esc(s.provider)}</strong><span>${esc(s.last_update||"brak aktualizacji")}</span></div>`;
 }
 render(){
  const q=(this.d.querySelector("#mi-search")?.value||"").trim().toLowerCase();
  const rows=this.items.filter(x=>!q||`${x.ticker} ${x.name} ${x.market}`.toLowerCase().includes(q));
  const body=this.d.querySelector("#mi-items-body");if(!body)return;
  body.innerHTML=rows.length?rows.map(x=>{
   const fv=x.proposed_fair_value??x.active_fair_value;
   const potential=x.potential_pct;
   const proposalPending=x.fair_value_status==="PENDING";
   const actionLabel=x.proposed_fair_value?"Przelicz":"Wylicz Fair Value";
   return `<tr>
    <td><strong>${esc(x.ticker)}</strong><small>${esc(x.name)} · ${esc(x.market)}</small></td>
    <td>${money(x.current_price,x.currency)}</td>
    <td><strong>${money(x.active_fair_value,x.currency)}</strong><small>aktywne</small></td>
    <td><strong>${money(x.proposed_fair_value,x.currency)}</strong><small>${x.fair_value_confidence??"—"}% · ${esc(x.fair_value_status)}</small></td>
    <td class="${potential==null?'':potential>=0?'positive':'negative'}">${potential==null?'—':`${fmt(potential,1)}%`}</td>
    <td><span class="status-badge status-${String(x.status).toLowerCase()}">${x.completeness_pct}%</span><small>${esc(x.source||"—")} · ${esc(x.updated_at||"—")}</small></td>
    <td>${fmt(x.pe)}<small>P/E</small></td><td>${fmt(x.roe)}%<small>ROE</small></td><td>${fmt(x.revenue_growth)}%<small>wzrost przychodów</small></td>
    <td class="mi-actions"><button class="button button-secondary mi-refresh-one" data-market="${esc(x.market)}" data-ticker="${esc(x.ticker)}">Aktualizuj</button><button class="button mi-fv-one" data-market="${esc(x.market)}" data-ticker="${esc(x.ticker)}">${actionLabel}</button>${proposalPending?`<button class="button mi-approve" data-id="${x.fair_value_proposal_id}">Zatwierdź</button><button class="button button-secondary mi-reject" data-id="${x.fair_value_proposal_id}">Odrzuć</button>`:""}<button class="link-button mi-details" data-market="${esc(x.market)}" data-ticker="${esc(x.ticker)}">Szczegóły</button></td>
   </tr>`;
  }).join(""):`<tr><td colspan="10" class="empty-state">Brak danych. Użyj „Aktualizuj wszystkie”, aby pobrać fundamenty.</td></tr>`;
  body.querySelectorAll(".mi-refresh-one").forEach(b=>b.onclick=()=>this.refreshOne(b.dataset.market,b.dataset.ticker));
  body.querySelectorAll(".mi-fv-one").forEach(b=>b.onclick=()=>this.createOne(b));
  body.querySelectorAll(".mi-approve").forEach(b=>b.onclick=()=>this.review(b.dataset.id,"APPROVE"));
  body.querySelectorAll(".mi-reject").forEach(b=>b.onclick=()=>this.review(b.dataset.id,"REJECT"));
  body.querySelectorAll(".mi-details").forEach(b=>b.onclick=()=>this.showDetails(b.dataset.market,b.dataset.ticker));
 }
 async createOne(button){button.disabled=true;const old=button.textContent;button.textContent="Wyliczanie…";try{await this.api.createFairValue(button.dataset.market,button.dataset.ticker);this.message(`Utworzono propozycję dla ${button.dataset.market}:${button.dataset.ticker}.`,"success");await this.load();}catch(e){this.message(e.message||"Nie udało się wyliczyć Fair Value.","error");}finally{button.disabled=false;button.textContent=old;}}
 async batch(mode){const b=this.d.querySelector(mode==="ALL"?"#mi-fv-all":"#mi-fv-missing");if(b)b.disabled=true;this.message("Wyliczanie propozycji…");try{const r=await this.api.createBatch(mode);this.message(`Utworzono ${r.created_count}, pominięto ${r.skipped_count}, błędy ${r.failed_count}.`,r.failed_count?"warning":"success");this.renderIssues([...(r.failed||[]),...(r.skipped||[])]);await this.load();}catch(e){this.message(e.message||"Operacja nie powiodła się.","error");}finally{if(b)b.disabled=false;}}
 async review(id,action){try{await this.api.review(id,action,"Weryfikacja użytkownika");this.message(action==="APPROVE"?"Fair Value zatwierdzone.":"Propozycja odrzucona.","success");await this.load();}catch(e){this.message(e.message||"Nie udało się zapisać decyzji.","error");}}
 async showDetails(market,ticker){try{const data=await this.api.listFairValue();const p=(data.items||[]).find(x=>x.market===market&&x.ticker===ticker);const box=this.d.querySelector("#mi-details");if(!box)return;if(!p){box.innerHTML="<p>Brak propozycji dla wybranego instrumentu.</p>";box.hidden=false;return;}box.innerHTML=`<div class="details-header"><div><p class="section-label">${esc(p.market)}</p><h3>${esc(p.ticker)} · ${money(p.proposed_fair_value,p.currency)}</h3></div><button id="mi-details-close" class="button button-secondary">Zamknij</button></div><div class="fv-model-grid">${p.models.map(x=>`<article><strong>${esc(x.label)}</strong><span>${money(x.fair_value,p.currency)}</span><small>Waga ${x.weight}% · ${esc(x.details)}</small></article>`).join("")}</div>${(p.warnings||[]).map(x=>`<p class="operation-message operation-message-warning">${esc(x)}</p>`).join("")}`;box.hidden=false;this.d.querySelector("#mi-details-close")?.addEventListener("click",()=>box.hidden=true);}catch(e){this.message(e.message||"Nie udało się pobrać szczegółów.","error");}}
 renderIssues(issues){const e=this.d.querySelector("#mi-issues");if(e){e.innerHTML=issues.map(x=>`<li><strong>${esc(x.market)}:${esc(x.ticker)}</strong> — ${esc(x.reason)}</li>`).join("");e.hidden=!issues.length;}}
 message(text,kind="neutral"){const e=this.d.querySelector("#mi-fv-message");if(e){e.textContent=text;e.className=`operation-message operation-message-${kind}`;e.hidden=!text;}}
 async refreshOne(m,t){try{await this.api.refreshOne(m,t);await this.load();}catch(e){this.message(e.message||"Aktualizacja nie powiodła się.","error");}}
 async refreshAll(){const b=this.d.querySelector("#mi-refresh-all");if(b){b.disabled=true;b.textContent="Aktualizowanie…";}try{const r=await this.api.refreshAll();this.message(`Zaktualizowano ${r.updated}, błędy ${r.failed_count||0}.`,r.failed_count?"warning":"success");await this.load();}catch(e){this.message(e.message||"Aktualizacja nie powiodła się.","error");}finally{if(b){b.disabled=false;b.textContent="Aktualizuj wszystkie";}}}
}
