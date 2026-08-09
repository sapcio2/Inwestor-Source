const fmt=(v,d=2)=>v===null||v===undefined||v===""?"—":Number(v).toLocaleString("pl-PL",{maximumFractionDigits:d});
const money=(v,c="PLN")=>v===null||v===undefined?"—":`${fmt(v)} ${c||""}`.trim();
const esc=v=>String(v??"").replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));

function fairValueAuditCardsRC181j(proposal, models = []) {
  const warnings = Array.isArray(proposal?.warnings) ? proposal.warnings : [];
  const rows = warnings.map((item) => String(item || ""));
  const findOne = (needle) =>
    rows.find((item) => item.toUpperCase().includes(needle)) || "";

  const calibration = findOne("[CALIBRATION]");
  const reliability = rows.filter((item) =>
    item.toUpperCase().includes("[RELIABILITY]")
  );
  const dcfWarning =
    rows.find((item) => item.toLowerCase().includes("fcf")) || "";
  const peerWarning =
    rows.find((item) =>
      item.toLowerCase().includes("porównywal") ||
      item.toLowerCase().includes("comparables") ||
      item.toLowerCase().includes("branży")
    ) || "";
  const confidenceWarning =
    rows.find((item) => item.toLowerCase().includes("confidence")) || "";

  const dcf = models.find(
    (item) => String(item?.model || "").toUpperCase() === "DCF"
  );
  const comparables = models.find(
    (item) => String(item?.model || "").toUpperCase() === "COMPARABLES"
  );

  const cards = [];

  if (calibration) {
    const reportMatch = calibration.match(/(\d+)\s+roczne/i);
    cards.push({
      kind: "calibration",
      title: "Kalibracja",
      value: "AKTYWNA",
      meta: reportMatch ? `${reportMatch[1]} raportów rocznych` : "profil sektorowy",
      detail: calibration.replace("[CALIBRATION]", "").trim(),
    });
  }

  if (reliability.length) {
    const modelMatch = reliability.join(" ").match(/w\s+(\d+)\s+modelach/i);
    cards.push({
      kind: "reliability",
      title: "Reliability Guard",
      value: "AKTYWNY",
      meta: modelMatch ? `Skorygowano ${modelMatch[1]} modeli` : `${reliability.length} reguł`,
      detail: reliability[0].replace("[RELIABILITY]", "").trim(),
    });
  }

  if (dcf || dcfWarning) {
    cards.push({
      kind: "dcf",
      title: "DCF",
      value: dcf?.weight != null ? `Waga ${dcf.weight}%` : "SPRAWDŹ",
      meta: dcfWarning ? "Ograniczona wiarygodność" : "Brak ostrzeżeń",
      detail: dcfWarning || String(dcf?.details || ""),
    });
  }

  if (comparables || peerWarning) {
    const lower = peerWarning.toLowerCase();
    let source = "PEERS";
    if (lower.includes("użyto median rynku")) source = "MARKET";
    else if (lower.includes("użyto sektora")) source = "SECTOR";
    else if (lower.includes("branży")) source = "INDUSTRY";

    cards.push({
      kind: "comparables",
      title: "Comparables",
      value: source,
      meta: comparables?.weight != null ? `Waga ${comparables.weight}%` : "źródło peerów",
      detail: peerWarning || String(comparables?.details || ""),
    });
  }

  if (proposal?.confidence_score != null || confidenceWarning) {
    const penalty = confidenceWarning.match(/-(\d+)\s*pkt/i);
    cards.push({
      kind: "confidence",
      title: "Confidence FV",
      value: `${proposal?.confidence_score ?? "—"}%`,
      meta: penalty ? `Kara -${penalty[1]} pkt` : "po korektach",
      detail: confidenceWarning || "Confidence po kalibracji i guardach.",
    });
  }

  if (!cards.length) {
    cards.push({
      kind: "neutral",
      title: "Audyt Fair Value",
      value: "BRAK ALERTÓW",
      meta: "bez dodatkowych korekt",
      detail: "Brak ostrzeżeń audytowych dla tej propozycji.",
    });
  }

  return `
    <section class="fv-audit-section" aria-label="Audyt Fair Value">
      <div class="fv-audit-heading">
        <div>
          <p class="section-label">RC1.8.1J</p>
          <h4>Dlaczego takie Fair Value?</h4>
        </div>
        <span class="muted">Kalibracja · guardy · źródła · confidence</span>
      </div>
      <div class="fv-audit-grid">
        ${cards.map((card) => `
          <article class="fv-audit-card fv-audit-card--${esc(card.kind)}">
            <span class="fv-audit-card__title">${esc(card.title)}</span>
            <strong class="fv-audit-card__value">${esc(card.value)}</strong>
            <span class="fv-audit-card__meta">${esc(card.meta)}</span>
            <small>${esc(card.detail)}</small>
          </article>
        `).join("")}
      </div>
      ${warnings.length ? `
        <details class="fv-audit-technical">
          <summary>Szczegóły techniczne (${warnings.length})</summary>
          <div class="fv-audit-technical__body">
            ${warnings.map((warning) => `<p>${esc(warning)}</p>`).join("")}
          </div>
        </details>
      ` : ""}
    </section>
  `;
}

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
  body.querySelectorAll(".mi-details").forEach(b=>b.onclick=()=>this.showDetails(b.dataset.market,b.dataset.ticker,b));
 }
 async createOne(button){button.disabled=true;const old=button.textContent;button.textContent="Wyliczanie…";try{await this.api.createFairValue(button.dataset.market,button.dataset.ticker);this.message(`Utworzono propozycję dla ${button.dataset.market}:${button.dataset.ticker}.`,"success");await this.load();}catch(e){this.message(e.message||"Nie udało się wyliczyć Fair Value.","error");}finally{button.disabled=false;button.textContent=old;}}
 async batch(mode){const b=this.d.querySelector(mode==="ALL"?"#mi-fv-all":"#mi-fv-missing");if(b)b.disabled=true;this.message("Wyliczanie propozycji…");try{const r=await this.api.createBatch(mode);this.message(`Utworzono ${r.created_count}, pominięto ${r.skipped_count}, błędy ${r.failed_count}.`,r.failed_count?"warning":"success");this.renderIssues([...(r.failed||[]),...(r.skipped||[])]);await this.load();}catch(e){this.message(e.message||"Operacja nie powiodła się.","error");}finally{if(b)b.disabled=false;}}
 async review(id,action){try{await this.api.review(id,action,"Weryfikacja użytkownika");this.message(action==="APPROVE"?"Fair Value zatwierdzone.":"Propozycja odrzucona.","success");await this.load();}catch(e){this.message(e.message||"Nie udało się zapisać decyzji.","error");}}
 async showDetails(market,ticker,button=null){
  const norm=v=>String(v??"").trim().toUpperCase();
  const wantedMarket=norm(market),wantedTicker=norm(ticker);
  const body=this.d.querySelector("#mi-items-body");
  if(!body)return;
  const currentInline=body.querySelector(`tr.mi-inline-details-row[data-market="${wantedMarket}"][data-ticker="${wantedTicker}"]`);
  if(currentInline){
   currentInline.remove();
   if(button)button.textContent="Szczegóły";
   return;
  }
  body.querySelectorAll("tr.mi-inline-details-row").forEach(row=>row.remove());
  body.querySelectorAll(".mi-details").forEach(b=>b.textContent="Szczegóły");
  try{
   const current=this.items.find(x=>norm(x.market)===wantedMarket&&norm(x.ticker)===wantedTicker)||null;
   const data=await this.api.listFairValue();
   const p=(data.items||[]).find(x=>norm(x.market)===wantedMarket&&norm(x.ticker)===wantedTicker)||null;
   const sourceButton=button||body.querySelector(`.mi-details[data-market="${CSS.escape(String(market))}"][data-ticker="${CSS.escape(String(ticker))}"]`);
   const anchorRow=sourceButton?.closest("tr");
   if(!anchorRow)return;
   const currency=p?.currency||current?.currency||"PLN";
   const currentPrice=current?.current_price??p?.current_price??null;
   const activeFairValue=current?.active_fair_value??null;
   const proposedFairValue=p?.proposed_fair_value??current?.proposed_fair_value??null;
   const potential=current?.potential_pct??(
    currentPrice&&proposedFairValue?((Number(proposedFairValue)/Number(currentPrice)-1)*100):null
   );
   const confidence=p?.confidence_score??current?.fair_value_confidence??null;
   const confidenceLabel=p?.confidence_label??"";
   const status=p?.status??current?.fair_value_status??"—";
   const rangeLow=p?.fair_value_low??null;
   const rangeHigh=p?.fair_value_high??null;
   const dispersion=p?.model_dispersion_pct??null;
   const models=Array.isArray(p?.models)?p.models:[];
   const warnings=Array.isArray(p?.warnings)?p.warnings:[];
   const detailsRow=this.d.createElement("tr");
   detailsRow.className="mi-inline-details-row";
   detailsRow.dataset.market=wantedMarket;
   detailsRow.dataset.ticker=wantedTicker;
   const cell=this.d.createElement("td");
   cell.colSpan=10;
   cell.innerHTML=`
    <div class="intelligence-details mi-inline-details-card">
     <div class="details-header">
      <div><p class="section-label">${esc(p?.market||current?.market||wantedMarket)}</p><h3>${esc(p?.ticker||current?.ticker||wantedTicker)} · szczegóły Fair Value</h3></div>
      <button type="button" class="button button-secondary mi-inline-details-close">Zamknij</button>
     </div>
     <div class="mi-summary-grid">
      <div><strong>${money(currentPrice,currency)}</strong><span>Kurs</span></div>
      <div><strong>${money(activeFairValue,currency)}</strong><span>Fair Value aktywne</span></div>
      <div><strong>${money(proposedFairValue,currency)}</strong><span>Propozycja AUTO</span></div>
      <div><strong class="${potential==null?'':potential>=0?'positive':'negative'}">${potential==null?'—':`${fmt(potential,1)}%`}</strong><span>Potencjał</span></div>
     </div>
     <p class="muted">Confidence: <strong>${confidence==null?'—':`${fmt(confidence,0)}%`}</strong>${confidenceLabel?` · ${esc(confidenceLabel)}`:""} · status: <strong>${esc(status)}</strong>${rangeLow!=null&&rangeHigh!=null?` · zakres ${money(rangeLow,currency)} – ${money(rangeHigh,currency)}`:""}${dispersion!=null?` · rozrzut ${fmt(dispersion,1)}%`:""}</p>
     ${models.length?`<div class="fv-model-grid">${models.map(x=>`<article><strong>${esc(x.label||x.model)}</strong><span>${money(x.fair_value,currency)}</span><small>Waga ${x.weight??"—"}% · ${esc(x.details||"")}</small></article>`).join("")}</div>`:'<p class="muted">Brak modeli wyceny dla tej propozycji.</p>'}
     ${fairValueAuditCardsRC181j(p, models)}
     
    </div>`;
   detailsRow.appendChild(cell);
   anchorRow.insertAdjacentElement("afterend",detailsRow);
   if(sourceButton)sourceButton.textContent="Ukryj szczegóły";
   cell.querySelector(".mi-inline-details-close")?.addEventListener("click",()=>{
    detailsRow.remove();
    if(sourceButton)sourceButton.textContent="Szczegóły";
   });
  }catch(e){
   this.message(e.message||"Nie udało się pobrać szczegółów.","error");
  }
 }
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
