const money=(v,c="PLN")=>v==null?"—":`${Number(v).toLocaleString("pl-PL",{maximumFractionDigits:2})} ${c}`;
export class FairValueView{
 constructor(d,api){this.d=d;this.api=api;this.items=[];this.bind();}
 bind(){this.d.querySelector('#fv-refresh')?.addEventListener('click',()=>this.load());}
 async load(){const data=await this.api.list();this.items=data.items||[];this.render();}
 render(){const body=this.d.querySelector('#fv-items-body');if(!body)return;body.innerHTML=this.items.length?this.items.map(x=>`<tr><td><strong>${x.ticker}</strong><small>${x.market}</small></td><td>${money(x.current_price,x.currency)}</td><td><strong>${money(x.proposed_fair_value,x.currency)}</strong></td><td>${x.confidence_score}%</td><td><span class="status-badge status-${x.status.toLowerCase()}">${x.status}</span></td><td>${x.models.map(m=>`${m.label}: ${money(m.fair_value,x.currency)}`).join('<br>')}</td><td>${x.status==='PENDING'?`<button class="button fv-approve" data-id="${x.id}">Zatwierdź</button> <button class="button button-secondary fv-reject" data-id="${x.id}">Odrzuć</button>`:'—'}</td></tr>`).join(''):'<tr><td colspan="7" class="empty-state">Brak propozycji Fair Value.</td></tr>';body.querySelectorAll('.fv-approve').forEach(b=>b.onclick=()=>this.review(b.dataset.id,'APPROVE'));body.querySelectorAll('.fv-reject').forEach(b=>b.onclick=()=>this.review(b.dataset.id,'REJECT'));}
 async review(id,action){await this.api.review(id,action,'Weryfikacja użytkownika');await this.load();}
}
