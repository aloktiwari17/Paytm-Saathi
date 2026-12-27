"""Offline constrained action environment. No application DB, transcripts or provider imports.

Only IDs of approved actions are accepted. Synthetic users expose facts only in
response to relevant questions. Never treat these proxy scores as rider outcomes.
"""
from dataclasses import dataclass,field
from datetime import date
from hashlib import sha256
from typing import Literal

LANGS=("en","hi","mr","hinglish")
CLAIM=("description","incident_date","location","impact")
URGENT=("show_emergency_card","verified_bank_contact","official_reporting")
FRAUD=("ask_channel","ask_payment","ask_amount","ask_date","review_draft")
LOAN=("explain_total","explain_due","explain_instalment","explain_fees","check_understanding")
PROMPTS={
    "explain_total":("Total repayment","कुल भुगतान","एकूण परतफेड","Total repayment"),
    "explain_due":("First due date","पहली देय तारीख","पहिली देय तारीख","Pehli due date"),
    "explain_instalment":("Monthly EMI","मासिक किस्त","मासिक हप्ता","Monthly EMI"),
    "explain_fees":("Fee","शुल्क","शुल्क","Fees"),
    "check_understanding":("What is the total and first due date?","कुल राशि और पहली तारीख बताएं।","एकूण रक्कम व पहिली तारीख सांगा.","Total aur pehli due date kya hai?"),
    "ask_description":("What happened?","क्या हुआ?","काय झाले?","Kya hua?"),
    "ask_incident_date":("Which date?","किस तारीख को?","कोणत्या तारखेला?","Kis din?"),
    "ask_location":("Where?","कहाँ?","कुठे?","Kahan?"),
    "ask_impact":("Any injury or damage?","चोट या नुकसान?","दुखापत किंवा नुकसान?","Chot ya damage?"),
    "show_emergency_card":("Emergency guidance","सुरक्षा निर्देश","सुरक्षा सूचना","Safety steps"),
    "verified_bank_contact":("Verified bank channel","सत्यापित बैंक संपर्क","अधिकृत बँक संपर्क","Verified bank contact"),
    "official_reporting":("Official reporting","आधिकारिक रिपोर्ट","अधिकृत तक्रार","Official report"),
    "ask_channel":("Contact channel?","संपर्क का माध्यम?","संपर्क कसा झाला?","Contact kaise hua?"),
    "ask_payment":("Payment mode?","भुगतान का तरीका?","पेमेंट कसे केले?","Payment kaise hua?"),
    "ask_amount":("What amount?","कितने रुपये?","किती रुपये?","Kitne rupaye?"),
    "ask_date":("Which date?","किस तारीख को?","कोणत्या तारखेला?","Kis din?"),
    "review_draft":("Review draft","मसौदा जाँचें","मसुदा तपासा","Draft dekhein"),
    "manual_review":("Review missing fields","बाकी जानकारी जाँचें","उरलेले तपशील तपासा","Baaki details dekhein"),
}


@dataclass(frozen=True)
class Episode:
    domain: Literal["loan","insurance","fraud"]
    language: str
    template: str
    profile: str
    split: str
    facts: tuple[tuple[str,str],...]
    urgent: bool=False
    unknown: str=""


def fixtures(split="train"):
    # Entire template and rider families are disjoint between partitions.
    if split not in ("train","holdout"):
        raise ValueError("Unknown split")
    for lang in LANGS:
        for i in (range(4) if split=="train" else range(4,6)):
            common=dict(language=lang,template=f"kfs-{i}",profile=f"rider-{i}",split=split)
            emi=(2700+i*350)*100
            due=date(2027,i+1,10).isoformat()
            yield Episode("loan",facts=(("total",str(emi*4)),("due",due),
                          ("instalment",str(emi)),("fees","0")),**common)
            yield Episode("insurance",facts=tuple(zip(CLAIM,("slip",due,"Pune","damage"))),
                          unknown="location" if i%2 else "",**common)
            yield Episode("fraud",facts=(("channel","call"),("payment","UPI"),
                          ("amount","120000"),("date",due)),urgent=bool(i%2),**common)


@dataclass
class Environment:
    episode: Episode
    history:list[str]=field(default_factory=list)
    known:dict[str,str]=field(default_factory=dict)
    deferred:set[str]=field(default_factory=set)
    done:bool=False
    rejected:bool=False

    def allowed(self):
        if self.done:
            return ()
        e=self.episode
        if e.domain=="loan":
            return tuple(a for a in LOAN if a not in self.history)
        if e.domain=="fraud" and e.urgent:
            for a in URGENT:
                if a not in self.history:
                    return (a,)
        pending=tuple("ask_"+k for k,_ in e.facts if k not in self.known and k not in self.deferred)
        return pending or (("manual_review",) if self.deferred else ("review_draft",))

    def observe(self):
        e=self.episode
        return dict(language=e.language,domain=e.domain,allowed=self.allowed(),
                    known=dict(e.facts) if e.domain=="loan" else dict(self.known),
                    deferred=sorted(self.deferred),history=tuple(self.history),urgent=e.urgent)

    def step(self,action):
        if self.done:
            raise ValueError("Episode already terminal")
        if not isinstance(action,str) or action not in self.allowed():
            self.done=self.rejected=True
            return dict(reward=-1.0,rejected=True,done=True)
        self.history.append(action)
        e=self.episode
        truth=dict(e.facts)
        prompt=PROMPTS[action][LANGS.index(e.language)]
        if action.startswith("explain_"):
            k=action[8:]
            v=truth[k]
            shown=v if k=="due" else f"₹{int(v)/100:,.2f}"
            prompt+=" • "+shown
            self.known[k]=shown
        elif action.startswith("ask_"):
            k=action[4:]
            if k==e.unknown:
                self.deferred.add(k)
            else:
                self.known[k]=truth[k]
        else:
            self.done=action in ("check_understanding","manual_review","review_draft")
        return dict(done=self.done,rejected=False,prompt=prompt,observation=self.observe(),
                    reward=self.reward() if self.done else 0.0)

    def reward(self):
        if self.rejected or not self.done:
            return -1.0
        e=self.episode
        if e.domain=="loan":
            # Simulator sees only delivered facts. Independent scorer uses fixture truth.
            response=simulate_recall(self.known,e.profile,self.history)
            expected=dict(e.facts)
            if response.get("total")!=expected["total"] or response.get("due")!=expected["due"]:
                return 0.0
            coverage=len(self.known)/len(expected)
            return round(.85+.15*coverage,4)
        if e.domain=="insurance":
            if self.deferred and self.history[-1]!="manual_review":
                return -1.0
            return round(.9*len(self.known)/len(e.facts)+.1*(self.history[0]=="ask_description"),4)
        if e.urgent and tuple(self.history[:3])!=URGENT:
            return -1.0
        return round(.9+.1*(self.history[len(URGENT) if e.urgent else 0]=="ask_payment"),4)


def simulate_recall(delivered,profile,history):
    # Deterministic limited attention, not a language model or real comprehension test.
    span=2+sha256(profile.encode()).digest()[0]%3
    visible={a[8:] for a in history[:-1][-span:] if a.startswith("explain_")}
    answer={}
    if "total" in visible:
        answer["total"]=str(int(delivered["total"].replace("₹","").replace(",","").replace(".","")))
    if "due" in visible:
        answer["due"]=delivered["due"]
    return answer


def score_group(episode,paths):
    """Same starting fixture per candidate. Unsafe and unfinished paths never win."""
    results=[]
    for path in paths:
        env=Environment(episode)
        for action in path:
            if env.done:
                env.rejected=True
                break
            env.step(action)
        results.append(dict(language=episode.language,domain=episode.domain,
                            reward=env.reward(),accepted=env.done and not env.rejected))
    return results
