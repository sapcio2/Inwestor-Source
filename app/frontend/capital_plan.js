function cpEscape(value) {
  return String(value ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#039;");
}
function cpNumber(value) { const parsed = Number(value); return Number.isFinite(parsed) ? parsed : 0; }
function cpMoney(value) { return new Intl.NumberFormat("pl-PL", {style:"currency",currency:"PLN",maximumFractionDigits:2}).format(cpNumber(value)); }
function cpPercent(value) { return `${new Intl.NumberFormat("pl-PL", {minimumFractionDigits:1,maximumFractionDigits:2}).format(cpNumber(value))}%`; }
function cpStatusClass(status) {
  const text=String(status||"").toUpperCase();
  if (text.includes("PRZEWAŻ")) return "capital-plan-status capital-plan-status--negative";
  if (text.includes("NORMIE")) return "capital-plan-status capital-plan-status--neutral";
  return "capital-plan-status capital-plan-status--positive";
}
async function cpRequest(url) {
  const response=await fetch(url,{credentials:"same-origin",headers:{"Accept":"application/json"}});
  if(!response.ok){const body=await response.json().catch(()=>({}));throw new Error(body.detail||`HTTP ${response.status}`);} return response.json();
}
class CapitalPlanView {
  constructor(root=document){this.root=root;this.loading=false;this.loaded=false;this.report=null;this.bound=false;}
  el(id){return this.root.querySelector(`#${id}`);}
  bind(){if(this.bound)return;this.bound=true;this.el("capital-plan-refresh")?.addEventListener("click",()=>this.load(true));}
  async activate(){this.bind();await this.load(false);}
  setMessage(text,error=false){const node=this.el("capital-plan-message");if(!node)return;node.hidden=!text;node.textContent=text||"";node.className=error?"operation-message capital-plan-message-error":"operation-message";}
  async load(force=false){
    if(this.loading||(this.loaded&&!force))return;this.loading=true;this.setMessage("Pobieranie planu kapitału…");
    try{this.report=await cpRequest("/api/v1/portfolio/capital-plan");this.loaded=true;this.render();this.setMessage("");}
    catch(error){this.setMessage(error?.message||"Nie udało się pobrać planu kapitału.",true);}finally{this.loading=false;}
  }
  render(){
    const data=this.report||{};
    const metrics={"capital-plan-cash":cpMoney(data.available_cash_pln),"capital-plan-reserve":cpMoney(data.reserve_pln),"capital-plan-deployable":cpMoney(data.deployable_pln),"capital-plan-max-weight":cpPercent(data.max_position_pct)};
    Object.entries(metrics).forEach(([id,value])=>{const node=this.el(id);if(node)node.textContent=value;});
    const reserveMeta=this.el("capital-plan-reserve-meta");if(reserveMeta)reserveMeta.textContent=`Rezerwa ${cpPercent(data.reserve_pct)}`;
    const summary=this.el("capital-plan-summary");if(summary)summary.textContent=`${data.position_count||0} pozycji · alokacja techniczna ${cpMoney(data.planned_pln)} · pozostało ${cpMoney(data.remaining_pln)}`;
    const notice=this.el("capital-plan-notice");if(notice)notice.textContent=data.notice||"Plan jest informacyjny i nie stanowi rekomendacji zakupu.";
    const warnings=this.el("capital-plan-warnings");const warningItems=Array.isArray(data.warnings)?data.warnings:[];if(warnings){warnings.innerHTML=warningItems.map(item=>`<li>${cpEscape(item)}</li>`).join("");warnings.hidden=!warningItems.length;}
    const body=this.el("capital-plan-positions-body");if(!body)return;const positions=Array.isArray(data.positions)?data.positions:[];
    if(!positions.length){body.innerHTML='<tr><td colspan="8" class="empty-state">Brak pozycji do analizy.</td></tr>';return;}
    body.innerHTML=positions.map(item=>`<tr><td><strong>${cpEscape(item.ticker)}</strong><small>${cpEscape(item.name||item.market||"")}</small></td><td>${cpEscape(item.account_type||"—")}<small>${cpEscape(item.account_number||"")}</small></td><td class="numeric">${cpMoney(item.value_pln)}</td><td class="numeric">${cpPercent(item.current_weight_pct)}</td><td class="numeric">${cpPercent(item.max_weight_pct)}</td><td class="numeric">${cpMoney(item.max_add_capacity_pln)}</td><td class="numeric"><strong>${cpMoney(item.planned_amount_pln)}</strong></td><td><span class="${cpStatusClass(item.status)}">${cpEscape(item.status||"—")}</span></td></tr>`).join("");
  }
}
export { CapitalPlanView, cpEscape, cpMoney, cpPercent };
