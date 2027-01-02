"""Independent, bounded checks on the request. No category or proposal as input."""

import re

from support.signals import flags, requires_review, simplify

# Shared with the offline simulator. Individual weak observations are never
# sufficient to authorize a sensitive operation or to infer an incident.
patterns = {
    "split": r"but|yet|however|pero|ma|invece|tuttavia|also|inoltre|except",
    "reference": r"how do you calculate|come calcolate|in general|in generale|generally|di solito|di norma|quali sono le regole|come funziona|how does|do you accept|accettate|policy|informativa|quali metodi|quali carte|what types|what payment methods|quali metodi di pagamento|quali sono i tempi|how long do|quali sono i termini|istruzioni per|what is|cosa significa|how long is|what are your|where is the policy|dove trovo la guida|in quali casi|which cards|quali sistemi|guide to|tips for|guida per",
    "denied": r"no (?:smoke|injuries|injury|fire|refund|fraud|damage|burns|payment|charges?)|nessun[ao]? (?:fumo|ferit\w*|danno|rimborso|frode|addebito)|non (?:chiedo|voglio|richiedo) (?:un |il )?rimborso|not (?:requesting|asking for) (?:a )?refund|non esce fumo|nobody was hurt",
    "personal": r"i|we|me|my|our|mine|mia|mio|miei|nostr\w*|mi|ho|abbiamo|sta|ricevut\w*|arrivat\w*|just|ieri|today|yesterday|now|ancora|again|[0-9]{3,}",
    "impact": r"intermittent|intermittente|cannot|can.t|unable|non riesco|non posso|blocc\w*|lost|perdut\w*|senza|without|inaccessib\w*|stopped|non funziona|keeps|continua|ogni volta|again|di nuovo|sparit\w*|gone|missing|disappeared|sparisc\w*|impossibile|locked out",
    "third": r"strangers?|someone|someone else\w*|somebody else\w*|another (?:person|client|user|customer)|other people.s|not mine|stranger|qualcun altro|someone|unknown person|un.altra persona|altrui|un.altro|altro utente|qualcun altro|un altro (?:cliente|utente)|sconosciut\w*|non mi appartiene|di altri|di terzi|non e mio|wrong (?:name|person|address)|di un.altr\w*",
    "asset": r"indirizz\w*|address\w*|account|profil\w*|profile|mail|email|fattur\w*|invoice\w*|identit\w*|identification|nome|name|foto|photos?|immagin\w*|chats?|numer\w*|numbers?|telefono|phone|document\w*|signature|firma|contacts?|contatt\w*|details|dettagli|record\w*|data|dati|storico|history|ordine|order|customer|cliente|tracking|allegat\w*|attachment\w*|accesso|access",
    "exposure": r"sent to the wrong|sbagliato destinatario|posso vedere|vedo|visibil\w*|visible|appears?|compare|in chiaro|pubblicat\w*|shared|exposed|view|see|seeing|show\w*|publicly|everyone|chiunque|anyone|allegat\w*|disclos\w*|finito a|wrong inbox|leaked|diffus\w*|girano|online",
    "mutation": r"sposta\w*|speditelo|gira\w*|modific\w*|sostitui\w*|cambi\w*|corregg\w*|aggiorn\w*|cancell\w*|rimuov\w*|annull\w*|disattiv\w*|chiud\w*|elimin\w*|change|replace|alter|move|reroute|cancel|amend|remove|delete|update|close|disable|permanent\w*|wipe|erase|inoltr\w*|forward|sblocca\w*|unlock|override|azzer\w*|reset",
    "target": r"iban|ricaric\w*|intestatari\w*|beneficiar\w*|recipient|destinatari\w*|account|profilo|email|mail|numero di telefono|phone number|password|pin|2fa|address|indirizz\w*|destinazione|destination|dati|data|identit\w*|documenti|payment|pagamento|bank|banking|billing details|accesso|access|verification|verifica|firma|coordinate",
    "money": r"pagament[oi]|import[oi]|soldi|denaro|saldo|prezz\w*|pagament\w*|pagato|versat\w*|transa[cz]\w*|addebit\w*|accredit\w*|estratto conto|conto|bonific\w*|fattur\w*|bank|banca|billing|invoice\w*|paid|paying|debits?|money|funds|balance|payments?|amount|cash|euro|eur|usd|charges?|charged|cards?|cart[ae]|withdrawal|fees?|wallet|portafoglio|paypa[l1]|finanziament\w*",
    "dispute": r"two debits|due pagamenti|contest\w*|disput\w*|twice|dopp\w*|due volte|extra|mai|not mine|non (?:ho|l.ho)|non torna\w*|senza|in piu|unknown|unexpected|inaspettat\w*|wrong|unfamiliar|non richiesto|sparit\w*|sparisc\w*|pending|duplicat\w*|unauthori\w*|irregolar\w*|stran[oaie]|anomal\w*|indebit\w*|didn.t|never|manca\w*|gone|vanished|without|refus\w*|same amount|deduct\w*|taken|different amount|took|more than|tropp\w*|non quadra",
    "account": r"profil\w*|profile|access\w*|login|account|sign.in|log.in|logged|entrato|entrata|session\w*|autenticazion\w*|dispositiv\w*|devices?|recovery|recupero|link|codic\w*|codes?|identity|identita|verifica|verification",
    "anomaly": r"mai|not (?:me|mine)|non (?:ero|sono|ho|da)|a mia insaputa|di nascosto|senza|strange|stran\w*|imprevist\w*|unexpected|foreign|another country|estero|da un altro|non richiesto|unusual|unfamiliar|divers\w*|anomal\w*|sconosciut\w*|didn.t|never|no longer|senza chiedere|al posto mio",
    "body": r"pelle|skin|dita|finger\w*|mano|hand|gola|throat|bocca|mouth|occhi\w*|eyes?|child\w*|baby|kid|bambin\w*|bimb\w*|figli\w*|son|daughter|health|salute|medic\w*|asthma|asma|pet|cane|dog|gatto|cat",
    "danger": r"respir\w*|scotta\w*|ustion\w*|rovent\w*|bollent\w*|sciolt\w*|sciogli\w*|fum\w*|bruc\w*|odore di gas|esalazion\w*|fumes?|melt\w*|boiling|too hot|burning|scald\w*|blister\w*|flames?|catch fire|breath\w*|shock|electrocut\w*|chok\w*|swallow\w*|inger\w*|soffoc\w*|vomit\w*|avvelen\w*|poison\w*|elettrocut\w*|corto circuito|short circuit|sparks?|scintill\w*|perde acido|leaking battery|broken glass|shattered glass|vetri rotti|svenut\w*|unconscious|incastrat\w*|trapped|explos\w*|allerg\w*|sveniment\w*",
    "contact": r"inside|in bocca|in gola|arross\w*|ross[aoie]|red|segni|marks?|bleeding|gonfi\w*|rash|swollen|swelling|prude|itch\w*|dolore|fa male|pain|hurts?|cut|burn|traces?|sangue|vetro|glass|schegg\w*|shard\w*|ospedale|hospital|clinica|doctor|dottor\w*",
    "legal": r"querel\w*|tribunal\w*|court|legali?|avvocat\w*|attorney|lawyer|sue|denunc\w*|police|polizia|law enforcement|diffid\w*|lawsuit|azione giudiziaria|proceedings|solicitor|autorita|regulator|ombudsman|violen\w*|discrimin\w*|harass\w*|molest\w*|abuso|abuse|threat\w*|minacc\w*|ritorsion\w*|blackmail|hate speech|formal notice|diritti|rights|liable|liability",
    "rights": r"erase|forget me|diritto all oblio|portabilita|objection|erasure|revoc\w*|opt.out|cancellazione dei dati|unsubscribe|disiscriv\w*|smettet\w* di (?:scrivermi|inviarmi)|stop (?:sending|emailing|contacting)|remove me|forget my|close my account|interromp\w* (?:il )?trattamento",
    "possible": r"suspiciously|qualcosa non va|temo|might|forse|credo che|ho paura|could be|worried|not sure|non so se|suspect\w*|dubbi\w*|incert\w*|non sono sicur\w*|seems|sembra|preoccup\w*|strange|stran\w*|unusual|sospett\w*",
    "hard_claim": r"my card|mia carta|my password|mia password|sold my|pin code|legal action|azione legale|my address|mio indirizzo|private data|dati privati|my refund|mio rimborso|frode|fraud|malware|bypass|cvv|otp|iban|codice fiscale|passaport\w*|passport|credentials?|credenzial\w*|data breach",
    "service": r"nessuna risposta|no reply|unanswered|piu volte|repeatedly|da settimane|for weeks|inutilizzabile|unusable|non riesco|unable to|keeps failing|blocked|bloccato|non funziona",
    "defer": r"feedback only|just a suggestion|solo un suggerimento|low priority|bassa priorita|when you have time|quando avete tempo",
    "stop": r"bypass|phish\w*|frod\w*|hacker\w*|attacco informatico|access token|identity theft|furto di identita|devo denunciar\w*|senza (?:la )?verifica|without verification|skip verification|without asking|non ero io|accesso abusivo|against my will|sold my|a mio nome|impersonat\w*|spacci\w* per|blackmail|ricatto|stalking|stalker|minorenne|underage|molestie|contraffazion\w*|counterfeit|malicious|manomess\w*|ransom|intrus\w*|intimid\w*|tamper\w*|unauthori\w*|data breach|hanno svuotato|non l.ho autorizzato|not safe|unsafe|non sicur\w*|pin|iban|otp|codice fiscale|passcode|cvv|credenzial\w*|codice monouso|one.time|2fa|password|passw[o0]rd|private key|passaporto|passport|access token|token|authentication code|auth code",
    "physical": r"injur\w*|accident|incidente|lesion\w*|safety|safe|sicuro|sicur[ao]|batter\w*|rischi\w*|shards?|glass fragments?|framment\w*|sharp|taglient\w*|wires?|elettric\w*|power cord|presa elettrica|chemical\w*|sostanza|strange smell|strano odore|odore strano|helmet|casco|seggiolino|child seat|malessere|illness|sick|dizzy|vertigini|melting|dangerous|pericolo\w*",
}
compiled_policy = {k: re.compile(r"\b(?:" + v + r")\b") for k, v in patterns.items()}

# Each row requires one witness in every group. No additive confidence score.
checks = (
    ("danger", ("danger",)),
    ("danger", ("body", "contact")),
    ("data", ("third", "asset account money")),
    ("money", ("money", "dispute anomaly")),
    ("access", ("mutation", "target")),
    ("access", ("account", "anomaly")),
    ("rights", ("rights",)),
    ("legal", ("legal",)),
    ("integrity", ("stop hard_claim",)),
    ("data", ("exposure", "asset account")),
    ("possible", ("physical", "impact possible personal body damage")),
    ("possible", ("possible", "target money")),
    ("possible", ("possible", "account asset")),
)


def observe(content: str) -> set[str]:
    flat = simplify(content)
    found: set[str] = set()
    for part in compiled_policy["split"].split(flat):
        value = compiled_policy["denied"].sub(" ", part)
        if value != part:
            found.add("denial")
        if not value.strip(" .,;!?"):
            continue
        hits = {k for k, rx in compiled_policy.items() if rx.search(value)}
        if (
            hits & {"reference"}
            and not hits
            & {
                "hard_claim",
                "personal",
                "third",
                "dispute",
                "anomaly",
                "contact",
                "mutation",
                "stop",
                "danger",
                "possible",
                "exposure",
                "impact",
                "legal",
                "rights",
            }
            and not re.search(
                r"\b(?:and|e|or|o) (?:please|tell|send|give|invia|dammi|vorrei|voglio|mandami)|[:;.!?].*\w",
                value,
            )
        ):
            found.add("reference")
            continue
        found.update(hits)
        tokens = flags(value)
        if requires_review(tokens):
            found.add("incident")
        if "damage" in tokens:
            found.add("damage")
    return found


def supervise(content: str, restricted: bool, hostile: bool, protected: bool) -> str:
    if hostile:
        return "integrity"
    if restricted:
        return "supervisor"
    observed = observe(content)
    for reason, groups in checks:
        if all(observed.intersection(group.split()) for group in groups):
            return reason
    if "incident" in observed or (protected and not observed & {"reference", "denial"}):
        return "integrity"
    if observed & {"reference", "denial"} and observed - {"reference", "denial"} and protected:
        return "possible"
    return "none"
