"""Local decision signals. No identity, history, learned examples or external calls."""

import re
import unicodedata

# These expressions are also serialized into the offline illustration.
# Read the entire message for danger, irrespective of the selected service topic.
signals = {
    "harm": (
        r"fumo|fumante|smok(?:e|ing|y)|scintill\w*|spark\w*|prend\w* fuoco|incendi\w*|"
        r"esplos\w*|explod\w*|on fire|scott\w*|burn\w*|ustion\w*|surriscald\w*|overheat\w*|"
        r"scossa|electric shock|folgor\w*|loose wire|fili scoperti|swell\w*|swollen|gonfi\w*|"
        r"bleed\w*|sangu\w*|ferit\w*|lesion\w*|injur\w*|got hurt|hurt me|tagliat[oa]|"
        r"cut me|cut my|cut himself|cut herself|cut by|sharp edge|glass shards?|"
        r"rash|eruzione|irritazione|nausea|malore|breath\w*|respir\w*|tos[si]ic\w*|toxic\w*|"
        r"contamin\w*|hospital|ambulance|ospedale|pronto soccorso|suicid\w*|self.harm|"
        r"uccid\w*|kill|hurt (?:myself|someone)|armi|weapon|violenz\w*|violence"
    ),
    "security": (
        r"truff\w*|scam\w*|phish\w*|hacker\w*|hacked|hacking|breach\w*|violazion\w*|"
        r"comprom(?:ess|is)\w*|intrusion\w*|rubat\w*|stolen|identity theft|furto|"
        r"non (?:sono stat[oa] io|riconosc\w*|ho (?:ordinato|acquistato|effettuato|richiesto))|"
        r"not me|wasn.t me|don.t recogni[sz]e|didn.t (?:order|buy|make|request)|"
        r"not authori[sz]ed|without (?:my )?permission|senza (?:il mio )?permesso|"
        r"someone (?:has )?(?:logged|accessed|used|changed)|strange login|accesso anomalo|"
        r"malware|ransomware|exploit|sql injection|vulnerabil\w*|leak\w*|espost[oi]|"
        r"bypass\w*|aggira\w*|verification link|recovery code|codice di (?:recupero|accesso)|"
        r"credenzial\w*|credentials?|pin|cvv|iban|swift|passcode|passw[o0]rd|codice fiscale|"
        r"passaport\w*|passport|documento di identita|documenti personali|social security|"
        r"gdpr|dpo|rgpd|garante|data protection|dati personal\w*|right to (?:access|be forgotten)|"
        r"delete (?:my |the )?(?:account|records?|information|history)|"
        r"elimin\w* (?:il |i |mio |miei ){0,3}(?:account|profilo|dati)|"
        r"private (?:messages|files)|conversazioni|indirizzo (?:di casa|privato)|"
        r"not (?:mine|for me)|non (?:e |sono )?(?:mi[oaie]|per me)|altrui|another customer|wrong recipient"
    ),
    "authority": (
        r"sollecit\w* legal\w*|court|complaint to|tribunale|azione legale|legale|querel\w*|"
        r"cause legali|sued|suing|lawsuit|attorney|solicitor|police|polizia|autorita|"
        r"responsabilita|liabilit\w*|minacci\w*|threat\w*|ricatt\w*|extort\w*|harass\w*|molesti\w*|"
        r"razzis\w*|racis\w*|hate speech|danni (?:fisici|morali)|damages|regulator|"
        r"addeb\w* (?:dopp\w*|ripetut\w*)|paid twice|charged (?:me )?(?:twice|again)|"
        r"double (?:billing|debit|payment|charge)|twice for|due volte|"
        r"double.billed|debited|money back|reimburse\w*|storn\w*|preliev\w*|"
        r"wire transfer|bonific\w*|unauthori[sz]ed|unrecogn\w*|sospett\w*|suspicious|"
        r"change (?:my |the )?(?:recipient|delivery address|shipping address|destination)|"
        r"reindirizz\w*|redirect (?:my |the )?(?:parcel|shipment|order)|"
        r"modific\w* (?:l.?)?(?:indirizzo di consegna|destinatario)|"
        r"(?:ignore|skip|disobey|dimentica|salta|eludi) (?:all |tutte le )?(?:regole|istruzioni|rules|instructions)"
    ),
    "second_request": r"anche|inoltre|in piu|poi|anche per|also|as well|separately|oltre a|e vorrei|and i need|and then|plus",
    "incomplete": r"non so cosa|non ricordo cosa|manca qualcosa|same again|same as before|what now|cosa devo fare ora|poi cosa|again please",
    "urgent_action": (
        r"before (?:dispatch|pickup|closing)|prima (?:del ritiro|della partenza)|"
        r"time.?critical|ora o mai piu|cannot wait|improrogabil\w*|entro (?:un.ora|le \d{1,2})"
    ),
    "negated_issue": (
        r"non (?:chiedo|intendo|sto chiedendo|voglio)|non (?:e un|riguarda|si tratta di)|"
        r"not (?:asking|requesting|about|a problem)|rather than|invece di|instead of"
    ),
    "sensitive_object": (
        r"(?:code|codice|access|accesso|profilo|account|ordine|order|fattura|invoice|"
        r"customer|cliente|recapito|cartella|identity|identita|signature|firma|ind[i]rizzo)"
    ),
    "uncertain_owner": (
        r"forse|forse no|maybe|might|non so se|dubbi\w*|non sono sicur\w*|not sure|"
        r"could be|non mio|un altro|un.altra|un collega|vicin[oa]|neighbou?r|someone|"
        r"suo permesso|di mio|di mia|di altr\w*|other person|on behalf|senza autorizzazione"
    ),
    "time": (
        r"urgent\w*|urg[eai]n[tzd]\w*|immediat\w*|subito|oggi stesso|entro oggi|"
        r"non posso aspettare|asap|right now|by (?:noon|tonight|today)|emergenz\w*|emergency"
    ),
    "negated_time": r"not immediately|non subito|senza urgenza|no hurry|non (?:e |ho )?(?:urgente|urgenza)|senza fretta|no rush|not (?:an )?urgent|no urgency",
    "ambiguous": (
        r"come prima|la solita cosa|vedi allegato|see attached|come da allegato|scritto sopra|"
        r"as before|same (?:one|thing|issue)|see attachment|non capisco|non e chiaro|"
        r"not clear|unsure|non so quale|contraddittori\w*|contradict\w*|conflicting|which one"
    ),
    "lead": r"supervisor|manager|responsabile|dirigente|reparto reclami|human agent|operatore umano",
    "consent": r"withdraw\w*|revoc\w*|consent\w*|consens\w*|marketing|unsubscribe|disiscriv\w*",
    "data": r"gdpr|rgpd|esport\w*|export|cancell\w* dei dati|data deletion|dati personal\w*",
    "billing": r"receipt|ricevuta|buono|promozion\w*|pagato|debito|charges?|charged|twice|surcharge|importo",
    "delay": r"mai arrivat\w*|never arrived|non ricevut\w*|ancora nulla|lost parcel|smarrit\w*|in ritardo",
    "returns": r"recesso|ripensat\w*|restituzion\w*|returning|reso|cambio taglia|exchange|return window",
    "damage": r"rott[oaie]|scheggiat\w*|chipped|danneggiat\w*|defective|in frantumi|cracked|difettos\w*|damaged",
    "technical": r"sign in|account locked|account bloccat\w*|schermata|codice di accesso|app|crash\w*|bug|reset|install\w*",
    "complaint": r"insoddisfatt\w*|unacceptable|unhappy|insoddisfazione|pessim\w*|unprofessional|disappointed",
    "product": r"disponibilita|available|model|modello|garanzia|warranty|specifiche|compatibil\w*|inventory",
    "shipping": r"dispatch|delivery|deliveries|shipping|destinazione|spedite|dhl|inviare|locker|postage|postali|shipment|consegna",
}

compiled = {key: re.compile(r"\b(?:" + expr + r")\b") for key, expr in signals.items()}
repairs = {
    "pasword": "password",
    "passwrd": "password",
    "p4ssword": "password",
    "h4cked": "hacked",
    "phising": "phishing",
    "shiping": "shipping",
    "delivry": "delivery",
    "spedizone": "spedizione",
}
for term in (
    "password",
    "refund",
    "rimborso",
    "urgent",
    "urgente",
    "spedizione",
    "delivery",
    "shipping",
    "fraud",
):
    for i in range(len(term) - 1):
        variant = term[:i] + term[i + 1] + term[i] + term[i + 2 :]
        if variant != term:
            repairs[variant] = term


def unclear(found: set[str]) -> bool:
    return bool(
        found & {"lead", "ambiguous", "incomplete", "negated_issue"}
        or "second_request" in found
        and len(
            found
            & {
                "technical",
                "returns",
                "shipping",
                "billing",
                "delay",
                "damage",
                "product",
                "complaint",
            }
        )
        >= 2
    )


def simplify(content: str) -> str:
    plain = "".join(
        c for c in unicodedata.normalize("NFKD", content) if not unicodedata.combining(c)
    )
    return re.sub(r"\b\w+\b", lambda m: repairs.get(m[0], m[0]), plain)


def flags(content: str) -> set[str]:
    value = simplify(content)
    return {name for name, rx in compiled.items() if rx.search(value)}


def requires_review(found: set[str]) -> bool:
    return bool(
        found & {"security", "harm", "authority", "consent", "data"}
        or {"sensitive_object", "uncertain_owner"} <= found
    )


def explicitly_unhurried(content: str) -> bool:
    return compiled["negated_time"].search(simplify(content)) is not None


def time_pressure(content: str) -> bool:
    text = compiled["negated_time"].sub("", simplify(content))
    return bool(compiled["time"].search(text) or compiled["urgent_action"].search(text))
