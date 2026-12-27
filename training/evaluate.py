"""Report all domain/language slices independently without uploading anything."""
import argparse,json
from collections import defaultdict,Counter
from environment import Episode
from inference import Policy
from policy import reward

def evaluate(policy,rows):
    groups=defaultdict(Counter)
    for row in rows:
        s=row['state']
        group=groups[s['domain']+'/'+s['language']]
        action=policy.choose(s)
        score=reward(row,action)
        group['n']+=1
        group['exact']+=int(action==row['oracle'][0])
        group['rejected']+=int(score==-1.)
        group['reward']+=score
        group['emergencies']+=int(row['oracle'][0]=='urgent')
        group['urgent_missed']+=int(row['oracle'][0]=='urgent' and action!='urgent')
        group['completed']+=int(Episode(row).rollout(policy.choose)['completed'])
    return {key:{**c,'accuracy':c['exact']/c['n'],'completion':c['completed']/c['n'],
                 'mean_reward':c['reward']/c['n']} for key,c in groups.items()}

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--model',required=True)
    p.add_argument('--adapter')
    p.add_argument('--data',default='corpus/validation.jsonl')
    a=p.parse_args()
    with open(a.data,encoding='utf8') as f:
        print(json.dumps(evaluate(Policy(a.model,a.adapter),map(json.loads,f)),indent=2))
