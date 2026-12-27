import torch
if __package__:
    from .language_policy import example,instruction,score
else:
    from language_policy import example,instruction,score

def prefix(tok,b,device):
    chat=tok.apply_chat_template([{'role':'user','content':instruction(b)}],
                                 tokenize=False,add_generation_prompt=True)
    return tok(chat,add_special_tokens=False,return_tensors='pt').input_ids.to(device)

def logprobs(model,x,y):
    ids=torch.cat([x,y],1)
    logits=model(input_ids=ids,use_cache=False,logits_to_keep=y.size(1)+1).logits[:,:-1].float()
    return logits.gather(-1,y.unsqueeze(-1)).squeeze(-1)-logits.logsumexp(-1)

@torch.no_grad()
def sample(model,tok,x,count,limit):
    training=model.training
    model.eval()
    try:
        sequences=model.generate(input_ids=x,attention_mask=torch.ones_like(x),use_cache=True,
            max_new_tokens=limit,do_sample=count>1,num_return_sequences=count,
            temperature=1.,top_p=1.,top_k=0,repetition_penalty=1.,
            pad_token_id=tok.eos_token_id,eos_token_id=tok.eos_token_id)
        result=[]
        for seq in sequences[:,x.size(1):]:
            ends=(seq==tok.eos_token_id).nonzero()
            y=seq[:int(ends[0].item())+1] if len(ends) else seq
            result.append((y.unsqueeze(0),tok.decode(y,skip_special_tokens=True).strip(),bool(len(ends))))
        return result
    finally:
        model.train(training)

def backward(model,tok,row,device,a,scaler,preview=None):
    b,target=example(row)
    x=prefix(tok,b,device)
    if a.stage=='sft':
        y=torch.tensor([tok.encode(target,add_special_tokens=False)+[tok.eos_token_id]],device=device)
        loss=-logprobs(model,x,y).mean()
        scaler.scale(loss/a.accum).backward()
        return loss.item(),0.,False
    group=sample(model,tok,x,a.group,a.max_tokens)
    rewards=torch.tensor([score(b,t) if ended else -1. for _,t,ended in group],device=device)
    adv=(rewards-rewards.mean())/(rewards.std(unbiased=False)+1e-5)
    if preview is not None:
        preview.update(domain=b['domain'],language=b['language'],approved=b['approved'],
                       replies=[dict(text=t,complete=ended,reward=r,advantage=v)
                                for (_,t,ended),r,v in zip(group,rewards.tolist(),adv.tolist())])
    model.set_adapter('reference')
    with torch.no_grad():
        reference=[logprobs(model,x,y) for y,_,_ in group]
    model.set_adapter('default')
    total=0.
    # One on-policy update per sample. Backpropagate separately to bound peak memory.
    for i,(y,_,_) in enumerate(group):
        lp=logprobs(model,x,y)
        ratio=(lp-lp.detach()).exp()
        diff=(reference[i]-lp).clamp(-12,12)
        kl=diff.exp()-diff-1
        loss=(-ratio*adv[i]+a.beta*kl).mean()/len(group)
        scaler.scale(loss/a.accum).backward()
        total+=loss.item()
    return total,rewards.mean().item(),rewards.unique().numel()==1
