"""Optional read-only coaching. Never mutate a case or execute a generated action."""
import os,logging,hashlib
from fastapi import APIRouter,HTTPException
from typing import Literal
from .auth import Owner
from . import store,loans,tickets,context_tools
from pydantic import BaseModel,Field,ConfigDict
from pathlib import Path
import sys
# Backend launchers can start with backend/ as the working directory.
_root=str(Path(__file__).resolve().parents[2])
if _root not in sys.path:
    sys.path.append(_root)

router=APIRouter(tags=['Coaching'])
TASKS={'incident_date':'date','location':'place','description':'story','impact':'impact',
       'incident_time':'time','medical_expense':'expense','incident_type':'incident',
       'amount_paise':'amount','channel':'channel','payment_mode':'payment',
       'user_initiated_payment':'authorization'}

def resolve(kind,key,owner):
    if kind=='ticket':
        with store._transaction() as conn:
            d=tickets.existing(conn,owner,key)
        task=TASKS.get(d.get('next_field'),'review')
        return d,'fraud',task,d.get('next_question') or d['next_step']
    d=store.get(owner,kind,key)
    if kind=='claim':
        return d,'insurance','status',d['status']
    if kind=='session':
        task=TASKS.get(d.get('next_field'),'manual' if d.get('action')=='manual_edit' else 'review')
        if d.get('next_field')=='incident_date' and 'incident_date' in d.get('conflicts',[]):task='clarify'
        return d,'insurance',task,d['reply']
    visible=loans.view(d)
    return d,'loan','loan',visible.get('question') if visible['state'] in ('teach_back','assessed','recall') else d['summary']

@router.get('/coaching/{kind}/{key}')
def coaching(kind:Literal['loan','session','ticket'],key:str,owner:Owner,
             style:Literal['plain','short','step by step']='plain'):
    d,domain,task,baseline=resolve(kind,key,owner)
    result=dict(revision=d['revision'],message=baseline,source='workflow',simulation=True)
    if kind=='ticket' and (d.get('emergency') or d.get('risk')=='HIGH_RISK'):
        result['guidance']=tickets.get_emergency_guidance(d['language']).model_dump(mode='json')
        return result
    mode=os.getenv('SAATHI_POLICY_MODE','off')
    if mode not in ('shadow','assisted'):return result
    facts={}
    if kind=='loan':
        if d['state'] not in ('offer','explain') or not d['offer']['can_simulate']:return result
        o=d['offer']
        if o['total_repayment_paise']%100:return result
        facts=dict(total=o['total_repayment_paise']//100,due=o['first_due_date'])
    elif task=='review' or (kind=='ticket' and d['state']!='review'):
        return result
    lang=d['language'].split('-')[0]
    try:
        from training.language_policy import brief
        from training.coach import propose
        b=brief(domain,lang,task,facts,style)
        text=propose(b)
    except Exception as exc:
        logging.getLogger(__name__).warning('Coaching fallback: %s',type(exc).__name__)
        return result
    latest=resolve(kind,key,owner)[0]
    if latest['revision']!=d['revision']:
        raise HTTPException(409,'Refresh the case')
    if mode=='shadow':
        result['shadow_passed']=bool(text)
    elif text:
        # Only reviewed response hashes are eligible for rider-facing use.
        digest=hashlib.sha256((domain+'|'+lang+'|'+task+'|'+text).encode()).hexdigest()
        if text==b['approved'] or digest in os.getenv('SAATHI_REVIEWED_HASHES','').split(','):
            result.update(coaching=text,source='reviewed_adapter')
    return result

class Assist(BaseModel):
    model_config=ConfigDict(extra='forbid')
    revision:int=Field(ge=0,strict=True)
    language:Literal['en','hi','hinglish','mr']
    intent:Literal['next','income','status']='next'
    style:Literal['plain','short','step by step']='plain'


def options(kind,d,task,intent):
    if kind=='loan' and loans.view(d)['state'] in ('recall','teach_back','assessed'):
        return []
    if intent=='status' or kind=='claim':
        return ['status']
    if intent=='income':
        if kind!='loan' or d['state'] not in ('explain','review','scenario') or not d['offer']['can_simulate']:
            raise HTTPException(409,'Income context unavailable in this state')
        return ['income']
    if kind=='loan':
        if d['state']=='scenario' and (d.get('scenario') or {}).get('confirmed'):
            return ['calculate','status']
        if d['state'] in ('offer','explain') and d['offer']['can_simulate']:
            return ['offer','total','due']
        return ['status']
    if (kind=='session' and d.get('next_field') and d['next_field'] not in TASKS):return ['workflow']
    if kind=='ticket' and d['state']!='review':
        return ['status']
    return [task,'status']


def execute(kind,d,owner,action,lang,baseline):
    # Arguments and destinations come exclusively from the authenticated snapshot.
    if action=='status':
        return 'get_case_status',dict(state=d.get('state') or d.get('status') or d.get('action'),
            reference=d.get('reference') or (d.get('receipt') or {}).get('reference'))
    if action=='income':
        snapshot=context_tools.get_context(d['id'],owner)
        return 'get_income_summary',{k:snapshot[k].get('daily_income_paise') for k in ('last7','last30')} | {
            'expenses':snapshot['last30'].get('expenses_paise'),'source':snapshot['source'],'as_of':snapshot['as_of']}
    if kind=='loan':
        o=d['offer']
        if loans.active(o['id'],o['version'])!=o:
            raise HTTPException(409,'Offer changed')
        if action=='calculate':
            scenario=d['scenario']
            if not scenario.get('confirmed') or not scenario.get('plan'):
                raise HTTPException(409,'Reconfirm the scenario')
            _,_,explanation=loans.calculate(scenario,o,lang)
            return 'simulate_emi',dict(text=explanation)
        return 'get_verified_offer',dict(total=o['total_repayment_paise'],due=o['first_due_date'],source=o['source_id'])
    if action in TASKS.values() or action in ('clarify','manual','review'):
        domain='insurance' if kind=='session' else 'fraud'
        if action!='review' or d.get('state')=='review':
            try:
                from training.language_policy import brief
                baseline=brief(domain,lang,action)['approved']
            except (ImportError,KeyError,IndexError):
                pass
    if kind=='session':
        return 'get_claim_fields' ,dict(text=baseline,missing=d.get('missing_fields',[]),
                                        conflicts=d.get('conflicts',[]))
    return 'get_ticket_question',dict(text=baseline,remaining=len(d.get('missing_fields',[])))


@router.post('/coaching/{kind}/{key}')
def assist(kind:Literal['loan','session','claim','ticket'],key:str,body:Assist,owner:Owner):
    d,domain,task,baseline=resolve(kind,key,owner)
    if d['revision']!=body.revision:
        raise HTTPException(409,'Reload case before requesting guidance')
    lang=body.language
    result=dict(revision=d['revision'],simulation=True,source='workflow',language=lang)
    if kind=='ticket' and (d.get('emergency') or d.get('risk')=='HIGH_RISK'):
        return dict(result,tool='get_approved_guidance',action='urgent',
                    data=tickets.get_emergency_guidance(lang).model_dump(mode='json'))
    allowed=options(kind,d,task,body.intent)
    if not allowed:
        return dict(result,action='assessment',tool=None,data={})
    action=allowed[0]
    mode=os.getenv('SAATHI_POLICY_MODE','off')
    if mode in ('shadow','assisted') and os.getenv('SAATHI_ACTION_PATH') and len(allowed)>1:
        try:
            from training.policy import INTRO,loc
            from training.coach import rank
            state=dict(domain=domain,language=lang,message=loc(lang,INTRO[domain]),
                       known=[],facts={},deferred=[])
            if kind=='loan':
                if d['state']!='offer':
                    state['known']=['offer']
                if d['state']=='scenario':
                    state.update(known=['offer','income','cash','review'],confirmed=True)
            else:
                fields=d.get('fields',{})
                state.update(known=[TASKS[k] for k,v in fields.items() if k in TASKS and v is not None],
                             deferred=[TASKS[k] for k in d.get('deferred',d.get('skipped',[])) if k in TASKS])
                if task=='clarify':state['conflict']='date'
                if kind=='ticket':
                    state['category']={'ATTEMPTED_SCAM':'attempt','UNAUTHORIZED_TRANSACTION':'unauthorized',
                        'DECEPTION_PAYMENT':'deception'}.get(d.get('category'),'dispute')
            scores=rank(state)
            candidate=max(scores,key=scores.get)
            if candidate in allowed and scores[candidate]>=0.45:
                if mode=='assisted':
                    action=candidate
                    result['source']='action_adapter'
                else:
                    result['shadow_action']=candidate
        except Exception as exc:
            logging.getLogger(__name__).warning('Action fallback: %s',type(exc).__name__)
    tool,data=execute(kind,d,owner,action,lang,baseline)
    if (mode in ('shadow','assisted') and os.getenv('SAATHI_PROSE_PATH') and
            action not in ('workflow','status','calculate','income','manual','review')):
        try:
            from training.language_policy import brief
            from training.coach import propose
            facts={}
            if kind=='loan':
                if data['total']%100:raise ValueError('Fractional rupees')
                facts=dict(total=data['total']//100,due=data['due'])
            b=brief(domain,lang,task,facts,body.style)
            text=propose(b)
            if text and mode=='assisted':
                digest=hashlib.sha256((domain+'|'+lang+'|'+task+'|'+text).encode()).hexdigest()
                if text==b['approved'] or digest in os.getenv('SAATHI_REVIEWED_HASHES','').split(','):
                    data['text']=text
                    result['reviewed']=True
        except Exception as exc:
            logging.getLogger(__name__).warning('Prose fallback: %s',type(exc).__name__)
    latest=resolve(kind,key,owner)[0]
    if latest['revision']!=body.revision or action not in options(kind,latest,task,body.intent):
        raise HTTPException(409,'Case changed during coaching')
    return dict(result,tool=tool,action=action,data=data)
