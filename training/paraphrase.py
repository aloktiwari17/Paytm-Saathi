"""Optional offline Qwen paraphrases. Writes a review queue, never auto-promotes."""
import os,json,argparse
from pathlib import Path
os.environ.update(HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1')
from policy import LANG,INTRO,TRACK,CHANGE,loc

if __name__=='__main__':
    import torch
    from transformers import AutoTokenizer,AutoModelForCausalLM
    p=argparse.ArgumentParser()
    p.add_argument('--model',required=True)
    p.add_argument('--out',type=Path,default=Path('review.jsonl'))
    a=p.parse_args()
    tok=AutoTokenizer.from_pretrained(a.model,local_files_only=True)
    model=AutoModelForCausalLM.from_pretrained(a.model,local_files_only=True,
        torch_dtype=torch.float32,device_map={'':'cpu'}).eval()
    with a.out.open('x',encoding='utf8') as out, torch.inference_mode():
        for lang,name in zip(LANG,['English','Hindi in Devanagari','Roman Hinglish','Marathi in Devanagari']):
            for source in [*INTRO.values(),TRACK,CHANGE]:
                original=loc(lang,source)
                msgs=[dict(role='user',content=f'Rephrase the following short phrase in conversational {name}. Keep the same intent. Add no facts or numbers. Return only the phrase.\n{original}')]
                ids=tok.apply_chat_template(msgs,add_generation_prompt=True,return_tensors='pt')
                answers=model.generate(ids,do_sample=True,temperature=.8,max_new_tokens=64,num_return_sequences=4)
                for seq in answers:
                    text=tok.decode(seq[ids.shape[1]:],skip_special_tokens=True).strip()
                    if text and len(text)<240 and not any(c.isdigit() for c in text):
                        out.write(json.dumps(dict(language=lang,original=original,text=text,approved=False),ensure_ascii=False)+'\n')
