const fmt=(v,d=2)=>v===null||v===undefined||v===""?"—":Number(v).toLocaleString("pl-PL",{maximumFractionDigits:d});
const money=(v,c="PLN")=>v===null||v===undefined?"—":`${fmt(v)} ${c||""}`.trim();
const esc=v=>String(v??"").replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
export class MarketIntelligenceView {
 constructor(documentRef,api){this.d=documentRef;this.api=api;this.items=[];this.universe=[];this.bind();}
 bind(){
  this.d.querySelector("#mi-refresh-all")?.addEventListener("click",()=>this.refreshAll());
  this.d.querySelector("#mi-search")?.addEventListener("input",()=>this.render());
  this.d.querySelector("#mi-fv-missing")?.addEventListener("click",()=>this.batch("MISSING"));
  this.d.querySelector("#mi-fv-all")?.addEventListener("click",()=>this.batch("ALL"));
  this.d.querySelector("#mi-refresh-view")?.addEventListener("click",()=>this.load());
  this.d.querySelector("#mi-universe-form")?.addEventListener("submit",e=>this.addUniverse(e));
  this.d.querySelectorAll("[data-mi-import]").forEach(b=>b.addEventListener("click",()=>this.importUniverse(b.dataset.miImport)));
  this.d.querySelector("#mi-import-group")?.addEventListener("click",()=>this.importUniverse("GROUP",this.d.querySelector("#mi-group-select")?.value||""));
 }
 async load(){
  try{const [status,data,universe,groups]=await Promise.all([this.api.getStatus(),this.api.getFundamentals(),this.api.getUniverse(),this.api.getGroups()]);this.items=data.items||[];this.universe=universe.items||[];this.renderStatus(status);this.renderUniverse(universe,groups.groups||[]);this.render();this.message("");}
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
 async addUniverse(event){event.preventDefault();const market=this.d.querySelector("#mi-universe-market")?.value||"GPW",ticker=this.d.querySelector("#mi-universe-ticker")?.value||"",name=this.d.querySelector("#mi-universe-name")?.value||"",provider_ticker=this.d.querySelector("#mi-universe-provider")?.value||"";try{await this.api.addUniverse({market,ticker,name,provider_ticker,currency:market==="GPW"?"PLN":"USD"});event.target.reset();this.message(`Dodano ${market}:${ticker.toUpperCase()} do universum.`,"success");await this.load();}catch(e){this.message(e.message||"Nie udało się dodać spółki.","error");}}
 async importUniverse(source,group=""){if(source==="GROUP"&&!group){this.message("Wybierz grupę do importu.","warning");return;}try{const preview=await this.api.importUniverse({source,group,preview:true});if(!preview.new_count){this.message(`Brak nowych spółek. Istniejące: ${preview.existing_count}.`,"warning");return;}if(!window.confirm(`Dodać ${preview.new_count} nowych spółek?`))return;const result=await this.api.importUniverse({source,group,preview:false});this.message(`Import zakończony: ${result.imported_count} pozycji.`,"success");await this.load();}catch(e){this.message(e.message||"Import nie powiódł się.","error");}}
 renderUniverse(data,groups){const count=this.d.querySelector("#mi-universe-count");if(count)count.textContent=`${data.enabled_count} aktywnych / ${data.total}`;const select=this.d.querySelector("#mi-group-select");if(select){const value=select.value;select.innerHTML='<option value="">Wybierz grupę…</option>'+groups.map(g=>`<option value="${esc(g)}">${esc(g)}</option>`).join("");select.value=value;}const box=this.d.querySelector("#mi-universe-list");if(!box)return;box.innerHTML=this.universe.length?this.universe.map(x=>`<article class="mi-universe-item ${x.enabled?"":"is-disabled"}"><div><strong>${esc(x.ticker)}</strong><span>${esc(x.name||x.market)} · ${esc(x.market)} · ${esc(x.source)}</span></div><div><button class="link-button mi-favorite" data-id="${x.id}" data-value="${x.favorite?0:1}">${x.favorite?"★":"☆"}</button><button class="button button-secondary mi-toggle" data-id="${x.id}" data-value="${x.enabled?0:1}">${x.enabled?"Wyłącz":"Włącz"}</button><button class="link-button negative mi-delete" data-id="${x.id}">Usuń</button></div></article>`).join(""):'<p class="muted">Universum jest puste.</p>';box.querySelectorAll(".mi-toggle").forEach(b=>b.onclick=()=>this.updateUniverse(b.dataset.id,{enabled:b.dataset.value==="1"}));box.querySelectorAll(".mi-favorite").forEach(b=>b.onclick=()=>this.updateUniverse(b.dataset.id,{favorite:b.dataset.value==="1"}));box.querySelectorAll(".mi-delete").forEach(b=>b.onclick=()=>this.deleteUniverse(b.dataset.id));}
 async updateUniverse(id,changes){try{await this.api.updateUniverse(id,changes);await this.load();}catch(e){this.message(e.message||"Nie udało się zmienić wpisu.","error");}}
 async deleteUniverse(id){if(!window.confirm("Usunąć spółkę tylko z Market Intelligence?"))return;try{await this.api.deleteUniverse(id);await this.load();}catch(e){this.message(e.message||"Nie udało się usunąć wpisu.","error");}}
 async refreshOne(m,t){try{await this.api.refreshOne(m,t);await this.load();}catch(e){this.message(e.message||"Aktualizacja nie powiodła się.","error");}}
 async refreshAll(){const b=this.d.querySelector("#mi-refresh-all");if(b){b.disabled=true;b.textContent="Aktualizowanie…";}try{const r=await this.api.refreshAll();this.message(`Zaktualizowano ${r.updated}, błędy ${r.failed_count||0}.`,r.failed_count?"warning":"success");await this.load();}catch(e){this.message(e.message||"Aktualizacja nie powiodła się.","error");}finally{if(b){b.disabled=false;b.textContent="Aktualizuj wszystkie";}}}
}
