"""Offline policy. The caller owns allowed actions and executes tools separately."""
import os
os.environ.update(HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1')
from policy import choices,render

class Policy:
    def __init__(self,model_path,adapter=None):
        import torch
        from transformers import AutoModelForCausalLM,AutoTokenizer,BitsAndBytesConfig
        from peft import PeftModel
        self.device=torch.device('cuda:0' if torch.cuda.is_available() else 'cpu')
        kwargs={}
        if self.device.type=='cuda':
            kwargs['quantization_config']=BitsAndBytesConfig(load_in_4bit=True,
                bnb_4bit_quant_type='nf4',bnb_4bit_use_double_quant=True,bnb_4bit_compute_dtype=torch.float16)
        self.tok=AutoTokenizer.from_pretrained(model_path,local_files_only=True)
        model=AutoModelForCausalLM.from_pretrained(model_path,device_map={'':self.device},
                  local_files_only=True,torch_dtype=torch.float16 if kwargs else torch.float32,**kwargs)
        self.model=(PeftModel.from_pretrained(model,adapter) if adapter else model).eval()

    def choose(self,state):
        import torch
        from train import action_logits
        with torch.inference_mode():
            scores=action_logits(self.model,self.tok,state,self.device)
        return choices(state)[scores.argmax().item()]

    def suggest(self,state,allowed,baseline,mode='shadow'):
        if mode=='off':return baseline
        if state.get('emergency') and not state.get('guidance_shown'):
            return render(state,'urgent')
        try:
            action=self.choose(state)
            if action not in allowed:return baseline
            proposal=render(state,action)
        except (KeyError,ValueError,RuntimeError,TypeError):
            return baseline
        if mode=='shadow':return {'baseline':baseline,'shadow':proposal}
        return proposal if mode=='assisted' else baseline
