/* Focus portfolio. Fictional data; nothing persists. No transport or API client. */
(() => {
"use strict";
const $=sel=>document.querySelector(sel);
const root=$('#workspace'), dlg=$('#popup'), toast=$('.toast');
const sourceCases=window.focusRules.scenarios;
const esc=value=>String(value??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
let lang='it',page='entry',current=0,items=[],role='lead',localeTimer=0,sortBy='action',phase='any',q='',pageN=1,span=7,drawerText='';
const it=(a,b)=>lang==='it'?a:b;
const dual=(a)=>a[Number(lang==='en')];
const engine=window.focusRules.local;
const sections=['overview','tickets','review','kb','metrics','settings'];
const rt=()=>[['Panoramica','Overview'],['Ticket','Tickets'],['Revisioni','Reviews'],['Conoscenze','Knowledge'],['Analisi','Analytics'],['Impostazioni','Settings']];
const catalogue={
 shipping:[['Spedizioni','Shipping'],['Spedizione standard','Standard shipping'],['La spedizione standard costa 4,90 € ed è gratuita per acquisti da 60 € in su. La consegna richiede 3–5 giorni lavorativi.','Standard shipping costs €4.90 and is free for purchases of €60 or more. Delivery takes 3–5 business days.'],3,2],
 returns:[['Resi','Returns'],['Modalità di reso','Return policy'],['Puoi richiedere un reso entro 30 giorni dalla consegna. Apri la sezione Ordini e scegli «Avvia reso». Conserva la ricevuta di consegna al corriere.','Returns can be requested within 30 days of delivery. Open Orders and choose “Start a return”. Keep the carrier receipt.'],2,1],
 product:[['Prodotto','Product'],['Guida ai prodotti','Product guide'],['Le istruzioni per ogni prodotto si trovano nella scheda «Uso e manutenzione». Prima dell’utilizzo, consulta il manuale del tuo modello.','Instructions are under “Use and care” on the product page. Before use, read the manual for your model.'],4,3],
 technical:[['Assistenza tecnica','Technical support'],['Accesso al portale','Portal access'],['Se la pagina di accesso non si carica, aggiorna il browser. Se il problema persiste, indica il messaggio di errore senza includere la password.','If the sign-in page does not load, update the browser. If the issue persists, describe the error without sharing your password.'],1,1]
};
const category=k=>catalogue[k]?dual(catalogue[k][0]):({
 privacy:it('Protezione dei dati personali','Privacy'),unknown:it('Da definire','Unknown'),billing:it('Pagamenti','Billing'),complaint:it('Reclami','Complaints'),delay:it('Ritardi','Delay'),damage:it('Articolo danneggiato','Damaged item')
})[k]||it('Altro','Other');
const statusNames=()=>({fresh:it('Da analizzare','New'),ready:it('Bozza disponibile','Draft available'),correct:it('Da correggere','Needs edits'),review:it('Da approvare','Awaiting approval'),approved:it('Approvata · da inviare','Approved · not sent'),sent:it('Invio simulato completato','Delivery simulation complete'),stale:it('Approvazione invalidata','Approval invalidated'),supervisor:it('Al supervisore','Escalated'),checked:it('Preso in carico dal supervisore','Taken over by supervisor'),resolved:it('Risolto','Resolved'),manual:it('Da chiarire','Needs clarification'),unavailable:it('Fonte assente','Missing evidence')});
function state(t){return '<span class="status '+(['approved','sent','resolved'].includes(t.status)?'done':['correct','stale','supervisor','manual','unavailable'].includes(t.status)?'warn':['fresh','checked','ready','review'].includes(t.status)?'neutral':'')+'">'+statusNames()[t.status]+'</span>'}
const risk=k=>({medium:it('Medio','Medium'),low:it('Basso','Low'),high:it('Alto','High'),unknown:it('Da valutare','Unknown')})[k];
const priority=p=>p==='high'?it('Alta','High'):p==='urgent'?it('Urgente','Urgent'):it('Normale','Normal');
const b=(key,label,c='secondary',args='')=>'<button type="button" class="'+c+'" data-action="'+key+'" '+args+'>'+label+'</button>';
const language=()=>'<button type="button" class="lang" data-action="language" lang="'+(lang==='it'?'en':'it')+'">'+it('English','Italiano')+'</button>';
function logo(){return '<span class="brand">Customer Support <span>Agent</span></span>'}
const identity=()=>'<div class="user"><strong>'+it('Elisa Greco','Elisa Greco')+'</strong><small>'+(role==='lead'?it('Supervisore','Supervisor'):it('Operatore','Operator'))+'</small></div>';
const band=()=>'<span class="local">'+it('Demo offline','Offline demo')+'</span>';
const navTitle=id=>dual(rt()[sections.indexOf(id)]||['Ticket','Tickets']);
const nav=()=>'<nav class="nav" aria-label="'+it('Principale','Main')+'">'+sections.map(id=>b('page:'+id,navTitle(id)+(id==='review'&&count('review')?' <span class="navCount">'+count('review')+'</span>':''),'',page===id||(['new','case'].includes(page)&&id==='tickets')?'aria-current="page"':'')).join('')+'</nav>';
const when=(h)=>it('Oggi, ','Today, ')+h;
const title=(x)=>esc(dual(x.subject));
const contentOf=(x)=>x.messages[lang];
const decisions=(x)=>x.events.filter(k=>['approved','correct'].includes(k[0]));
const reasonTitle=a=>({fresh:it('Ticket acquisito','Ticket received'),ready:it('Analisi e fonte consultate','Analysis and evidence available'),rev:it('Bozza modificata','Draft edited'),review:it('Revisione salvata','Revision saved'),approved:it('Approvazione umana','Human approval'),correct:it('Modifiche richieste','Changes requested'),stale:it('Approvazione invalidata','Approval invalidated'),sent:it('Registrata ricevuta simulata','Simulated receipt recorded'),supervisor:it('Richiesta al supervisore','Supervisor review requested'),manual:it('Chiarimenti necessari','More information needed'),checked:it('Preso in carico dal supervisore','Taken over by supervisor'),resolved:it('Risolto','Resolved'),note:it('Nota interna salvata','Internal note saved'),unavailable:it('Nessuna fonte disponibile','No evidence available')})[a];
const reason=k=>({sensitive_request:it('Dati sensibili o azione delicata. Serve il supervisore.','Sensitive request. A supervisor must take over.'),untrusted_input:it('Possibili istruzioni ostili. Revisione obbligatoria.','Untrusted instructions. Manual review required.'),missing_facts:it('Servono dati verificati prima di proporre una risposta.','Verify the missing facts before replying.'),lookup:it('Ricerca negli articoli dimostrativi attivi.','Checking active sample articles.')})[k];
const mail=t=>t.name.toLowerCase().replace(/[^a-z]+/g,'.').replace(/^\.+|\.+$/g,'')+'@esempio.invalid';
const getCase=()=>items.find(k=>k.id===current);
const pendingUrgency=t=>!['sent','resolved'].includes(t.status)&&t.info?.priority==='urgent';
const workOrder=list=>[...list].sort((a,b)=>Number(pendingUrgency(b))-Number(pendingUrgency(a)));
const count=x=>items.filter(t=>t.status===x).length;
function log(t,action,note=''){t.events.unshift([action,t.hour,note,['review','approved','correct','stale','sent'].includes(action)?t.revision:0])}
// Only a curated, unmodified demonstration request has a matching sample article.
function advice(info){
 const stage=info.route==='escalate'?it('Revisione del supervisore richiesta prima di preparare la risposta.','Supervisor review is required before drafting.'):
 info.route==='uncertain'?it('Verifica i dati mancanti prima di preparare la risposta.','Check missing facts before drafting.'):
 it('Controlla la fonte e il destinatario prima di approvare.','Check the source and recipient before approval.');
 const signal=({
  danger:it('Possibile danno fisico','Possible physical harm'),
  data:it('Possibile esposizione di dati','Possible disclosure'),
  money:it('Verifica finanziaria','Financial review'),
  access:it('Operazione protetta','Protected operation'),
  rights:it('Diritti sui dati','Data rights'),
  legal:it('Controversia o abuso','Dispute or abuse'),
  integrity:it('Richiesta delicata','Sensitive request'),
  possible:it('Rischio da chiarire','Risk to investigate')
 })[info.signal];
 return '<p>'+(signal?signal+'. ':'')+stage+'</p>';
}
function verified(t){return !t.referred&&sourceCases.some(pair=>pair.some(row=>row.text===contentOf(t)&&row.topic===t.info?.topic))&&!!t.info&&!!catalogue[t.info.topic]&&t.info.route==='lookup'&&t.info.risk==='low'}
function excerpt(t){
 let article=catalogue[t.info?.topic];
 return article&&verified(t)?article[2][t.language==='it'?0:1]:'';
}
function original(t){
 const intro=t.language==='it'?'Buongiorno '+t.name.split(' ')[0]+',\n\n':'Hello '+t.name.split(' ')[0]+',\n\n';
 return intro+excerpt(t)+(t.language==='it'?'\n\nCordiali saluti,\nElisa':'\n\nKind regards,\nElisa')
}
function analyze(t){
 const msg=contentOf(t);
 t.info=engine(msg);t.version++;t.approval=null;t.draft='';t.fixed=null;t.reason='';t.checked=false;
 t.status=t.info.route==='escalate'?'supervisor':t.info.route==='uncertain'?'manual':verified(t)?'ready':'unavailable';
 if(verified(t))t.draft=original(t);
 log(t,t.status);
}
function revise(t){
 if(t.status==='sent'||!verified(t)||!t.draft.trim())return false;
 t.revision++;
 t.versions.push({revision:t.revision,text:t.draft,source:excerpt(t),recipient:mail(t),version:t.version,decision:null});
 t.fixed=t.versions.at(-1);t.approval=null;t.status='review';t.reason='';t.checked=false;log(t,'review');return true;
}
function makeCase(id,name,subject,messages,hour,language){
 return {id,name,subject,messages,hour,language,revision:0,version:0,info:null,checked:false,status:'fresh',draft:'',reason:'',notes:[],events:[['fresh',hour,'']],versions:[],approval:null,fixed:null,delivered:false};
}
function restart(){
 let records=[
 ['Martina Ferri','Costi della spedizione standard','Standard shipping costs','10:24',0,'it','review'],
 ['Adam Bell','Richiesta di cancellazione dei dati','Data deletion request','10:12',2,'en','supervisor'],
 ['Leo Villa','Scadenza per il reso','Return deadline','09:57',1,'it','ready'],
 ['Nora Verdi','Aiuto con una richiesta','Help with a request','09:40',4,'it','manual'],
 ['Clara Rose','Istruzioni per il prodotto','Product instructions','09:08',3,'en','review'],
 ['Sofia Neri','Come avviare un reso','How to start a return','08:46',1,'it','fresh'],
 ['Maya Reed','Dove si trova il manuale?','Where is the user manual?','08:12',3,'en','correct']
 ];
 items=records.map(([name,itTitle,enTitle,hour,k,lang0,initial],i)=>{
  let message=sourceCases[k][+(lang0==='en')].text;
  let t=makeCase(1248-i,name,[itTitle,enTitle],{it:message,en:message},hour,lang0);
  if(initial!=='fresh')analyze(t);
  if(initial==='review'&&verified(t))revise(t);
  if(initial==='correct'&&verified(t)){revise(t);t.status='correct';t.fixed.decision='correct';t.fixed.why=t.language==='it'?'Verifica il riferimento.':'Check the reference.';log(t,'correct',t.fixed.why)}
  return t
 });
 current=items[0].id;phase='any';q='';sortBy='action';pageN=1;span=7;drawerText='';role='lead';
}
const nameOf=p=>({entry:it('Accesso demo','Demo access'),new:it('Nuovo ticket','New ticket'),case:it('Dettaglio','Details')})[p]||navTitle(p);
const link=(a,txt)=>b(a,txt,'link');
const heading=(h,desc='',cta='')=>'<div class="page-heading"><div><h1 tabindex="-1">'+h+'</h1>'+(desc?'<p>'+desc+'</p>':'')+'</div>'+cta+'</div>';
function tags(t){return '<span>'+category(t.info?.topic)+'</span><span class="'+(t.info?.priority==='urgent'?'priority-urgent':'')+'">'+priority(t.info?.priority)+'</span><span class="rowtag">'+state(t)+'</span><time>'+t.hour+'</time>'}
function ticketList(list){
 if(!list.length)return '<p class="empty" role="status">'+it('Nessun ticket per questa selezione.','No tickets match your selection.')+'</p>';
 return '<div class="ticket-list"><div class="ticket-list-header" aria-hidden="true"><span>'+it('Richiesta','Request')+'</span><span>'+it('Categoria','Category')+'</span><span>'+it('Priorità','Priority')+'</span><span>'+it('Stato','Status')+'</span><span>'+it('Ora','Time')+'</span></div>'+list.map(t=>b('ticket:'+t.id,'<span><strong>#'+t.id+' · '+title(t)+'</strong><small>'+(pendingUrgency(t)?'<b class="mobileUrgent">'+it('Urgente','Urgent')+' · </b>':'')+esc(t.name)+' · '+t.language.toUpperCase()+'</small></span>'+tags(t),'ticket-row')).join('')+'</div>'
}
function options(pairs,key){return pairs.map(([v,n])=>'<option value="'+v+'" '+(String(v)===String(key)?'selected':'')+'>'+n+'</option>').join('')}
function stats(){
 return '<div class="stats">'+[[items.filter(t=>!['sent','resolved'].includes(t.status)).length,it('Ticket attivi','Active tickets'),'tickets'],[count('review'),it('Da approvare','Awaiting approval'),'review'],[count('supervisor'),it('Al supervisore','Escalations'),'supervisor']].map(([n,label,id])=>b('stat:'+id,'<strong>'+n+'</strong><span>'+label+'</span>','stat statLink')).join('')+'</div>'
}
function pageIntro(){
 return '<div class="intro"><span class="brand">Customer Support <span>Agent</span></span><div class="login-box"><div class="entryDemo">'+band()+language()+'</div><h1 tabindex="-1">'+it('Area dimostrativa','Demo workspace')+'</h1><p>'+it('Esamina una richiesta, confronta la bozza con la fonte e decidi se approvarla. Tutto avviene nel browser.','Inspect a request, compare a draft with its source and decide whether to approve it. Everything runs in this browser.')+'</p>'+b('page:overview',it('Apri la demo','Open demo'),'primary')+'<p class="hint">'+it('Usa solo dati fittizi. Nessun account o invio reale.','Use fictional data only. No account or real delivery.')+'</p></div></div>'
}
function overview(){
 let focus=items.find(pendingUrgency)??items.find(t=>t.status==='review')??items.find(t=>!['sent','resolved'].includes(t.status))??items[0];
 return heading(it('Panoramica','Overview'),it('Attività della sessione · Dati di esempio','Session activity · Sample data'),b('page:new','+ '+it('Nuovo ticket','New ticket'),'primary'))+stats()+
 '<div class="section-head"><h2>'+it('Da esaminare','Up next')+'</h2>'+link('page:review',it('Coda di revisione','Review queue'))+'</div>'+
 '<div class="lead-case"><div><small> #'+focus.id+' · '+esc(focus.name)+'</small><h3>'+title(focus)+'</h3><p lang="'+focus.language+'">'+esc(contentOf(focus))+'</p></div>'+b('ticket:'+focus.id,it('Apri ticket','Open ticket'),'primary')+'</div>'+
 '<div class="section-head"><h2>'+it('Richieste in ordine di intervento','Requests by action priority')+'</h2>'+link('page:tickets',it('Vedi tutti','View all'))+'</div>'+ticketList(workOrder(items).slice(0,5))
}
function selected(){
 let idx=page==='review'?items.filter(t=>t.status==='review'):items;
 if(phase==='supervisor')idx=idx.filter(t=>t.status==='supervisor');
 else if(phase==='active')idx=idx.filter(t=>!['sent','resolved'].includes(t.status));
 else if(phase==='urgent')idx=idx.filter(t=>t.info?.priority==='urgent')
 else if(phase!=='any')idx=idx.filter(t=>t.status===phase);
 if(q.trim())idx=idx.filter(t=>[t.name,t.subject.join(' '),t.id,contentOf(t)].join(' ').toLowerCase().includes(q.trim().toLowerCase()));
 return sortBy==='oldest'?[...idx].reverse():sortBy==='action'?workOrder(idx):idx
}
function listBody(){
 let all=selected(),itemsPage=all.slice(8*(pageN-1),8*pageN);
 return '<p class="result" role="status">'+all.length+' '+(all.length===1?it('risultato','result'):it('risultati','results'))+'</p>'+ticketList(itemsPage)+'<div class="form-actions">'+(pageN>1?b('prev',it('Indietro','Previous')):'')+(pageN*8<all.length?b('next',it('Altri ticket','Next tickets')):'')+'</div>'
}
function inbox(){
 let reviewing=page==='review';
 return heading(reviewing?it('Revisioni','Reviews'):it('Ticket','Tickets'),reviewing?it('Controlla fonte, versione e destinatario.','Check the source, revision and recipient.'):'',reviewing?'':b('page:new','+ '+it('Nuovo ticket','New ticket'),'primary'))+
 '<div class="toolbar"><input autocomplete="off" type="search" class="search" maxlength="120" data-field="find" aria-label="'+it('Cerca ticket','Find ticket')+'" placeholder="'+it('Cerca ticket per oggetto o nome','Search by subject or name')+'" value="'+esc(q)+'">'+
 (reviewing?'':'<select data-field="status" aria-label="'+it('Stato','Status')+'">'+options([['any',it('Tutti gli stati','All states')],['active',it('Aperti','Open')],['urgent',it('Priorità urgente','Urgent priority')],...Object.entries(statusNames())],phase)+'</select>')+
 '<select data-field="sort" aria-label="'+it('Ordina per','Sort by')+'">'+options([['action',it('Urgenti aperti prima','Urgent open first')],['recent',it('Più recenti','Newest')],['oldest',it('Meno recenti','Oldest')]],sortBy)+'</select>'+b('clear',it('Azzera filtri','Reset filters'),'subtle')+'</div><div id="rows">'+listBody()+'</div>'
}

function meta(t){
 let k=t.info;
 return '<div class="meta"><span>#'+t.id+'</span><span>'+category(k?.topic)+'</span><span class="'+(k?.priority==='urgent'?'priority-urgent':'')+'">'+it('Priorità','Priority')+' '+(k?priority(k.priority):'—')+'</span><span class="'+(k?.risk==='high'?'risk-high':'')+'">'+it('Rischio','Risk')+' '+(k?risk(k.risk):'—')+'</span><span>'+t.language.toUpperCase()+'</span><span>'+when(t.hour)+'</span></div>'
}
function evidence(t){
 let a=catalogue[t.info?.topic];
 const desc=t.info?it('Nessuna fonte associata','No source linked'):it('Prima di consultare le fonti, analizza la richiesta.','Analyze the request before consulting sources.');
 return '<section class="source-panel"><h2>'+it('Fonte consultata','Reference source')+'</h2>'+(verified(t)?
 '<div class="source"><div class="source-top"><strong>'+dual(a[1])+'</strong><small>v'+a[3]+' · § '+a[4]+'</small></div><p lang="'+t.language+'">'+excerpt(t)+'</p>'+link('article:'+t.info.topic,it('Apri documento','Open document'))+'</div>'+
 '<small class="source-meta">'+it('Fonte di esempio attiva. Verifica che valga per questa richiesta prima di approvare.','Active sample source. Check whether it applies to this request before approval.')+'</small>'
 :'<p class="hint">'+desc+'</p>')+
 (t.info?'<details class="details"><summary>'+it('Analisi e instradamento','Analysis and routing')+'</summary><dl><dt>'+it('Esito','Outcome')+'</dt><dd>'+it(t.info.route==='lookup'?'Ricerca fonte':t.info.route==='escalate'?'Supervisore':'Chiarimenti',t.info.route==='lookup'?'Source lookup':t.info.route==='escalate'?'Supervisor':'Clarification')+'</dd><dt>'+it('Metodo','Method')+'</dt><dd>'+it('Regole locali e supervisione simulata','Local rules and simulated supervision')+'</dd></dl>'+'<p>'+reason(t.info.reason)+'</p>'+advice(t.info)+'</details>':'')+'</section>'
}
function notePanel(t){
 const revisions=t.versions.length?'<details class="details"><summary>'+it('Revisioni salvate','Saved revisions')+' ('+t.versions.length+')</summary>'+[...t.versions].reverse().map(v=>'<section class="note-entry"><b>v'+v.revision+' · '+(v.invalidated?reasonTitle('stale'):v.decision?reasonTitle(v.decision):it('Salvata','Saved'))+'</b><p lang="'+t.language+'">'+esc(v.text)+'</p><p>'+esc(v.why)+'</p></section>').join('')+'</details>':'';
 return '<div class="detail-extras"><details class="details"><summary>'+it('Note interne','Internal notes')+' ('+t.notes.length+')</summary>'+t.notes.map(x=>'<p class="note-entry">'+esc(x)+'</p>').join('')+'<form class="note-form field" data-form="note"><label for="internal">'+it('Nuova nota interna','New internal note')+'</label><textarea id="internal" name="note" rows="2" required maxlength="600"></textarea><button class="secondary">'+it('Aggiungi nota','Add note')+'</button></form></details><details class="details"><summary>'+it('Dettagli ticket','Ticket properties')+'</summary><dl><dt>'+it('Assegnazione','Assigned to')+'</dt><dd>Elisa Greco</dd><dt>'+it('Lingua originale','Original language')+'</dt><dd>'+t.language.toUpperCase()+'</dd><dt>'+it('Canale','Channel')+'</dt><dd>'+it('Casella dimostrativa','Demo inbox')+'</dd></dl></details>'+revisions+'<details class="details"><summary>'+it('Cronologia','History')+' ('+t.events.length+')</summary><ol class="history-list">'+t.events.map(([k,h,n,rev])=>'<li>'+(rev?'v'+rev+' · ':'')+reasonTitle(k)+(n?' · '+esc(n):'')+'</li>').join('')+'</ol></details></div>'
}
const titleCase=t=>'<div class="ticket-title"><div class="title-row"><h1 tabindex="-1" lang="'+t.language+'">'+title(t)+'</h1>'+state(t)+'</div>'+meta(t)+'</div>';
function originalMessage(t){
 return '<div class="detail-section"><h2>'+it('Richiesta del cliente','Customer request')+'</h2><div class="sender"><strong>'+esc(t.name)+'</strong><time>'+when(t.hour)+'</time></div><p class="request" lang="'+t.language+'">'+esc(contentOf(t))+'</p></div>'
}
function field(name,text,type='text',limit=130,extra=''){
 let id='field-'+name;
 return '<div class="field"><label for="'+id+'">'+text+'</label>'+(type==='area'?'<textarea id="'+id+'" maxlength="'+limit+'" rows="3" name="'+name+'" '+extra+'></textarea>':'<input id="'+id+'" name="'+name+'" type="'+type+'" maxlength="'+limit+'" '+extra+'>')+'</div>'
}
const simulated=()=>'<small class="noticeLabel">'+it('Invio simulato · nessuna email reale','Simulated delivery · no real email')+'</small>';
function ticketView(t){
 return '<div class="breadcrumb">'+b('back',it('← Torna ai ticket','← Back to tickets'),'subtle')+b('queue',it('Coda ticket','Ticket queue'),'secondary trayBtn','aria-haspopup="dialog"')+'</div>'+titleCase(t)+
 '<div class="ticket-grid">'+originalMessage(t)+evidence(t)+'<section class="reply-column">'+response(t)+'</section>'+notePanel(t)+'</div>'
}
function response(t){
 const key=t.info,can=verified(t);
 let out='<div class="reply-header"><h2>'+it('Risposta assistita','Assisted reply')+'</h2><small>'+it('Simulazione','Simulation')+'</small></div>';
 if(!key)return out+'<p class="muted">'+it('Analizza il messaggio per individuare categoria, rischio e percorso.','Analyze the message to identify its category, risk and route.')+'</p><div class="action-row">'+b('run',it('Analizza richiesta','Analyze request'),'primary')+'</div>';
 if(!can){
  if(t.status==='resolved')return out+'<p class="notice ok">'+it('Risolto dal supervisore senza invio.','Resolved by supervisor without sending.')+'</p>';
  if(t.status==='checked')return out+'<p class="notice">'+it('L’invio resta bloccato. Solo il supervisore può chiudere il caso dopo l’intervento.','Delivery stays blocked. Only the supervisor can resolve the case after taking action.')+'</p>'+(role==='lead'?b('resolve',it('Segna come risolto','Mark as resolved'),'secondary'):b('role',it('Passa al supervisore demo','Switch to demo supervisor'),'secondary'));
  out+='<div class="notice warning"><b>'+it('Intervento umano necessario','Human action required')+'</b><p>'+(reason(key.reason)||it('Fonte da verificare.','Source requires verification.'))+'</p></div>';
  if(role==='lead')out+='<form data-form="manual">'+field('reason',it('Motivo della presa in carico','Reason for taking over'),'area',320,'required minlength="2"')+'<button class="primary">'+it('Prendi in carico','Take over')+'</button></form>';
  else out+='<p>'+it('Solo il supervisore può registrare la verifica.','Only the supervisor can register a decision.')+'</p>'+b('role',it('Passa al supervisore demo','Switch to demo supervisor'),'secondary');
  return out+'<p class="hint">'+it('In questa demo un caso senza riscontro resta senza invio.','Cases without evidence cannot be sent in this demo.')+'</p>'
 }
 if(t.status==='sent')return out+'<div role="status" class="notice ok"><b>'+it('Invio simulato completato','Delivery simulated')+'</b><p>'+it('Registrata una ricevuta locale per la revisione ','Local receipt recorded for revision ')+t.revision+'. '+it('Nessuna email inviata.','No email sent.')+'</p></div><p class="hint">'+esc(mail(t))+'</p><p class="readout" lang="'+t.language+'">'+esc(t.draft)+'</p>'+b('page:tickets',it('Torna ai ticket','Return to tickets'),'secondary');
 if(t.status==='approved'&&isApproved(t)){
  if(role!=='lead')return out+'<p class="notice">'+it('Solo il supervisore può simulare l’invio della versione approvata.','Only the supervisor can simulate delivery of the approved version.')+'</p><p class="readout" lang="'+t.language+'">'+esc(t.draft)+'</p>';
  return out+'<div class="notice ok"><b>'+it('Approvata da Elisa Greco','Approved by Elisa Greco')+'</b><p>'+esc(t.approval.reason)+'</p></div><div class="sender"><strong>'+it('A: ','To: ')+mail(t)+'</strong><small>v'+t.revision+'</small></div><p class="readout" lang="'+t.language+'">'+esc(t.fixed.text)+'</p><div class="action-row">'+simulated()+'<div>'+link('edit',it('Modifica e invalida','Edit and invalidate'))+b('send',it('Simula invio','Simulate send'),'primary','aria-haspopup="dialog"')+'</div></div>'
 }
 let warn=t.status==='stale'?it('La decisione è scaduta. Salva e fai verificare il nuovo testo.','The decision is stale. Save the new text for review.'):t.status==='correct'?it('Correzioni richieste: ','Changes requested: ')+esc(t.fixed?.why||''):'';
 return out+(warn?'<p role="status" class="notice warning">'+warn+'</p>':'')+
 '<form class="editor" data-form="draft"><label for="reply">'+it('Testo per il cliente','Customer-facing reply')+'</label><textarea maxlength="4000" rows="9" lang="'+t.language+'" id="reply" name="reply" data-field="reply" required aria-describedby="hint">'+esc(t.draft)+'</textarea><label>'+it('Triage umano','Human triage')+'<select name="screening" required><option value="">'+it('Scegli un esito','Choose an outcome')+'</option><option value="checked">'+it('Ho verificato richiesta, rischio e fonte','I checked the request, risk and source')+'</option><option value="refer">'+it('Serve il supervisore','Supervisor needed')+'</option></select></label><div class="action-row">'+
 '<div>'+link('restore',it('Ripristina bozza','Restore draft'))+'</div><button class="primary">'+(t.status==='review'?it('Rivedi risposta','Review reply'):it('Salva per revisione','Save for review'))+'</button></div><p class="hint" id="hint">'+it('La bozza deriva dalla fonte. L’approvazione umana precede sempre l’invio simulato.','Draft based on the source. Human approval is always required before simulated delivery.')+'</p></form>'+
 '<p class="formFeedback" role="status"></p><div class="explain">'+link('excerpt',it('Usa solo l’estratto','Use excerpt only'))+link('recheck',it('Ripeti analisi','Reanalyze'))+'</div>'
}
function anchored(t){
 return verified(t)&&t.fixed!==null&&t.fixed.version===t.version&&t.fixed.text===t.draft&&t.fixed.revision===t.revision&&t.fixed.recipient===mail(t)&&t.fixed.source===excerpt(t)&&!t.delivered;
}
function isApproved(t){
 return t.status==='approved'&&anchored(t)&&t.fixed.decision==='approved'&&!!t.approval&&t.approval.snapshot===t.fixed&&t.approval.reason.length>=2
}
function decision(t){
 const status=anchored(t)&&t.status==='review'&&!t.fixed.decision;
 if(!status)return ticketView(t);
 let textOk=t.fixed.text===original(t)||t.fixed.text===excerpt(t);
 let denial=role!=='lead'?it('Solo il supervisore può approvare o rifiutare.','Only the supervisor can approve or reject.'):!textOk?it('La modifica libera non coincide con la bozza o con la fonte. Rifiuta la versione o modifica il testo.','This edit differs from both the suggestion and the excerpt. Reject the revision or edit it.') : '';
 return '<div class="breadcrumb">'+b('edit',it('← Modifica bozza','← Edit draft'),'subtle')+b('queue',it('Coda ticket','Ticket queue'),'secondary trayBtn')+'</div>'+titleCase(t)+
 '<div class="ticket-grid">'+originalMessage(t)+evidence(t)+
 '<section class="reply-column"><div class="reply-header"><h2>'+it('Approvazione umana','Human approval')+'</h2><small>v'+t.revision+'</small></div>'+
 '<p class="source-meta">'+it('Destinatario: ','Recipient: ')+mail(t)+'</p><p class="readout" lang="'+t.language+'">'+esc(t.fixed.text)+'</p>'+
 '<form class="decisionBlock" data-form="review">'+(denial?'<p class="notice warning">'+denial+'</p>':'')+
 (role==='lead'?'<p class="hint">'+(textOk?it('Per approvare, conferma i controlli e motiva la decisione. Per rifiutare basta la motivazione.','To approve, confirm the checks and explain your decision. Rejection needs only a reason.'):it('Correggi il testo o rifiuta la versione.','Correct the text or reject the revision.'))+'</p>'+field('reason',it('Motivo della decisione','Decision reason'),'area',380,'minlength="2" required')+(textOk?'<label class="readCheck"><input type="checkbox" name="verified">'+it('Ho controllato destinatario, testo e fonte.','I checked the recipient, text and source.')+'</label>':'')+
 '<div class="action-row"><div><button class="secondary danger" name="vote" value="reject">'+it('Rifiuta','Reject')+'</button>'+(textOk?'<button name="vote" value="approve" class="primary">'+it('Approva bozza','Approve draft')+'</button>':'')+'</div></div>'
 :b('role',it('Passa al supervisore demo','Switch to demo supervisor'),'secondary'))+'<p class="formFeedback" role="alert"></p><p class="hint">'+it('Approvare non invia la risposta. La simulazione è un’azione separata.','Approval does not send anything. Simulation is a separate action.')+'</p></form></section>'+notePanel(t)+'</div>'
}
function create(){
 return heading(it('Nuovo ticket','New ticket'),it('Scrivi una richiesta di fantasia. Non inserire dati reali.','Write a fictional request. Do not enter real information.'))+
 '<form class="form-area" data-form="new" autocomplete="off">'+field('subject',it('Oggetto','Subject'),'text',115,'required minlength="3"')+
 '<div class="field"><label for="originalLang">'+it('Lingua del messaggio','Original language')+'</label><select name="lang" id="originalLang">'+options([['it','Italiano'],['en','English']],lang)+'</select></div>'+field('text',it('Messaggio','Message'),'area',600,'required minlength="4"')+
 '<p class="hint">'+it('Prova «Quanto costa la spedizione standard?». I casi nuovi usano regole locali adattate al browser.','Try “How much does standard shipping cost?”. New cases use rules adapted for the browser.')+'</p><p class="formFeedback" role="alert"></p><div class="form-actions"><button class="primary">'+it('Crea ticket','Create ticket')+'</button>'+b('page:tickets',it('Annulla','Cancel'),'secondary')+'</div></form>'
}
function kb(){
 return heading(it('Conoscenze','Knowledge'),it('Articoli di esempio · Testi fittizi','Sample articles · Fictional policies'))+
 '<div class="source-list">'+Object.entries(catalogue).map(([id,a])=>b('article:'+id,'<span><strong>'+dual(a[1])+'</strong><small>'+category(id)+' · v'+a[3]+' § '+a[4]+'</small></span><span aria-hidden="true">→</span>','app-link-row')).join('')+'</div>'
}
function detailsKB(k,l=lang){
 const a=catalogue[k];
 return '<small>'+esc(category(k))+' · v'+a[3]+' § '+a[4]+'</small><p lang="'+l+'">'+a[2][+(l==='en')]+'</p><p class="hint">'+it('Articolo sintetico. Valido unicamente nel negozio di esempio.','Synthetic article. Applies to this fictional store only.')+'</p>'
}
function analytics(){
 const array=[10,14,9,13,16,8,7,9,14,15,12,16,8,12,8,11,15,17,14,12,9,15,17,13,14,22,18,16,19,7].slice(-span);
 array[array.length-1]=items.length;
 const nums=array.reduce((s,n)=>s+n,0),series=array.map((n,i)=>[new Date(Date.UTC(2026,9,14-array.length+1+i)).toLocaleDateString(lang==='it'?'it-IT':'en-GB',{day:'2-digit',month:'2-digit',timeZone:'UTC'}),n]);
 const all=items.flatMap(t=>t.events),metric=e=>all.filter(x=>x[0]===e).length;
 return heading(it('Analisi delle attività','Activity analytics'),it('Sessione corrente · Dati sintetici','Current session · Synthetic data'))+
 stats()+'<div class="section-head"><h2>'+it('Ticket ricevuti','Incoming tickets')+'</h2><select aria-label="'+it('Periodo','Time range')+'" data-field="span">'+options([7,14,30].map(x=>[x,x+it(' giorni',' days')]),span)+'</select></div>'+
 '<p class="hint">'+nums+it(' richieste · Serie dimostrativa fino al 14 ottobre.',' requests · Example series up to 14 October.')+'</p><div class="chart" role="group" tabindex="0" aria-label="'+it('Volumi giornalieri','Daily volumes')+'">'+series.map(([date,n])=>'<div class="bar-col"><b>'+n+'</b><i class="bar h'+Math.round(n*100/Math.max(...array))+'"></i><time>'+date+'</time></div>').join('')+'</div>'+
 '<div class="section-head"><h2>'+it('Cronologia delle decisioni','Decision history')+'</h2></div>'+[[it('Prese in carico','Supervisor takeovers'),'checked'],[it('Risoluzioni senza invio','Resolved without delivery'),'resolved'],[it('Approvazioni registrate','Approvals recorded'),'approved'],[it('Bozze rifiutate','Drafts rejected'),'correct'],[it('Invii simulati','Simulated deliveries'),'sent'],[it('Approvazioni invalidate','Invalidated approvals'),'stale']].map(([label,key])=>'<div class="setting"><strong>'+label+'</strong><span class="value">'+metric(key)+'</span></div>').join('')+
 '<p class="hint">'+it('I conteggi includono lo scenario iniziale. Tutti gli invii sono simulati.','Counts include the sample history. All deliveries are simulated.')+'</p>'
}
function settings(){
 return heading(it('Impostazioni','Settings'))+'<div class="settings">'+[
 [it('Lingua interfaccia','Interface language'),it('I messaggi mantengono la lingua originale.','Messages stay in their original language.'),language()],
 [it('Ruolo dimostrativo','Demo role'),it('Cambio di ruolo fittizio, senza identità autenticata.','Fictional role switch without identity verification.'),b('role',role==='lead'?it('Passa a operatore','Switch to operator'):it('Passa a supervisore','Switch to supervisor'))],
 [it('Sessione locale','Local session'),it('Lo stato si cancella al ripristino, al ricaricamento o all’uscita. Nessun dato rimane sul server.','Reset, reload or sign out to erase this session. No data is sent to a server.'),b('reset',it('Ripristina','Reset'))],
 [it('Come funziona','About this demo'),it('Regole locali, fonti sintetiche, decisione della persona. Mancano i servizi e le autorizzazioni della versione installata.','Local rules, sample sources and human decision. The installed services and permissions are absent.'),link('help',it('Leggi i limiti','View limits'))]
 ].map(([h,p,action])=>'<section class="setting"><div><h2>'+h+'</h2><p>'+p+'</p></div><div class="value">'+action+'</div></section>').join('')+'</div>'
}

let focusReturn, priorPage='tickets';
function notify(text){
 clearTimeout(localeTimer);toast.textContent=text;localeTimer=setTimeout(()=>toast.textContent='',3600)
}
function topTools(){return '<div class="top-tools">'+band()+language()+b('reset',it('Ripristina','Reset'),'lang')+'</div>'}
function menuDialog(){return '<div class="navMenu">'+nav()+identity()+topTools()+b('logout',it('Esci dalla demo','Exit demo'),'exit')+'</div>'}
function display(focus=true){
 if(dlg.open)dlg.close();
 document.documentElement.lang=lang;
 const t=getCase();
 const screen=page==='entry'?pageIntro():page==='overview'?overview():page==='tickets'||page==='review'?inbox():page==='case'?ticketView(t):page==='approval'?decision(t):page==='new'?create():page==='metrics'?analytics():page==='kb'?kb():settings();
 const context=page==='case'||page==='approval'?it('Ticket','Tickets')+' / <strong>#'+t.id+'</strong>':'<strong>'+nameOf(page)+'</strong>';
 root.innerHTML=page==='entry'?'<main tabindex="-1" id="work">'+screen+'</main>':'<div class="layout"><aside class="sidebar">'+logo()+nav()+identity()+b('logout',it('Esci','Sign out'),'exit')+'</aside><div class="workspace">'+
 '<header class="mobile-bar"><button type="button" class="menu-btn" data-action="menu" aria-haspopup="dialog"><span class="menu-bars" aria-hidden="true"></span>Menu</button>'+logo()+band()+'</header>'+
 '<header class="topbar"><div class="crumb">'+context+'</div>'+topTools()+'</header>'+
 '<main tabindex="-1" id="work" class="main">'+screen+'</main></div></div>';
 document.title=(page==='approval'?it('Revisione','Review'):nameOf(page))+' · Customer Support Agent';
 if(page==='case'&&t.draft&&!['approved','sent'].includes(t.status))draftTrace(t);
 if(focus){(root.querySelector('h1')||root.querySelector('main'))?.focus({preventScroll:true});window.scrollTo(0,0)}
}
function openPage(target){
 if(!sections.includes(target)&&!['case','approval','new','entry'].includes(target))return;
 if(['tickets','review'].includes(target)){q='';phase='any';pageN=1;sortBy='action'}
 page=target;display()
}
function rerender(action){
 const y=scrollY;display(false);
 if(action)root.querySelector('[data-action="'+action+'"]')?.focus({preventScroll:true});
 window.scrollTo(0,y)
}
function openCase(id){
 if(!items.some(x=>x.id===id))return;
 if(page!=='case'&&page!=='approval')priorPage=page==='review'?'review':'tickets';
 current=id;page='case';display()
}
function drawerRows(){
 const list=workOrder(items).filter(t=>(t.id+' '+t.name+' '+dual(t.subject)).toLowerCase().includes(drawerText.toLowerCase().trim()));
 return list.map(t=>b('ticket:'+t.id,'<strong>'+title(t)+'</strong><small>#'+t.id+' · '+esc(t.name)+' · '+statusNames()[t.status]+'</small>','queue-row '+(t.id===current?'current':''),t.id===current?'aria-current="page"':'')).join('')||'<p class="empty">'+it('Nessuna corrispondenza','No matches')+'</p>'
}
function popup(kind,key){
 const t=getCase();
 let name='',body='',close=it('Chiudi','Close');
 if(kind==='queue'){
  name=it('Coda ticket','Ticket queue');drawerText='';
  body='<div class="filtersInside"><input aria-label="'+it('Cerca in coda','Find in queue')+'" data-field="inQueue" type="search" maxlength="120" placeholder="'+it('Cerca nella coda','Search queue')+'"></div><div id="queueRows">'+drawerRows()+'</div><div class="dialogFoot">'+link('page:tickets',it('Tutti i ticket','All tickets'))+'</div>';
 }else if(kind==='menu'){
  name='Menu';body=menuDialog();
 }else if(kind==='article'){
  if(!Object.hasOwn(catalogue,key))return;
  name=dual(catalogue[key][1]);body=detailsKB(key,page==='case'||page==='approval'?t.language:lang);
 }else if(kind==='send'&&role==='lead'&&isApproved(t)){
  name=it('Confermi la simulazione?','Confirm simulation?');body='<p>'+it('Per ','To ')+mail(t)+' · v'+t.revision+'</p><p class="readout">'+esc(t.draft)+'</p><p>'+it('La ricevuta resterà nella demo. Nessun messaggio lascerà la pagina.','The receipt will stay in this demo. Nothing leaves the page.')+'</p><div class="form-actions">'+b('dismiss',it('Annulla','Cancel'))+b('confirmSend',it('Conferma simulazione','Confirm simulation'),'primary')+'</div>'
 }else if(kind==='reset'||kind==='logout'){
  name=it('Cancellare le modifiche locali?','Discard local changes?');
  body='<p>'+it('Ripristinerai i dati dimostrativi iniziali.','This restores all sample data.')+'</p><div class="form-actions">'+b('dismiss',it('Annulla','Cancel'))+b(kind==='reset'?'resetOk':'logoutOk',it('Conferma','Confirm'),'primary')+'</div>'
 }else if(kind==='help'){
  name=it('Come funziona la demo','How this demo works');
  body='<p>'+it('Apri il primo ticket, confronta la fonte con la bozza, poi rivedi e motiva una decisione. L’invio è sempre un secondo passaggio simulato.','Open the first ticket, compare its source to the draft, then review and explain your decision. Delivery is always a separate simulation.')+'</p><p>'+it('Le richieste di esempio provengono da casi sintetici classificati in anticipo con il provider deterministico locale. Le nuove richieste usano regole adattate in JavaScript. Ricerca e testi sono illustrativi e possono sbagliare.','Sample requests were classified in advance by the local deterministic provider. New inputs run adapted JavaScript rules. Lookup and drafts are illustrative and can be wrong.')+'</p><p>'+it('Bozze e ruoli risiedono solo nella memoria di questa scheda. Nessuna casella, API, modello o servizio di autenticazione è collegato.','Drafts and roles live only in this tab. No mailbox, API, model or authentication service is connected.')+'</p>';
 }else return;
 if(dlg.open)dlg.close();
 focusReturn=document.activeElement;
 dlg.className='app dialogBox '+(kind==='queue'?'drawer':kind==='menu'?'menuSheet':'plainDialog');
 dlg.innerHTML='<div class="modalBody"><div class="drawer-heading"><h2 id="modal-heading">'+name+'</h2>'+b('dismiss','×','close','aria-label="'+close+'"')+'</div><div class="dialog-body">'+body+'</div></div>';
 dlg.showModal();
}
function invalidate(t){
 if(t.delivered)return;
 if(t.approval){t.fixed.invalidated=true;t.status='stale';log(t,'stale')}
 if(!t.approval&&['review','correct'].includes(t.status))t.status='ready';
 t.approval=null;t.reason='';t.checked=false
}
function draftTrace(t){
 let msg=$('.formFeedback'),el=$('[data-form="draft"]');
 if(!el)return;
 let raw=t.draft;
 const unsupported=raw!==original(t)&&raw!==excerpt(t);
 msg.textContent=!raw.trim()?it('Scrivi la risposta prima di salvarla.','Enter a reply before saving.'):unsupported?it('Modifica libera. Si può salvare e rifiutare, ma l’approvazione senza riscontro resta bloccata.','Free edit. You may save or reject it, but approval stays blocked without evidence.'):it('Testo verificabile con la fonte.','Text matches the source or its suggested reply.');
 el.querySelector('button.primary').disabled=!raw.trim();
 el.querySelector('button.primary').textContent=t.status==='review'&&anchored(t)?it('Rivedi risposta','Review reply'):it('Salva per revisione','Save for review')
}
function changeText(t,val){
 if(!verified(t)||t.status==='sent'||t.draft===val)return;
 invalidate(t);t.draft=val
}
function switchRole(){role=role==='lead'?'operator':'lead';display(false);notify(role==='lead'?it('Ora sei supervisore nella demo.','Acting as demo supervisor.'):it('Ora sei operatore nella demo.','Acting as demo operator.'))}
function reset(home){restart();dlg.replaceChildren();page=home;priorPage='tickets';display();notify(it('Esempi ripristinati','Examples restored'))}
function restoreCase(t,val){if(verified(t)&&t.status!=='sent'){changeText(t,val);rerender('restore');$('#reply')?.focus()}}
function dispatch(action){
 const [id,key]=action.split(':'),t=getCase();
 switch(id){
 case 'menu':case 'queue':case 'article':case 'reset':case 'help':case 'send':case 'logout':popup(id,key);return;
 case 'dismiss':dlg.close();return;
 case 'language':lang=it('en','it');rerender('language');notify(it('Lingua italiana','English interface'));return;
 case 'page':openPage(key);break;
 case 'ticket':openCase(+key);break;
 case 'stat':openPage(key==='review'?'review':'tickets');if(key!=='review'){phase=key==='tickets'?'active':key;display()}break;
 case 'back':page=priorPage;display();break;
 case 'clear':case 'prev':case 'next':
  if(id==='clear'){q='';phase='any';sortBy='action';pageN=1}else pageN=Math.max(1,pageN+(id==='prev'?-1:1));
  display(false);$('.search')?.focus();break;
 case 'resolve':
  if(t.status==='checked'&&role==='lead'&&!verified(t)){t.status='resolved';log(t,'resolved');display()}
  break;
 case 'role':switchRole();break;
 case 'resetOk':reset('overview');break;
 case 'logoutOk':reset('entry');break;
 case 'edit':
  if(t.delivered)break;
  if(t.approval)invalidate(t);
  page='case';display();$('#reply')?.focus();break;
 case 'run':if(!t.info){analyze(t);display();notify(it('Analisi locale completata','Local analysis complete'))}break;

 case 'sourceText':restoreCase(t,excerpt(t));break;
 case 'recheck':if(!t.approval&&!t.delivered&&verified(t)){analyze(t);display();notify(it('Analisi aggiornata: verifica la nuova bozza.','Analysis refreshed. Check the new draft.'))}break;
 case 'restore':restoreCase(t,original(t));break;
 case 'excerpt':restoreCase(t,excerpt(t));break;
 case 'confirmSend':
  if(dlg.open&&isApproved(t)&&role==='lead'){
   t.status='sent';t.delivered=true;log(t,'sent');dlg.close();display();notify(it('Invio simulato. Nessuna comunicazione reale.','Delivery simulated. Nothing was sent.'))
  }break;
 }
}
function warn(form,txt){let el=form.querySelector('.formFeedback');if(el)el.textContent=txt;else notify(txt)}
document.addEventListener('submit',e=>{
 e.preventDefault();
 const form=e.target,field=k=>String(new FormData(form).get(k)||'').trim(),t=getCase();
 switch(form.dataset.form){
 case 'new':{
  if(items.length>=27)return warn(form,it('Limite della sessione raggiunto. Ripristina la demo.','Session limit reached. Reset the demo.'));
  let subj=field('subject'),body=field('text'),lc=field('lang');
  if(!['it','en'].includes(lc)||subj.length<3||body.length<4||subj.length>115||body.length>600)return warn(form,it('Verifica oggetto e messaggio.','Check the subject and message.'));
  if(/@|(?:\d[\s-]*){8,}|https?:|www[.]|(?:password|token|segreto|secret)\s*[:=]/iu.test(subj+' '+body))return warn(form,it('Elimina contatti, link, codici e dati personali. Usa solo esempi.','Remove contacts, links, codes and personal data. Use fictional examples only.'));
  let n=makeCase(items[0].id+1,'Leo Demo',[subj,subj],{it:body,en:body},'10:30',lc);
  items.unshift(n);current=n.id;priorPage='tickets';page='case';display();break
 }
 case 'draft':
  if(t.delivered||!verified(t)||t.approval)return;
  if(field('screening')==='refer'){
   t.referred=true;t.version++;t.fixed=null;t.approval=null;t.draft='';t.status='supervisor';
   log(t,'supervisor',it('Richiesto durante il triage umano','Requested during human triage'));display();return;
  }
  if(field('screening')!=='checked')return;
  changeText(t,form.elements.reply.value);
  if(!t.draft.trim()||t.draft.length>4000)return warn(form,it('Controlla la bozza.','Check the draft.'));
  if(t.status!=='review'||!anchored(t))revise(t);
  page='approval';display();break;
 case 'manual':
  if(role==='lead'&&!verified(t)&&t.info&&!['checked','resolved'].includes(t.status)&&field('reason').length>=2){
   t.status='checked';log(t,'checked',field('reason'));display();
  }break;
 case 'note':
  if(field('note')&&field('note').length<=600&&t.notes.length<15){
    t.notes.push(field('note'));log(t,'note');let scroll=window.scrollY;display(false);$('.detail-extras details').open=true;window.scrollTo(0,scroll);$('#internal').focus({preventScroll:true});
    notify(it('Nota interna salvata','Internal note saved'))
  }else notify(it('Controlla la nota o ripristina la demo.','Check your note or reset the demo.')); break;
 case 'review':{
  if(!anchored(t)||t.status!=='review'||role!=='lead'||t.fixed.decision)return;
  let yes=e.submitter?.value==='approve',why=field('reason');
  if(!['approve','reject'].includes(e.submitter?.value))return;
  if(why.length<2||why.length>380)return warn(form,it('Specifica il motivo.','Please give a reason.'));
  if(yes&&(!form.elements.verified?.checked||![original(t),excerpt(t)].includes(t.fixed.text)))return warn(form,it('Verifica fonte, destinatario e testo prima di approvare.','Check recipient, source and text first.'));
  if(yes){t.fixed.decision='approved';t.approval={snapshot:t.fixed,reason:why};t.status='approved'}
  else{t.fixed.decision='correct';t.approval=null;t.status='correct'}
  t.fixed.why=why;log(t,t.status,why);page='case';display();notify(yes?it('Approvazione registrata. Nessun invio.','Approval recorded. Nothing sent.'):it('Bozza respinta. Invio bloccato.','Draft rejected. Delivery blocked.'));break
 }
 }
});
document.addEventListener('input',e=>{
 let t=getCase(),el=e.target,value=el.value;
 if(el.dataset.field==='find'){q=value;pageN=1;$('#rows').innerHTML=listBody()}
 if(el.dataset.field==='reply'){changeText(t,value);draftTrace(t);let el2=$('.ticket-title .title-row .status');if(el2)el2.outerHTML=state(t)}
 if(el.dataset.field==='inQueue'){drawerText=value;$('#queueRows').innerHTML=drawerRows()}
});
document.addEventListener('change',e=>{
 const field=e.target.dataset.field,val=e.target.value;
 if(field==='span'){span=Number(val);rerender()}
 if(field==='status'||field==='sort'){
  if(field==='status')phase=val;else sortBy=val;
  pageN=1;$('#rows').innerHTML=listBody()
 }
});
document.addEventListener('click',event=>{
 const btn=event.target.closest('button[data-action]');
 if(btn&&!btn.disabled)dispatch(btn.dataset.action);
 if(event.target===dlg){
  const area=dlg.getBoundingClientRect();
  if(event.clientX<area.left||event.clientX>area.right||event.clientY<area.top||event.clientY>area.bottom)dlg.close()
 }
});
dlg.addEventListener('close',()=>{if(focusReturn?.isConnected)focusReturn.focus({preventScroll:true})});
document.addEventListener('keydown',e=>{if(e.key==='Escape'&&dlg.open){e.preventDefault();dlg.close()}});
window.addEventListener('pagehide',()=>{if(dlg.open)dlg.close();restart();dlg.replaceChildren();toast.textContent='';root.replaceChildren();page='entry'});
window.addEventListener('pageshow',e=>{if(e.persisted)display()});
restart();
display(false);
})();

