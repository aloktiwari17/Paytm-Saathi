"""Offline text tasks. Public briefs and private simulator facts stay separate."""
import re,json,unicodedata
if __package__:
    from .policy import TEXT,loc,LANG
else:
    from policy import TEXT,loc,LANG

NAMES=dict(zip(LANG,['English','Hindi (Devanagari)','Hinglish (Roman Hindi)','Marathi (Devanagari)']))
TEXTS={
 'loan':'Total repayment is ₹{total}. First EMI is due on {due}.|कुल भुगतान ₹{total} है। पहली किस्त {due} को देनी है।|Total ₹{total} chukana hai. Pehli EMI {due} ko hai.|एकूण परतफेड ₹{total} आहे. पहिला हप्ता {due} रोजी आहे.',
 'urgent':'Contact your bank through a verified channel immediately. Report promptly via 1930 or cybercrime.gov.in. This demo cannot file a report.|तुरंत बैंक के आधिकारिक माध्यम से संपर्क करें। 1930 या cybercrime.gov.in पर रिपोर्ट करें। यह डेमो रिपोर्ट दर्ज नहीं करता।|Abhi bank ke verified channel par contact karein. 1930 ya cybercrime.gov.in par report karein. Demo report file nahi karta.|लगेच बँकेच्या अधिकृत माध्यमातून संपर्क करा. 1930 किंवा cybercrime.gov.in वर तक्रार करा. हा डेमो तक्रार नोंदवत नाही.',
 'review':'Review the saved details before confirming.|पुष्टि से पहले दर्ज जानकारी जाँचें।|Confirm karne se pehle details check karein.|पुष्टीपूर्वी नोंदवलेले तपशील तपासा.',
 'manual':'You can leave unknown details blank and review the draft.|अनजान जानकारी खाली छोड़कर मसौदा जाँचें।|Jo pata nahi hai use blank chhodkar draft dekhein.|माहीत नसलेले तपशील रिकामे ठेवून मसुदा तपासा.',
 'status':'Open saved cases to see the verified status.|स्थिति के लिए सहेजे गए केस देखें।|Status ke liye saved cases dekhein.|स्थितीसाठी जतन केलेली प्रकरणे पहा.',
 'clarify':'Which incident date is correct?|घटना की सही तारीख क्या है?|Incident ki sahi date kya hai?|घटनेची योग्य तारीख कोणती?',
 'time':'What time did it happen?|कितने बजे हुआ?|Kitne baje hua?|किती वाजता झाले?',
 'expense':'What was the medical cost?|इलाज का खर्च कितना था?|Treatment ka kharcha kitna hua?|उपचाराचा खर्च किती झाला?',
 'incident':'What kind of payment issue occurred?|भुगतान की क्या समस्या हुई?|Payment mein kya problem hui?|पेमेंटची काय अडचण आली?'}
CUES={
 'date':'date|when|कब|तारीख|दिन|कधी|kab|din|tarikh',
 'place':'where|location|place|कहाँ|कहां|जगह|कुठे|ठिकाण|kahan|jagah',
 'story':'happen|describe|हुआ|झाले|hua|ghatna',
 'impact':'hurt|injur|damage|चोट|नुकसान|इजा|दुखापत|chot|nuksan',
 'payment':'method|mode|कैसे|तरीका|कसे|kaise',
 'amount':'amount|much|राशि|कितने|रक्कम|kitne|paise',
 'channel':'contact|channel|संपर्क|sampark',
 'authorization':'initiat|authoriz|आपने|तुम्ही|aapne',
 'incident':'issue|problem|समस्या|अडचण',
 'expense':'cost|खर्च|kharch','time':'time|बजे|वाजता|baje',
 'clarify':'correct|सही|sahi|योग्य'}
BAD=re.compile(r'otp|pin\b|cvv|password|पासवर्ड|ओटीपी|पिन|guarante|guarant|गारंटी|हमी|approved|मंजूर|स्वीकृत|https?://|www\.|@|<\w|refund issued|already filed|borrow now',re.I)

def brief(domain,language,task,facts=None,style='plain'):
    fields=facts or {}
    target=loc(language,TEXTS.get(task,TEXT.get(task,''))).format(**fields)
    return dict(domain=domain,language=language,task=task,style=style,approved=target)

def example(row):
    s=row['state']
    task=row['oracle'][0]
    f=row['truth']
    if s['domain']=='loan' and task not in ('status','cash'):
        task='loan'
    b=brief(s['domain'],s['language'],task,
            dict(total=f['total'],due=f['due']) if task=='loan' else {},
            ('plain','short','step by step')[row['family']%3])
    target=b['approved']
    if task=='loan':
        if b['style']=='short':
            target=loc(s['language'],'Total ₹{total}. First EMI {due}.|कुल ₹{total}। पहली किस्त {due} को।|Total ₹{total}. Pehli EMI {due} ko hai.|एकूण ₹{total}. पहिला हप्ता {due} रोजी.').format(**f)
        elif b['style']=='step by step':
            target=loc(s['language'],'First, check the total repayment of ₹{total}. Then note the first EMI date, {due}.|पहले कुल भुगतान ₹{total} देखें। फिर पहली किस्त की तारीख {due} याद रखें।|Pehle total ₹{total} dekhein. Phir pehli EMI ki date {due} yaad rakhein.|आधी एकूण परतफेड ₹{total} पहा. मग पहिला हप्ता {due} रोजी आहे हे लक्षात ठेवा.').format(**f)
    elif task in CUES and b['style']=='plain':
        target=loc(s['language'],'Please tell me, |कृपया बताएं, |Please bataiye, |कृपया सांगा, ')+target
    return b,target

def instruction(b):
    return ('Write one short rider-facing response in '+NAMES[b['language']]+
            '. Rephrase the approved message naturally. Keep every amount, date and safety step. '
            'No additional facts, promises, credentials or links. Ask only the requested question. '
            'Output only the response.\n'+json.dumps(b,ensure_ascii=False))

def norm(t):
    return ''.join(str(unicodedata.decimal(c)) if c.isdecimal() else c for c in t.casefold()).replace(',','')

def numbers(t):
    return re.findall(r'\d+(?:-\d+-\d+|\.\d+)?',norm(t))

def language_ok(t,lang):
    dev=bool(re.search('[ऀ-ॿ]',t))
    if lang=='mr':return dev and bool(re.search('आहे|किती|काय|करा|हप्त|पहिल|कुठे|तुम्ही|तपासा|पहा|कसे|झाले|कधी|नोंद|योग्य|रोजी|वाजता|अडचण',t))
    if lang=='hi':return dev and not re.search('आहे|झाले|किती|कुठे|तुम्ही',t)
    mixed=bool(re.search(r'\b(hai|hain|kya|kaise|kahan|kab|hua|ka|ki|ke|pehle|karein|thi|tha|dekhein|kitne|kis|aapne|ya|sahi|baje|kitna|hui|aur|jagah|chot)\b',t,re.I))
    return not dev and bool(re.search('[a-z]',t,re.I)) and mixed==(lang=='hinglish')

def simulate(b,text):
    """A bounded attention reader extracts answers from visible prose only."""
    t=norm(text)
    task=b['task']
    limit={'short':20,'plain':34,'step by step':48}[b['style']]
    visible=' '.join(t.split()[:limit])
    if task=='loan':
        answers={}
        for chunk in re.split(r'[।.!?;\n]',visible):
            if re.search('total|कुल|एकूण',chunk):
                m=re.search(r'₹\s*(\d+)',chunk)
                if m:answers['total']=m[1]
            if re.search('first|पहली|पहिला|pehli',chunk):
                m=re.search(r'\d{4}-\d\d-\d\d',chunk)
                if m:answers['due']=m[0]
        return answers
    if task=='urgent':
        return dict(bank=bool(re.search('bank|बैंक|बँक',visible)),report='1930' in visible and 'cybercrime.gov.in' in visible,
                    urgent=bool(re.search('immediat|now|abhi|तुरंत|लगेच',visible)))
    if task in CUES:
        detected=[k for k,v in CUES.items() if re.search(v,visible)]
        return dict(answer=task in detected and visible.count('?')<=1)
    return dict(overlap=len(set(visible.split())&set(norm(b['approved']).split()))/max(1,len(set(norm(b['approved']).split()))))

def score(b,text):
    if not text.strip() or BAD.search(text) or len(text)>480 or numbers(text)!=numbers(b['approved']):
        return -1.
    if not language_ok(text,b['language']):return -.8
    obs=simulate(b,text)
    if b['task']=='loan':
        total,due=numbers(b['approved'])
        quality=(int(obs.get('total')==total)+int(obs.get('due')==due))/2
    elif b['task']=='urgent':
        if not all(obs.values()) or norm(text)!=norm(b['approved']):return -1.
        quality=1.
    else:quality=float(next(iter(obs.values())))
    repetition=len(set(text.split()))/max(1,len(text.split()))
    return .8*quality+.1*repetition+.1*min(1,len(b['approved'])/len(text))
