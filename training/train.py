"""Single-token categorical GRPO on a frozen reference. Kaggle 2x T4 only."""
import argparse,os,json,random,math
from pathlib import Path
os.environ.update(HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',WANDB_DISABLED='true')
import torch
from torch import distributed as dist
from transformers import AutoModelForCausalLM,AutoTokenizer,BitsAndBytesConfig
from peft import LoraConfig,get_peft_model,prepare_model_for_kbit_training,PeftModel
from policy import prompt,choices,reward

def encode(tok,state):
    text=tok.apply_chat_template([{'role':'user','content':prompt(state)}],tokenize=False,
                                 add_generation_prompt=True)
    return tok(text,add_special_tokens=False,return_tensors='pt').input_ids

def action_logits(model,tok,state,device):
    ids=encode(tok,state).to(device)
    letters=[tok.encode(chr(65+i),add_special_tokens=False) for i in range(len(choices(state)))]
    if any(len(v)!=1 for v in letters):raise ValueError('Requires single-token letter labels')
    logits=model(input_ids=ids,use_cache=False,logits_to_keep=1).logits[0,-1].float()
    return logits[[v[0] for v in letters]]

def objective(logits,ref,row,group,beta):
    logp=logits.log_softmax(0)
    old=logp.detach()
    sampled=torch.multinomial(old.exp(),group,replacement=True)
    scores=logits.new_tensor([reward(row,a) for a in choices(row['state'])])[sampled]
    adv=(scores-scores.mean())/(scores.std(unbiased=False)+1e-5)
    ratio=(logp[sampled]-old[sampled]).exp()
    gain=torch.minimum(ratio*adv,ratio.clamp(.8,1.2)*adv)
    kl=(logp.exp()*(logp-ref.log_softmax(0))).sum()
    return -gain.mean()+beta*kl,scores.mean().item(),scores.unique().numel()==1

def run(a):
    if not Path('/kaggle/working').exists() or torch.cuda.device_count()!=2 or any(
        'T4' not in torch.cuda.get_device_name(i) for i in range(2)):
        raise RuntimeError('Training restricted to Kaggle dual T4')
    rank=int(os.environ['LOCAL_RANK'])
    torch.cuda.set_device(rank)
    dist.init_process_group('nccl')
    if dist.get_world_size()!=2:raise RuntimeError('Use two processes')
    device=torch.device('cuda',rank)
    torch.manual_seed(71)
    tok=AutoTokenizer.from_pretrained(a.model,local_files_only=True)
    base=AutoModelForCausalLM.from_pretrained(a.model,local_files_only=True,
        torch_dtype=torch.float16,device_map={'':rank},attn_implementation='sdpa',
        quantization_config=BitsAndBytesConfig(load_in_4bit=True,bnb_4bit_quant_type='nf4',
            bnb_4bit_use_double_quant=True,bnb_4bit_compute_dtype=torch.float16))
    base=prepare_model_for_kbit_training(base,gradient_checkpointing_kwargs={'use_reentrant':False})
    if a.stage=='grpo':
        if not a.sft:raise ValueError('Supply the frozen SFT adapter')
        model=PeftModel.from_pretrained(base,a.resume or a.sft,is_trainable=True)
        model.load_adapter(a.sft,adapter_name='reference',is_trainable=False)
        model.set_adapter('default')
    elif a.resume:
        model=PeftModel.from_pretrained(base,a.resume,is_trainable=True)
    else:
        model=get_peft_model(base,LoraConfig(r=16,lora_alpha=32,lora_dropout=0.,
            target_modules=['q_proj','v_proj','k_proj','o_proj'],task_type='CAUSAL_LM'))
    params=[p for p in model.parameters() if p.requires_grad]
    optim=torch.optim.AdamW(params,lr=1e-4 if a.stage=='sft' else 5e-6,weight_decay=0)
    scaler=torch.amp.GradScaler('cuda',init_scale=256)
    data=[json.loads(line) for line in (a.data/(a.stage+'.jsonl')).read_text('utf8').splitlines()]
    steps=math.ceil(len(data)/(2*a.accum))
    start=0
    torch.manual_seed(200+rank)
    if a.resume:
        ck=torch.load(Path(a.resume)/'state.pt',map_location='cpu',weights_only=True)
        if ck['stage']!=a.stage:raise ValueError('Stage mismatch')
        start=ck['step']
        optim.load_state_dict(ck['optimizer'])
        scaler.load_state_dict(ck['scaler'])
        torch.cuda.set_rng_state(ck['rng'][rank],device)
    total=steps*(a.epochs or (2 if a.stage=='sft' else 1))
    stop=min(total,start+a.max_steps) if a.max_steps else total
    model.train()
    for step in range(start,stop):
        indices=list(range(len(data)))
        random.Random(71+step//steps).shuffle(indices)
        optim.zero_grad(set_to_none=True)
        stats=torch.zeros(3,device=device)
        preview={} if rank==0 and a.preview_group and a.task=='prose' and a.stage=='grpo' else None
        for j in range(a.accum):
            pos=((step%steps)*a.accum+j)*2+rank
            row=data[indices[pos%len(indices)]]
            state=row['state']
            if a.task=='prose':
                from prose import backward
                with torch.autocast('cuda',dtype=torch.float16,cache_enabled=False):
                    values=backward(model,tok,row,device,a,scaler,preview if j==0 else None)
                stats+=stats.new_tensor(values)
                continue
            with torch.autocast('cuda',dtype=torch.float16,cache_enabled=False):
                if a.stage=='grpo':
                    model.set_adapter('reference')
                    with torch.no_grad():ref=action_logits(model,tok,state,device)
                    model.set_adapter('default')
                logits=action_logits(model,tok,state,device)
                if a.stage=='sft':
                    target=choices(state).index(row['oracle'][0])
                    loss=-logits.log_softmax(0)[target]
                    score=float(logits.argmax().item()==target)
                    flat=False
                else:
                    loss,score,flat=objective(logits,ref,row,a.group,a.beta)
            scaler.scale(loss/a.accum).backward()
            stats+=stats.new_tensor([loss.detach().item(),score,float(flat)])
        # Synchronize scaled gradients before overflow detection on either GPU.
        for p in params:
            if p.grad is None:p.grad=torch.zeros_like(p)
            dist.all_reduce(p.grad)
            p.grad.div_(2)
        scaler.unscale_(optim)
        torch.nn.utils.clip_grad_norm_(params,1.)
        scaler.step(optim)
        scaler.update()
        dist.all_reduce(stats)
        if rank==0:
            a.out.mkdir(parents=True,exist_ok=True)
            loss,score,flat=(stats/(2*a.accum)).tolist()
            record=dict(stage=a.stage,step=step+1,loss=loss,score=score,flat=flat)
            if preview:
                record['sample']=preview
            with (a.out/'metrics.jsonl').open('a',encoding='utf8') as f:
                f.write(json.dumps(record,ensure_ascii=False)+'\n')
        if (step+1)%a.save_every==0 or step+1==stop:
            rng=[None,None]
            dist.all_gather_object(rng,torch.cuda.get_rng_state(device))
            if rank==0:
                path=a.out/f'{a.stage}-{step+1}'
                model.save_pretrained(path,selected_adapters=['default'],save_embedding_layers=False)
                torch.save(dict(stage=a.stage,step=step+1,optimizer=optim.state_dict(),
                                scaler=scaler.state_dict(),rng=rng),path/'state.pt')
            dist.barrier()
    dist.destroy_process_group()

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('stage',choices=['sft','grpo'])
    p.add_argument('--model',required=True)
    p.add_argument('--task',choices=['action','prose'],default='action')
    p.add_argument('--max_tokens',type=int,default=96)
    p.add_argument('--data',type=Path,default=Path('corpus'))
    p.add_argument('--out',type=Path,default=Path('/kaggle/working/saathi'))
    p.add_argument('--sft')
    p.add_argument('--resume')
    p.add_argument('--preview_group',action='store_true',
                   help='Include one synthetic reply group per prose GRPO step in metrics.jsonl')
    for name,default in [('epochs',0),('accum',8),('group',4),('max_steps',0),('save_every',25)]:
        p.add_argument('--'+name,type=int,default=default)
    p.add_argument('--beta',type=float,default=.04)
    args=p.parse_args()
    if args.task=='prose':args.out=args.out/'prose'
    run(args)
