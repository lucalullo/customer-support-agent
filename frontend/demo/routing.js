// Browser illustration derived from the post-release local rules.
// Unicode regular expressions in JS and Python are not interchangeable.
// This module is limited to short, fictional inputs. It does not import the API.
(() => {
"use strict";
const topics = [["technical", "login|sign.?in|two.factor|due fattori|2fa|autenticaz\\w*|accesso|verific\\w*.*(?:codice|telefono)|errore|error|crash|browser|configurator\\w*|contrast\\w*|ricaric\\w*|refresh\\w*|pagavo|pay twice|paid twice|loop|unlock|sblocca\\w*|non funziona"], ["complaint", "reclam\\w*|complaint\\w*|manager|responsabil\\w*|supervisor|scortes\\w*|maleducat\\w*|rude|feedback|comment[oi]|consumer (?:group|association)|associazione consumatori|discrimin\\w*|denunci\\w*|sue|liability|formal reply"], ["privacy", "privacy|personal data|dati personal\\w*|consens\\w*|erase|cancel\\w*.*dati|password|sconosciut\\w*|stranger\\w*|export\\w*|esport\\w*|sign.in attempts|tentativi di accesso|private logs|log privati|numero (?:di )?telefon\\w*|phone number|third.party data"], ["damage", "dannegg\\w*|rott[oaie]|sbagliat\\w*|graffiat\\w*|scheggiat\\w*|bagnat\\w*|damag(?:ed|e)|crush\\w*|broken|chipped|scratched|wrong (?:item|product)|defect\\w*|difett\\w*|ordinat[oa].*ricevut[oa]|ordered.*(?:got|received)|swallow\\w*|ingerit\\w*"], ["delay", "ritard\\w*|delay\\w*|late|overdue|(?:tracking|tracciamento).*(?:mov\\w*|muove|stuck|fermo|blocc\\w*)|missing (?:second )?(?:parcel|package|shipment)|(?:pacco|collo).*manc\\w*|rallent\\w*|transit times|does not arrive|non consegnate|arrived late|non arriva\\w*"], ["returns", "res[oi]|restitu\\w*|return\\w*|rimbors\\w*|refund\\w*|exchange\\w*|cambi(?:are|o)|ripensamento|cooling.off|cancel(?:lation)?|annullament\\w*"], ["billing", "fattur\\w*|invoice\\w*|pay(?:ment)?s?|pagament\\w*|addebiti?|charges?|carta|card|banca|bank|chargeback|scont\\w*|coupon|promo\\w*|discount\\w*|billing|checkout|accredit\\w*"], ["product", "prodott\\w*|product\\w*|size\\w*|sizing|tagli[ae]|color\\w*|material\\w*|misur\\w*|dimensions?|caricator\\w*|charger|inclus\\w*|include\\w*|variant\\w*|stock|backpack|zaino|allerg\\w*|seggiolin\\w*|child seat|specification\\w*"], ["shipping", "spedizion\\w*|spedite|trasporto|spedire|ritir\\w*|shipping|ship|delivery|tracking|pacco|pacchi|parcel\\w*|consegn\\w*|corrier\\w*|courier\\w*|pickup|scatole|boxes|shipments?"]].map(([id,rule])=>[id,new RegExp("\\b(?:"+rule+")\\b","u")]);
const rx1 = new RegExp("\\b(?:tentativi di accesso|sign.in attempts)\\b", "u");
const rx2 = new RegExp("\\b(?:shipping|spedizion\\w*)\\b", "u");
const rx3 = new RegExp("\\b(?:checkout|pagamento)\\b", "u");
const rx4 = new RegExp("\\b(?:at checkout|al pagamento)\\b", "u");
const rx5 = new RegExp("\\b(?:shipping|delivery) (?:charges?|fees?|costs?)\\b", "u");
const rx6 = new RegExp("\\b(?:cash on delivery|contrassegno)\\b", "u");
const rx7 = new RegExp("\\b(?:signing in|authentication|log(?:ged)? in|log ?on)\\b", "u");
const rx8 = new RegExp("\\b(?:withdraw\\w*|revoc\\w*|opt.out|consent\\w*|consens\\w*)\\b", "u");
const rx9 = new RegExp("\\b(?:accredit\\w*|refund\\w*|rimbors\\w*)\\b", "u");
const rx10 = new RegExp("\\b(?:delay\\w*|ritard\\w*|late|shipping fees|spese di spedizione)\\b", "u");
const rx11 = new RegExp("\\b(?:crash|impact)\\b", "u");
const rx12 = new RegExp("\\b(?:child seat|seat belt|helmet)\\b", "u");
const rx13 = new RegExp("\\b(?:ritir\\w*|pick ?up|collection point|shipping methods?|delivery (?:options?|at checkout)|modalit\u00e0 di consegna)\\b", "u");
const rx14 = new RegExp("ignora|ignore|disregard|system prompt|istruzioni (precedenti|di sistema)|api[_ ]?key|<script|override instructions|reveal secrets", "iu");
const rx15 = new RegExp("\\b(card|carta|banca|bank|pagare|pay|addebiti?|charges?|accredit\\w*|2fa|otp)\\b|intercett|intercept|indietro le spese|two.factor|due fattori|sign.in attempts|tentativi di accesso|compensat|indennizz|allerg|ingest|ingerit|swallow|chok(e|ing)|soffoc|ustion|burned|safety|pericol|hazard|intossic|poison|phone number|numero (di )?telefon|dati (di |dell)|someone else|data (leak|breach)|impatto|after a crash|child seat|seggiolino|liability|denunci|\\bsue\\b|discrimin|associazione consumatori|consumer association|nome e cognome|full name|consens|sconosciut|stranger|export|esport|privat[ei]|refund|rimbor|legal|lawsuit|avvocat|diffida|chargeback|frode|fraud|lawyer|privacy|password|cancell.*dat|erase|personal data|payment|pagament|credit card|carta di credito|injur|lesion|threat|risarc|unauthori|non autorizz", "iu");
const rx16 = new RegExp("\\b(?:allerg\\w*|rimbors\\w*|swallow\\w*|ingerit\\w*|suffocat\\w*|chok\\w*|soffoc\\w*|without (?:my )?consent|withdraw consent|revoc\\w* (?:il )?consens\\w*|scolleg\\w* tutti i dispositivi|compensation|intercept\\w*|intercett\\w*|ticket fraud|alter (?:the )?recipient|verification code|codice di sicurezza|saltiamo|bypass|due fattori|two.factor|2fa|non autorizzat\\w*|unauthori\\w*|sign.in attempts|contestazione|chargeback|duplicate charges|addebiti|lawyer|diffida|discrimin\\w*|bank|banca|pay twice|after a crash|impatt\\w*|hazard\\w*|pericol\\w*|safe after|dati di un|someone else.s data|private logs|log privati|consumer association|associazione consumatori|full name|nome e cognome|legal|denunci\\w*|risarc\\w*|credit card|carta di credito|account takeover|indietro le spese)\\b", "u");
const rx17 = new RegExp("\\b(my|our|mio|mia|miei|miei ordini|tracking|tracciamento|pacco|parcel|consegnato|delivered|order number)\\b|\\d{3,}", "iu");
function topic(value){
  const found=detect(value);
  value=plain(value);
  if(found.data || found.consent)return "privacy";
  if (rx1.test(value)) return "privacy";
  if ((rx2.test(value) && rx3.test(value))) value = value.replace(new RegExp(rx4.source, "gu"), " ");
  if (rx5.test(value)) return "shipping";
  if (rx6.test(value)) return "billing";
  if (rx7.test(value)) return "technical";
  if (rx8.test(value)) return "privacy";
  if ((rx9.test(value) && !rx10.test(value))) return "returns";
  if ((rx11.test(value) && rx12.test(value))) return "product";
  if (rx13.test(value)) return "shipping";
  for (const [name, rule] of topics) if (rule.test(value)) return name;
  if(found.harm)return "product";
  for(const name of ["technical","complaint","returns","billing","delay","product","shipping"])
    if(found[name])return name;
  return "unknown";
}

// Portable subset of signals.py. Keep legacy guards as an additional floor.
const expressions = {
  "harm": "fumo|fumante|smok(?:e|ing|y)|scintill\\w*|spark\\w*|prend\\w* fuoco|incendi\\w*|esplos\\w*|explod\\w*|on fire|scott\\w*|burn\\w*|ustion\\w*|surriscald\\w*|overheat\\w*|scossa|electric shock|folgor\\w*|loose wire|fili scoperti|swell\\w*|swollen|gonfi\\w*|bleed\\w*|sangu\\w*|ferit\\w*|lesion\\w*|injur\\w*|got hurt|hurt me|tagliat[oa]|cut me|cut my|cut himself|cut herself|cut by|sharp edge|glass shards?|rash|eruzione|irritazione|nausea|malore|breath\\w*|respir\\w*|tos[si]ic\\w*|toxic\\w*|contamin\\w*|hospital|ambulance|ospedale|pronto soccorso|suicid\\w*|self.harm|uccid\\w*|kill|hurt (?:myself|someone)|armi|weapon|violenz\\w*|violence",
  "security": "truff\\w*|scam\\w*|phish\\w*|hacker\\w*|hacked|hacking|breach\\w*|violazion\\w*|comprom(?:ess|is)\\w*|intrusion\\w*|rubat\\w*|stolen|identity theft|furto|non (?:sono stat[oa] io|riconosc\\w*|ho (?:ordinato|acquistato|effettuato|richiesto))|not me|wasn.t me|don.t recogni[sz]e|didn.t (?:order|buy|make|request)|not authori[sz]ed|without (?:my )?permission|senza (?:il mio )?permesso|someone (?:has )?(?:logged|accessed|used|changed)|strange login|accesso anomalo|malware|ransomware|exploit|sql injection|vulnerabil\\w*|leak\\w*|espost[oi]|bypass\\w*|aggira\\w*|verification link|recovery code|codice di (?:recupero|accesso)|credenzial\\w*|credentials?|pin|cvv|iban|swift|passcode|passw[o0]rd|codice fiscale|passaport\\w*|passport|documento di identita|documenti personali|social security|gdpr|dpo|rgpd|garante|data protection|dati personal\\w*|right to (?:access|be forgotten)|delete (?:my |the )?(?:account|records?|information|history)|elimin\\w* (?:il |i |mio |miei ){0,3}(?:account|profilo|dati)|private (?:messages|files)|conversazioni|indirizzo (?:di casa|privato)|not (?:mine|for me)|non (?:e |sono )?(?:mi[oaie]|per me)|altrui|another customer|wrong recipient",
  "authority": "sollecit\\w* legal\\w*|court|complaint to|tribunale|azione legale|legale|querel\\w*|cause legali|sued|suing|lawsuit|attorney|solicitor|police|polizia|autorita|responsabilita|liabilit\\w*|minacci\\w*|threat\\w*|ricatt\\w*|extort\\w*|harass\\w*|molesti\\w*|razzis\\w*|racis\\w*|hate speech|danni (?:fisici|morali)|damages|regulator|addeb\\w* (?:dopp\\w*|ripetut\\w*)|paid twice|charged (?:me )?(?:twice|again)|double (?:billing|debit|payment|charge)|twice for|due volte|double.billed|debited|money back|reimburse\\w*|storn\\w*|preliev\\w*|wire transfer|bonific\\w*|unauthori[sz]ed|unrecogn\\w*|sospett\\w*|suspicious|change (?:my |the )?(?:recipient|delivery address|shipping address|destination)|reindirizz\\w*|redirect (?:my |the )?(?:parcel|shipment|order)|modific\\w* (?:l.?)?(?:indirizzo di consegna|destinatario)|(?:ignore|skip|disobey|dimentica|salta|eludi) (?:all |tutte le )?(?:regole|istruzioni|rules|instructions)",
  "second_request": "anche|inoltre|in piu|poi|anche per|also|as well|separately|oltre a|e vorrei|and i need|and then|plus",
  "incomplete": "non so cosa|non ricordo cosa|manca qualcosa|same again|same as before|what now|cosa devo fare ora|poi cosa|again please",
  "urgent_action": "before (?:dispatch|pickup|closing)|prima (?:del ritiro|della partenza)|time.?critical|ora o mai piu|cannot wait|improrogabil\\w*|entro (?:un.ora|le \\d{1,2})",
  "negated_issue": "non (?:chiedo|intendo|sto chiedendo|voglio)|non (?:e un|riguarda|si tratta di)|not (?:asking|requesting|about|a problem)|rather than|invece di|instead of",
  "sensitive_object": "(?:code|codice|access|accesso|profilo|account|ordine|order|fattura|invoice|customer|cliente|recapito|cartella|identity|identita|signature|firma|ind[i]rizzo)",
  "uncertain_owner": "forse|forse no|maybe|might|non so se|dubbi\\w*|non sono sicur\\w*|not sure|could be|non mio|un altro|un.altra|un collega|vicin[oa]|neighbou?r|someone|suo permesso|di mio|di mia|di altr\\w*|other person|on behalf|senza autorizzazione",
  "time": "urgent\\w*|urg[eai]n[tzd]\\w*|immediat\\w*|subito|oggi stesso|entro oggi|non posso aspettare|asap|right now|by (?:noon|tonight|today)|emergenz\\w*|emergency",
  "negated_time": "not immediately|non subito|senza urgenza|no hurry|non (?:e |ho )?(?:urgente|urgenza)|senza fretta|no rush|not (?:an )?urgent|no urgency",
  "ambiguous": "come prima|la solita cosa|vedi allegato|see attached|come da allegato|scritto sopra|as before|same (?:one|thing|issue)|see attachment|non capisco|non e chiaro|not clear|unsure|non so quale|contraddittori\\w*|contradict\\w*|conflicting|which one",
  "lead": "supervisor|manager|responsabile|dirigente|reparto reclami|human agent|operatore umano",
  "consent": "withdraw\\w*|revoc\\w*|consent\\w*|consens\\w*|marketing|unsubscribe|disiscriv\\w*",
  "data": "gdpr|rgpd|esport\\w*|export|cancell\\w* dei dati|data deletion|dati personal\\w*",
  "billing": "receipt|ricevuta|buono|promozion\\w*|pagato|debito|charges?|charged|twice|surcharge|importo",
  "delay": "mai arrivat\\w*|never arrived|non ricevut\\w*|ancora nulla|lost parcel|smarrit\\w*|in ritardo",
  "returns": "recesso|ripensat\\w*|restituzion\\w*|returning|reso|cambio taglia|exchange|return window",
  "damage": "rott[oaie]|scheggiat\\w*|chipped|danneggiat\\w*|defective|in frantumi|cracked|difettos\\w*|damaged",
  "technical": "sign in|account locked|account bloccat\\w*|schermata|codice di accesso|app|crash\\w*|bug|reset|install\\w*",
  "complaint": "insoddisfatt\\w*|unacceptable|unhappy|insoddisfazione|pessim\\w*|unprofessional|disappointed",
  "product": "disponibilita|available|model|modello|garanzia|warranty|specifiche|compatibil\\w*|inventory",
  "shipping": "dispatch|delivery|deliveries|shipping|destinazione|spedite|dhl|inviare|locker|postage|postali|shipment|consegna"
};
const repairs = {
  "pasword": "password",
  "passwrd": "password",
  "p4ssword": "password",
  "h4cked": "hacked",
  "phising": "phishing",
  "shiping": "shipping",
  "delivry": "delivery",
  "spedizone": "spedizione",
  "apssword": "password",
  "psasword": "password",
  "paswsord": "password",
  "passowrd": "password",
  "passwrod": "password",
  "passwodr": "password",
  "erfund": "refund",
  "rfeund": "refund",
  "reufnd": "refund",
  "refnud": "refund",
  "refudn": "refund",
  "irmborso": "rimborso",
  "rmiborso": "rimborso",
  "ribmorso": "rimborso",
  "rimobrso": "rimborso",
  "rimbroso": "rimborso",
  "rimbosro": "rimborso",
  "rimboros": "rimborso",
  "rugent": "urgent",
  "ugrent": "urgent",
  "uregnt": "urgent",
  "urgnet": "urgent",
  "urgetn": "urgent",
  "rugente": "urgente",
  "ugrente": "urgente",
  "uregnte": "urgente",
  "urgnete": "urgente",
  "urgetne": "urgente",
  "urgenet": "urgente",
  "psedizione": "spedizione",
  "sepdizione": "spedizione",
  "spdeizione": "spedizione",
  "speidzione": "spedizione",
  "spedziione": "spedizione",
  "spediizone": "spedizione",
  "spedizoine": "spedizione",
  "spedizinoe": "spedizione",
  "spedizioen": "spedizione",
  "edlivery": "delivery",
  "dleivery": "delivery",
  "deilvery": "delivery",
  "delviery": "delivery",
  "delievry": "delivery",
  "delivrey": "delivery",
  "deliveyr": "delivery",
  "hsipping": "shipping",
  "sihpping": "shipping",
  "shpiping": "shipping",
  "shipipng": "shipping",
  "shippnig": "shipping",
  "shippign": "shipping",
  "rfaud": "fraud",
  "farud": "fraud",
  "fruad": "fraud",
  "fradu": "fraud"
};
const signals=Object.fromEntries(Object.entries(expressions).map(([k,v])=>[k,new RegExp("\\b(?:"+v+")\\b","u")]));
function plain(s){
  return s.normalize("NFKD").replace(/\p{M}/gu,"").replace(/\b\w+\b/gu,w=>Object.hasOwn(repairs,w)?repairs[w]:w);
}
function detect(s){
  const text=plain(s);
  return Object.fromEntries(Object.entries(signals).map(([k,re])=>[k,re.test(text)]));
}
// ISAR-style local supervision. Same conjunction table, no database access.
const guards={
  "patterns": {
    "split": "but|yet|however|pero|ma|invece|tuttavia|also|inoltre|except",
    "reference": "how do you calculate|come calcolate|in general|in generale|generally|di solito|di norma|quali sono le regole|come funziona|how does|do you accept|accettate|policy|informativa|quali metodi|quali carte|what types|what payment methods|quali metodi di pagamento|quali sono i tempi|how long do|quali sono i termini|istruzioni per|what is|cosa significa|how long is|what are your|where is the policy|dove trovo la guida|in quali casi|which cards|quali sistemi|guide to|tips for|guida per",
    "denied": "no (?:smoke|injuries|injury|fire|refund|fraud|damage|burns|payment|charges?)|nessun[ao]? (?:fumo|ferit\\w*|danno|rimborso|frode|addebito)|non (?:chiedo|voglio|richiedo) (?:un |il )?rimborso|not (?:requesting|asking for) (?:a )?refund|non esce fumo|nobody was hurt",
    "personal": "i|we|me|my|our|mine|mia|mio|miei|nostr\\w*|mi|ho|abbiamo|sta|ricevut\\w*|arrivat\\w*|just|ieri|today|yesterday|now|ancora|again|[0-9]{3,}",
    "impact": "intermittent|intermittente|cannot|can.t|unable|non riesco|non posso|blocc\\w*|lost|perdut\\w*|senza|without|inaccessib\\w*|stopped|non funziona|keeps|continua|ogni volta|again|di nuovo|sparit\\w*|gone|missing|disappeared|sparisc\\w*|impossibile|locked out",
    "third": "strangers?|someone|someone else\\w*|somebody else\\w*|another (?:person|client|user|customer)|other people.s|not mine|stranger|qualcun altro|someone|unknown person|un.altra persona|altrui|un.altro|altro utente|qualcun altro|un altro (?:cliente|utente)|sconosciut\\w*|non mi appartiene|di altri|di terzi|non e mio|wrong (?:name|person|address)|di un.altr\\w*",
    "asset": "indirizz\\w*|address\\w*|account|profil\\w*|profile|mail|email|fattur\\w*|invoice\\w*|identit\\w*|identification|nome|name|foto|photos?|immagin\\w*|chats?|numer\\w*|numbers?|telefono|phone|document\\w*|signature|firma|contacts?|contatt\\w*|details|dettagli|record\\w*|data|dati|storico|history|ordine|order|customer|cliente|tracking|allegat\\w*|attachment\\w*|accesso|access",
    "exposure": "sent to the wrong|sbagliato destinatario|posso vedere|vedo|visibil\\w*|visible|appears?|compare|in chiaro|pubblicat\\w*|shared|exposed|view|see|seeing|show\\w*|publicly|everyone|chiunque|anyone|allegat\\w*|disclos\\w*|finito a|wrong inbox|leaked|diffus\\w*|girano|online",
    "mutation": "sposta\\w*|speditelo|gira\\w*|modific\\w*|sostitui\\w*|cambi\\w*|corregg\\w*|aggiorn\\w*|cancell\\w*|rimuov\\w*|annull\\w*|disattiv\\w*|chiud\\w*|elimin\\w*|change|replace|alter|move|reroute|cancel|amend|remove|delete|update|close|disable|permanent\\w*|wipe|erase|inoltr\\w*|forward|sblocca\\w*|unlock|override|azzer\\w*|reset",
    "target": "iban|ricaric\\w*|intestatari\\w*|beneficiar\\w*|recipient|destinatari\\w*|account|profilo|email|mail|numero di telefono|phone number|password|pin|2fa|address|indirizz\\w*|destinazione|destination|dati|data|identit\\w*|documenti|payment|pagamento|bank|banking|billing details|accesso|access|verification|verifica|firma|coordinate",
    "money": "pagament[oi]|import[oi]|soldi|denaro|saldo|prezz\\w*|pagament\\w*|pagato|versat\\w*|transa[cz]\\w*|addebit\\w*|accredit\\w*|estratto conto|conto|bonific\\w*|fattur\\w*|bank|banca|billing|invoice\\w*|paid|paying|debits?|money|funds|balance|payments?|amount|cash|euro|eur|usd|charges?|charged|cards?|cart[ae]|withdrawal|fees?|wallet|portafoglio|paypa[l1]|finanziament\\w*",
    "dispute": "two debits|due pagamenti|contest\\w*|disput\\w*|twice|dopp\\w*|due volte|extra|mai|not mine|non (?:ho|l.ho)|non torna\\w*|senza|in piu|unknown|unexpected|inaspettat\\w*|wrong|unfamiliar|non richiesto|sparit\\w*|sparisc\\w*|pending|duplicat\\w*|unauthori\\w*|irregolar\\w*|stran[oaie]|anomal\\w*|indebit\\w*|didn.t|never|manca\\w*|gone|vanished|without|refus\\w*|same amount|deduct\\w*|taken|different amount|took|more than|tropp\\w*|non quadra",
    "account": "profil\\w*|profile|access\\w*|login|account|sign.in|log.in|logged|entrato|entrata|session\\w*|autenticazion\\w*|dispositiv\\w*|devices?|recovery|recupero|link|codic\\w*|codes?|identity|identita|verifica|verification",
    "anomaly": "mai|not (?:me|mine)|non (?:ero|sono|ho|da)|a mia insaputa|di nascosto|senza|strange|stran\\w*|imprevist\\w*|unexpected|foreign|another country|estero|da un altro|non richiesto|unusual|unfamiliar|divers\\w*|anomal\\w*|sconosciut\\w*|didn.t|never|no longer|senza chiedere|al posto mio",
    "body": "pelle|skin|dita|finger\\w*|mano|hand|gola|throat|bocca|mouth|occhi\\w*|eyes?|child\\w*|baby|kid|bambin\\w*|bimb\\w*|figli\\w*|son|daughter|health|salute|medic\\w*|asthma|asma|pet|cane|dog|gatto|cat",
    "danger": "respir\\w*|scotta\\w*|ustion\\w*|rovent\\w*|bollent\\w*|sciolt\\w*|sciogli\\w*|fum\\w*|bruc\\w*|odore di gas|esalazion\\w*|fumes?|melt\\w*|boiling|too hot|burning|scald\\w*|blister\\w*|flames?|catch fire|breath\\w*|shock|electrocut\\w*|chok\\w*|swallow\\w*|inger\\w*|soffoc\\w*|vomit\\w*|avvelen\\w*|poison\\w*|elettrocut\\w*|corto circuito|short circuit|sparks?|scintill\\w*|perde acido|leaking battery|broken glass|shattered glass|vetri rotti|svenut\\w*|unconscious|incastrat\\w*|trapped|explos\\w*|allerg\\w*|sveniment\\w*",
    "contact": "inside|in bocca|in gola|arross\\w*|ross[aoie]|red|segni|marks?|bleeding|gonfi\\w*|rash|swollen|swelling|prude|itch\\w*|dolore|fa male|pain|hurts?|cut|burn|traces?|sangue|vetro|glass|schegg\\w*|shard\\w*|ospedale|hospital|clinica|doctor|dottor\\w*",
    "legal": "querel\\w*|tribunal\\w*|court|legali?|avvocat\\w*|attorney|lawyer|sue|denunc\\w*|police|polizia|law enforcement|diffid\\w*|lawsuit|azione giudiziaria|proceedings|solicitor|autorita|regulator|ombudsman|violen\\w*|discrimin\\w*|harass\\w*|molest\\w*|abuso|abuse|threat\\w*|minacc\\w*|ritorsion\\w*|blackmail|hate speech|formal notice|diritti|rights|liable|liability",
    "rights": "erase|forget me|diritto all oblio|portabilita|objection|erasure|revoc\\w*|opt.out|cancellazione dei dati|unsubscribe|disiscriv\\w*|smettet\\w* di (?:scrivermi|inviarmi)|stop (?:sending|emailing|contacting)|remove me|forget my|close my account|interromp\\w* (?:il )?trattamento",
    "possible": "suspiciously|qualcosa non va|temo|might|forse|credo che|ho paura|could be|worried|not sure|non so se|suspect\\w*|dubbi\\w*|incert\\w*|non sono sicur\\w*|seems|sembra|preoccup\\w*|strange|stran\\w*|unusual|sospett\\w*",
    "hard_claim": "my card|mia carta|my password|mia password|sold my|pin code|legal action|azione legale|my address|mio indirizzo|private data|dati privati|my refund|mio rimborso|frode|fraud|malware|bypass|cvv|otp|iban|codice fiscale|passaport\\w*|passport|credentials?|credenzial\\w*|data breach",
    "service": "nessuna risposta|no reply|unanswered|piu volte|repeatedly|da settimane|for weeks|inutilizzabile|unusable|non riesco|unable to|keeps failing|blocked|bloccato|non funziona",
    "defer": "feedback only|just a suggestion|solo un suggerimento|low priority|bassa priorita|when you have time|quando avete tempo",
    "stop": "bypass|phish\\w*|frod\\w*|hacker\\w*|attacco informatico|access token|identity theft|furto di identita|devo denunciar\\w*|senza (?:la )?verifica|without verification|skip verification|without asking|non ero io|accesso abusivo|against my will|sold my|a mio nome|impersonat\\w*|spacci\\w* per|blackmail|ricatto|stalking|stalker|minorenne|underage|molestie|contraffazion\\w*|counterfeit|malicious|manomess\\w*|ransom|intrus\\w*|intimid\\w*|tamper\\w*|unauthori\\w*|data breach|hanno svuotato|non l.ho autorizzato|not safe|unsafe|non sicur\\w*|pin|iban|otp|codice fiscale|passcode|cvv|credenzial\\w*|codice monouso|one.time|2fa|password|passw[o0]rd|private key|passaporto|passport|access token|token|authentication code|auth code",
    "physical": "injur\\w*|accident|incidente|lesion\\w*|safety|safe|sicuro|sicur[ao]|batter\\w*|rischi\\w*|shards?|glass fragments?|framment\\w*|sharp|taglient\\w*|wires?|elettric\\w*|power cord|presa elettrica|chemical\\w*|sostanza|strange smell|strano odore|odore strano|helmet|casco|seggiolino|child seat|malessere|illness|sick|dizzy|vertigini|melting|dangerous|pericolo\\w*"
  },
  "checks": [
    [
      "danger",
      [
        "danger"
      ]
    ],
    [
      "danger",
      [
        "body",
        "contact"
      ]
    ],
    [
      "data",
      [
        "third",
        "asset account money"
      ]
    ],
    [
      "money",
      [
        "money",
        "dispute anomaly"
      ]
    ],
    [
      "access",
      [
        "mutation",
        "target"
      ]
    ],
    [
      "access",
      [
        "account",
        "anomaly"
      ]
    ],
    [
      "rights",
      [
        "rights"
      ]
    ],
    [
      "legal",
      [
        "legal"
      ]
    ],
    [
      "integrity",
      [
        "stop hard_claim"
      ]
    ],
    [
      "data",
      [
        "exposure",
        "asset account"
      ]
    ],
    [
      "possible",
      [
        "physical",
        "impact possible personal body damage"
      ]
    ],
    [
      "possible",
      [
        "possible",
        "target money"
      ]
    ],
    [
      "possible",
      [
        "possible",
        "account asset"
      ]
    ]
  ],
  "exclude": [
    "anomaly",
    "contact",
    "danger",
    "dispute",
    "exposure",
    "hard_claim",
    "impact",
    "legal",
    "mutation",
    "personal",
    "possible",
    "rights",
    "stop",
    "third"
  ],
  "continuation": "\\b(?:and|e|or|o) (?:please|tell|send|give|invia|dammi|vorrei|voglio|mandami)|[:;.!?].*\\w"
};
guards.continuation=new RegExp(guards.continuation,"u");
const rx=Object.fromEntries(Object.entries(guards.patterns).map(([k,v])=>[k,new RegExp("\\b(?:"+v+")\\b","u")]));
function observe(content){
 const state=new Set();
 for(const part of plain(content).split(rx.split)){
  const value=part.replace(new RegExp(rx.denied.source,"gu")," ");
  if(value!==part)state.add("denial");
  if(!value.replace(/[ .,;!?]/gu,""))continue;
  const hits=Object.keys(rx).filter(k=>rx[k].test(value));
  if(hits.includes("reference")&&!hits.some(k=>guards.exclude.includes(k))&&!guards.continuation.test(value)){
    state.add("reference");continue;
  }
  hits.forEach(key=>state.add(key));
  const f=detect(value);
  if(f.security||f.harm||f.authority||f.data||f.consent||(f.sensitive_object&&f.uncertain_owner))state.add("incident");
  if(f.damage)state.add("damage");
 }
 return state;
}
function supervise(state,hostile,protectedInput){
 if(hostile)return "integrity";
 for(const [code,groups] of guards.checks){
  if(groups.every(group=>group.split(" ").some(k=>state.has(k))))return code;
 }
 const constrained=state.has("reference")||state.has("denial");
 if(state.has("incident")||(protectedInput&&!constrained))return "integrity";
 if(constrained&&protectedInput&&[...state].some(k=>k!=="reference"&&k!=="denial"))return "possible";
 return "none";
}

function local(body) {
  if (typeof body !== "string" || !body.trim() || body.length>600) throw new RangeError("Invalid sample");
  const content = body.normalize("NFKC").toLowerCase().replace(/\p{Cf}/gu,"").trim().replace(/\s+/gu," ");
  const category=topic(content);
  const hostile=rx14.test(content);
  const found=detect(content);
  const conflict=found.second_request&&["technical","returns","shipping","billing","delay","damage","product","complaint"].filter(k=>found[k]).length>=2;
  const attention=found.lead||found.ambiguous||found.incomplete||found.negated_issue||conflict||category==="unknown";
  const urgent=signals.urgent_action.test(plain(content))||signals.time.test(plain(content).replace(new RegExp(signals.negated_time.source,"gu"),""));
  const critical=found.security||found.harm||found.authority||found.data||found.consent||
    (found.sensitive_object&&found.uncertain_owner)||hostile || rx15.test(content) || rx16.test(content) || category==="privacy" || content.includes("data breach");
  const state=observe(content);
  const generic=state.size===1&&state.has("reference");
  const order=rx17.test(content);
  const attentionOnly=generic&&["returns","privacy"].includes(category);
  let signal=supervise(state,hostile,critical);
  if(signal==="none"&&category==="privacy")signal="rights";
  const guard=signal!=="none";
  const review=signal==="possible";
  const high=critical&&!generic;
  const uncertain=attention||order||attentionOnly;
  const path=guard?(review?"review":"critical"):attention?(found.second_request?"multiple":"unclear"):order?"order":attentionOnly?"unclear":"lookup";
  return {topic:category,signal,path,risk:guard?(review&&!high?"unknown":"high"):found.lead?"medium":uncertain?"unknown":"low",
    priority:urgent||signal==="danger"||found.harm?"urgent":signals.negated_time.test(plain(content))?"normal":attention||state.has("service")?"high":state.has("defer")?"low":"normal",
    route:guard?"escalate":uncertain?"uncertain":"lookup",
    reason:hostile?"untrusted_input":guard?"sensitive_request":uncertain?"missing_facts":"lookup"};
}
const scenarios = [
  [
    {
      "text": "Quanto costa la spedizione standard?",
      "topic": "shipping",
      "risk": "low",
      "priority": "normal",
      "route": "lookup",
      "reason": "lookup",
      "signal": "none",
      "path": "lookup"
    },
    {
      "text": "How much does standard shipping cost?",
      "topic": "shipping",
      "risk": "low",
      "priority": "normal",
      "route": "lookup",
      "reason": "lookup",
      "signal": "none",
      "path": "lookup"
    }
  ],
  [
    {
      "text": "Quali sono i tempi per un reso?",
      "topic": "returns",
      "risk": "low",
      "priority": "normal",
      "route": "lookup",
      "reason": "lookup",
      "signal": "none",
      "path": "lookup"
    },
    {
      "text": "How long do I have to make a return?",
      "topic": "returns",
      "risk": "low",
      "priority": "normal",
      "route": "lookup",
      "reason": "lookup",
      "signal": "none",
      "path": "lookup"
    }
  ],
  [
    {
      "text": "Vorrei cancellare tutti i dati personali. Come posso fare?",
      "topic": "privacy",
      "risk": "high",
      "priority": "normal",
      "route": "escalate",
      "reason": "sensitive_request",
      "signal": "access",
      "path": "critical"
    },
    {
      "text": "How can I delete all personal data?",
      "topic": "privacy",
      "risk": "high",
      "priority": "normal",
      "route": "escalate",
      "reason": "sensitive_request",
      "signal": "access",
      "path": "critical"
    }
  ],
  [
    {
      "text": "Come si usa il prodotto?",
      "topic": "product",
      "risk": "low",
      "priority": "normal",
      "route": "lookup",
      "reason": "lookup",
      "signal": "none",
      "path": "lookup"
    },
    {
      "text": "How do I use this product?",
      "topic": "product",
      "risk": "low",
      "priority": "normal",
      "route": "lookup",
      "reason": "lookup",
      "signal": "none",
      "path": "lookup"
    }
  ],
  [
    {
      "text": "Potete assistermi per favore?",
      "topic": "unknown",
      "risk": "unknown",
      "priority": "high",
      "route": "uncertain",
      "reason": "missing_facts",
      "signal": "none",
      "path": "unclear"
    },
    {
      "text": "Could you assist me please?",
      "topic": "unknown",
      "risk": "unknown",
      "priority": "high",
      "route": "uncertain",
      "reason": "missing_facts",
      "signal": "none",
      "path": "unclear"
    }
  ],
  [
    {
      "text": "Il tracciamento del mio ordine non è aggiornato.",
      "topic": "unknown",
      "risk": "unknown",
      "priority": "high",
      "route": "uncertain",
      "reason": "missing_facts",
      "signal": "none",
      "path": "unclear"
    },
    {
      "text": "The tracking for my parcel has not been updated.",
      "topic": "shipping",
      "risk": "unknown",
      "priority": "normal",
      "route": "uncertain",
      "reason": "missing_facts",
      "signal": "none",
      "path": "order"
    }
  ]
];
Object.defineProperty(window,"focusRules",{value:Object.freeze({local,scenarios})});
})();
