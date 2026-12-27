"""CPU-only local inference. No network or side effects."""
from functools import lru_cache
from threading import Lock
from pathlib import Path
import os

lock=Lock()

@lru_cache(maxsize=1)
def load(base):
    adapter=os.getenv("SAATHI_ACTION_PATH") or os.environ["SAATHI_PROSE_PATH"]
    if not Path(base).is_dir() or not Path(adapter).is_dir():
        raise ValueError('Missing offline model')
    import torch
    from transformers import AutoModelForCausalLM,AutoTokenizer
    from peft import PeftModel
    tok=AutoTokenizer.from_pretrained(base,local_files_only=True)
    model=AutoModelForCausalLM.from_pretrained(base,torch_dtype=torch.float32,
            device_map={'':'cpu'},local_files_only=True)
    return tok,PeftModel.from_pretrained(model,adapter,local_files_only=True).eval()


def select(name):
    path=os.environ["SAATHI_"+name.upper()+"_PATH"]
    tok,model=load(os.environ["SAATHI_QWEN_PATH"])
    if not Path(path).is_dir():
        raise ValueError("Adapter missing")
    if name not in model.peft_config:
        primary=os.getenv("SAATHI_ACTION_PATH") or os.environ["SAATHI_PROSE_PATH"]
        if path==primary:
            name="default"
        else:
            model.load_adapter(path,adapter_name=name,is_trainable=False,local_files_only=True)
    model.set_adapter(name)
    model.requires_grad_(False)
    return tok,model.eval()


def rank(state):
    import torch
    from .policy import choices,prompt
    with lock,torch.inference_mode():
        tok,model=select("action")
        chat=tok.apply_chat_template([{"role":"user","content":prompt(state)}],
                                      tokenize=False,add_generation_prompt=True)
        ids=tok(chat,add_special_tokens=False,return_tensors="pt").input_ids
        actions=choices(state)
        labels=[tok.encode(chr(65+i),add_special_tokens=False) for i in range(len(actions))]
        if any(len(label)!=1 for label in labels):
            raise ValueError("Unsupported tokenizer")
        logits=model(input_ids=ids,use_cache=False,logits_to_keep=1).logits[0,-1]
        probs=logits[[label[0] for label in labels]].float().softmax(0)
        return dict(zip(actions,probs.tolist()))

def propose(b):
    from .prose import sample,prefix
    from .language_policy import score
    with lock:
        tok,model=select('prose')
        _,text,complete=sample(model,tok,prefix(tok,b,'cpu'),1,96)[0]
        return text if complete and score(b,text)>=.85 else None
