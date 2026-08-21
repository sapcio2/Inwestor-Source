function cpEscape(value) {
  return String(value ?? "")
    .replaceAll("&", "&amp;").replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;").replaceAll('"', "&quot;")
    .replaceAll("'", "&#039;");
}
function cpNumber(value) { const n = Number(value); return Number.isFinite(n) ? n : 0; }
function cpMoney(value) {
  return new Intl.NumberFormat("pl-PL", {style:"currency",currency:"PLN",maximumFractionDigits:2}).format(cpNumber(value));
}
function cpPercent(value) {
  return `${new Intl.NumberFormat("pl-PL",{minimumFractionDigits:1,maximumFractionDigits:2}).format(cpNumber(value))}%`;
}
function cpRecommendationLabel(value) {
  const v=String(value||"").trim().toUpperCase();
  return {BUY:"KUP",HOLD:"TRZYMAJ",SELL:"SPRZEDAJ",REDUCE:"REDUKUJ",WATCH:"OBSERWUJ",WAIT:"CZEKAJ"}[v]||v||"—";
}
function cpDecisionClass(value) {
  const v=String(value||"").trim().toUpperCase();
  if(["BUY","ADD","ALLOW"].includes(v)) return "capital-plan-decision capital-plan-decision--positive";
  if(["SELL","REDUCE","NO_ADD","OVERWEIGHT"].includes(v)) return "capital-plan-decision capital-plan-decision--negative";
  return "capital-plan-decision capital-plan-decision--neutral";
}
function cpStatusClass(status) {
  const t=String(status||"").toUpperCase();
  if(t.includes("PRZEWAŻ")) return "capital-plan-status capital-plan-status--negative";
  if(t.includes("NORMIE")) return "capital-plan-status capital-plan-status--neutral";
  return "capital-plan-status capital-plan-status--positive";
}
async function cpRequest(url) {
  const response=await fetch(url,{credentials:"same-origin",headers:{"Accept":"application/json"}});
  if(!response.ok){const body=await response.json().catch(()=>({}));throw new Error(body.detail||`HTTP ${response.status}`);}
  return response.json();
}
function cpDecisionKey(market,ticker){return `${String(market||"").trim().toUpperCase()}::${String(ticker||"").trim().toUpperCase()}`;}
function cpDecisionMap(report){
  const map=new Map(); const items=Array.isArray(report?.items)?report.items:[];
  for(const item of items){
    const ticker=String(item?.ticker||"").trim().toUpperCase(); if(!ticker) continue;
    const market=String(item?.market||"").trim().toUpperCase();
    map.set(cpDecisionKey(market,ticker),item);
    if(!map.has(cpDecisionKey("",ticker))) map.set(cpDecisionKey("",ticker),item);
  }
  return map;
}
function cpDecisionFor(map,position){
  const ticker=String(position?.ticker||"").trim().toUpperCase();
  const market=String(position?.market||"").trim().toUpperCase();
  return map.get(cpDecisionKey(market,ticker))||map.get(cpDecisionKey("",ticker))||null;
}

function cpDecisionQualification(decision, position) {
  const recommendation = String(decision?.recommendation || "").trim().toUpperCase();
  const confidence = Number(decision?.confidence);
  const capacity = Number(position?.max_add_capacity_pln);
  const decisionReady = decision?.decision_ready;
  const hardRisk = decision?.hard_financial_risk === true;
  const evidence = String(decision?.evidence_quality || "").trim().toUpperCase();

  if (!decision || !recommendation) {
    return {code:"UNAVAILABLE", label:"BRAK KWALIFIKACJI", reason:"Brak aktualnej decyzji Decision Center."};
  }
  if (!Number.isFinite(capacity) || capacity <= 0) {
    return {code:"NO_ADD", label:"NIE ZWIĘKSZAJ", reason:"Brak wolnej pojemności pozycji."};
  }
  if (hardRisk || ["SELL","REDUCE","AVOID"].includes(recommendation)) {
    return {code:"NO_ADD", label:"NIE ZWIĘKSZAJ", reason:hardRisk ? "Decision Center sygnalizuje twarde ryzyko finansowe." : `Decyzja ${recommendation} nie uzasadnia zwiększania pozycji.`};
  }
  if (["HOLD","WATCH","WAIT"].includes(recommendation)) {
    return {code:"WATCH", label:"OBSERWUJ", reason:`Decyzja ${recommendation} nie jest sygnałem zwiększenia pozycji.`};
  }
  if (recommendation === "BUY") {
    if (decisionReady === false) {
      return {code:"WATCH", label:"OBSERWUJ", reason:"Sygnał KUP nie jest jeszcze oznaczony jako decision-ready."};
    }
    if (["INSUFFICIENT","LOW"].includes(evidence)) {
      return {code:"WATCH", label:"OBSERWUJ", reason:`Jakość evidence (${evidence}) jest zbyt niska do kwalifikacji zwiększenia.`};
    }
    if (Number.isFinite(confidence) && confidence >= 70) {
      return {code:"CONSIDER_ADD", label:"ROZWAŻ ZWIĘKSZENIE", reason:`KUP z pewnością ${confidence.toFixed(0)}% i dodatnią wolną pojemnością.`};
    }
    return {code:"WATCH", label:"OBSERWUJ", reason:Number.isFinite(confidence) ? `KUP, ale pewność ${confidence.toFixed(0)}% jest poniżej progu 70%.` : "KUP bez wiarygodnej wartości pewności."};
  }
  return {code:"UNAVAILABLE", label:"BRAK KWALIFIKACJI", reason:`Nieobsługiwana decyzja: ${recommendation}.`};
}

function cpQualificationClass(code) {
  const normalized = String(code || "").toUpperCase();
  if (normalized === "CONSIDER_ADD") return "capital-plan-qualification capital-plan-qualification--positive";
  if (normalized === "NO_ADD") return "capital-plan-qualification capital-plan-qualification--negative";
  if (normalized === "WATCH") return "capital-plan-qualification capital-plan-qualification--neutral";
  return "capital-plan-qualification capital-plan-qualification--muted";
}
class CapitalPlanView {
  constructor(root=document){
    this.root=root; this.loading=false; this.loaded=false; this.report=null;
    this.decisionReport=null; this.decisionAvailable=false; this.bound=false;
  }
  el(id){return this.root.querySelector(`#${id}`);}
  bind(){if(this.bound)return;this.bound=true;this.el("capital-plan-refresh")?.addEventListener("click",()=>this.load(true));}
  async activate(){this.bind();await this.load(false);}
  setMessage(text,error=false){
    const node=this.el("capital-plan-message");if(!node)return;
    node.hidden=!text;node.textContent=text||"";
    node.className=error?"operation-message capital-plan-message-error":"operation-message";
  }
  async load(force=false){
    if(this.loading||(this.loaded&&!force))return;
    this.loading=true;this.setMessage("Pobieranie planu kapitału…");
    try{
      const [planResult,decisionResult]=await Promise.allSettled([
        cpRequest("/api/v1/portfolio/capital-plan"),
        cpRequest("/api/v1/decision-center"),
      ]);
      if(planResult.status!=="fulfilled") throw planResult.reason;
      this.report=planResult.value;
      this.decisionAvailable=decisionResult.status==="fulfilled";
      this.decisionReport=this.decisionAvailable?decisionResult.value:null;
      this.loaded=true;this.render();
      if(this.decisionAvailable) this.setMessage("");
      else this.setMessage("Plan kapitału działa poprawnie, ale kontekst Decision Center jest chwilowo niedostępny.");
    }catch(error){
      this.setMessage(error?.message||"Nie udało się pobrać planu kapitału.",true);
    }finally{this.loading=false;}
  }
  render(){
    const data=this.report||{};
    const metrics={
      "capital-plan-cash":cpMoney(data.available_cash_pln),
      "capital-plan-reserve":cpMoney(data.reserve_pln),
      "capital-plan-deployable":cpMoney(data.deployable_pln),
      "capital-plan-max-weight":cpPercent(data.max_position_pct),
    };
    Object.entries(metrics).forEach(([id,value])=>{const node=this.el(id);if(node)node.textContent=value;});
    const reserveMeta=this.el("capital-plan-reserve-meta");if(reserveMeta)reserveMeta.textContent=`Rezerwa ${cpPercent(data.reserve_pct)}`;
    const summary=this.el("capital-plan-summary");
    if(summary)summary.textContent=`${data.position_count||0} pozycji · alokacja techniczna ${cpMoney(data.planned_pln)} · pozostało ${cpMoney(data.remaining_pln)}`;
    const notice=this.el("capital-plan-notice");
    if(notice)notice.textContent=data.notice||"Plan jest informacyjny i nie stanowi rekomendacji zakupu.";
    const decisionNotice=this.el("capital-plan-decision-notice");
    if(decisionNotice)decisionNotice.textContent=this.decisionAvailable
      ?"Decyzja i pewność pochodzą z istniejącego Decision Center. Nie zmieniają alokacji technicznej."
      :"Kontekst Decision Center jest niedostępny. Alokacja techniczna pozostaje bez zmian.";
    const warnings=this.el("capital-plan-warnings");
    const warningItems=Array.isArray(data.warnings)?data.warnings:[];
    if(warnings){warnings.innerHTML=warningItems.map(x=>`<li>${cpEscape(x)}</li>`).join("");warnings.hidden=!warningItems.length;}
    const body=this.el("capital-plan-positions-body");if(!body)return;
    const positions=Array.isArray(data.positions)?data.positions:[];
    if(!positions.length){body.innerHTML='<tr><td colspan="11" class="empty-state">Brak pozycji do analizy.</td></tr>';return;}
    const decisionMap=cpDecisionMap(this.decisionReport);
    body.innerHTML=positions.map(item=>{
      const decision=cpDecisionFor(decisionMap,item);
      const recommendation=String(decision?.recommendation||"").toUpperCase();
      const confidence=decision&&Number.isFinite(Number(decision.confidence))?`${Number(decision.confidence).toFixed(0)}%`:"—";
      const qualification=cpDecisionQualification(decision,item);
      return `<tr>
        <td><strong>${cpEscape(item.ticker)}</strong><small>${cpEscape(item.name||item.market||"")}</small></td>
        <td>${cpEscape(item.account_type||"—")}<small>${cpEscape(item.account_number||"")}</small></td>
        <td class="numeric">${cpMoney(item.value_pln)}</td>
        <td class="numeric">${cpPercent(item.current_weight_pct)}</td>
        <td class="numeric">${cpPercent(item.max_weight_pct)}</td>
        <td class="numeric">${cpMoney(item.max_add_capacity_pln)}</td>
        <td class="numeric"><strong>${cpMoney(item.planned_amount_pln)}</strong></td>
        <td><span class="${cpDecisionClass(recommendation)}">${cpEscape(cpRecommendationLabel(recommendation))}</span></td>
        <td class="numeric">${cpEscape(confidence)}</td>
        <td><span class="${cpQualificationClass(qualification.code)}" title="${cpEscape(qualification.reason)}">${cpEscape(qualification.label)}</span></td>
        <td><span class="${cpStatusClass(item.status)}">${cpEscape(item.status||"—")}</span></td>
      </tr>`;
    }).join("");
  }
}
export {CapitalPlanView,cpEscape,cpMoney,cpPercent,cpDecisionMap,cpDecisionFor,cpDecisionQualification,cpQualificationClass};
