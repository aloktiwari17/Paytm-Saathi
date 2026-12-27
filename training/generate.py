"""CPU-only deterministic corpus builder."""
import argparse,json,random
from pathlib import Path
from policy import GROUP,LANG,scenario

def generate(root,scale=1,review=None):
    variants={}
    if review:
        for line in review.read_text('utf8').splitlines():
            v=json.loads(line)
            if v.get('approved') is True:
                variants.setdefault((v['language'],v['original']),[]).append(v['text'])
    root.mkdir(parents=True,exist_ok=True)
    start=0
    for split,size in [('sft',300),('grpo',100),('validation',50),('frozen',50)]:
        rows=[scenario(domain,lang,i,split) for domain in GROUP for lang in LANG
              for i in range(start,start+size*scale)]
        start+=size*scale
        random.Random(71).shuffle(rows)
        if split in ('sft','grpo'):
            for row in rows:
                state=row['state']
                options=variants.get((state['language'],state['message']),[])
                if options:
                    state['message']=random.Random(row['id']).choice([state['message'],*options])
        with (root/(split+'.jsonl')).open('w',encoding='utf8') as out:
            for row in rows:out.write(json.dumps(row,ensure_ascii=False)+'\n')

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--out',type=Path,default=Path('corpus'))
    parser.add_argument('--scale',type=int,choices=[1,4],default=1)
    parser.add_argument('--review',type=Path)
    args=parser.parse_args()
    generate(args.out,args.scale,args.review)
