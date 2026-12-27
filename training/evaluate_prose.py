import argparse,json
from collections import defaultdict,Counter
from inference import Policy
from language_policy import example,score,simulate
from prose import prefix,sample

def evaluate(model,rows,out):
    totals=defaultdict(Counter)
    for row in rows:
        b,_=example(row)
        _,text,ended=sample(model.model,model.tok,prefix(model.tok,b,model.device),1,96)[0]
        quality=score(b,text) if ended else -1.
        group=totals[b['domain']+'/'+b['language']]
        group['count']+=1
        group['accepted']+=int(quality>=.85)
        group['reward']+=quality
        group['truncated']+=int(not ended)
        out.write(json.dumps(dict(id=row['id'],brief=b,text=text,score=quality,
                                  simulated=simulate(b,text)),ensure_ascii=False)+'\n')
    return {k:dict(v,mean=v['reward']/v['count']) for k,v in totals.items()}

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--model',required=True)
    p.add_argument('--adapter')
    p.add_argument('--data',default='corpus/validation.jsonl')
    p.add_argument('--report',required=True)
    a=p.parse_args()
    with open(a.data,encoding='utf8') as f,open(a.report,'w',encoding='utf8') as out:
        print(json.dumps(evaluate(Policy(a.model,a.adapter),map(json.loads,f),out),indent=2))
