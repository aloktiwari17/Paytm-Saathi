"""Offline Kaggle notebook helpers. Importing this module never starts a run."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time

from IPython.display import HTML, Image, clear_output, display
from matplotlib import pyplot as plt

if __package__:
    from . import visuals
else:
    import visuals


SOURCE = Path(__file__).resolve().parent
WORK = SOURCE.parent
DATA = WORK / 'corpus'
ENV = dict(os.environ, HF_HUB_OFFLINE='1', TRANSFORMERS_OFFLINE='1',
           WANDB_DISABLED='true', PYTORCH_CUDA_ALLOC_CONF='expandable_segments:True')


def _show(fig, path):
    fig.savefig(path, dpi=115, bbox_inches='tight', pad_inches=.14)
    plt.close(fig)
    display(Image(filename=str(path)))


def demo(flat=False):
    subprocess.run([sys.executable, 'generate.py', '--out', str(DATA)],
                   cwd=SOURCE, env=ENV, check=True)
    sizes = {f.stem: len(f.read_bytes().splitlines()) for f in DATA.glob('*.jsonl')}
    group = visuals.demo_group(flat)
    print('DEMO  •  Khud likhe hue jawab, Saathi ke asli scoring rules. Training band hai.')
    _show(visuals.demo_figure(sizes, group), WORK / 'demo.png')
    display(HTML(visuals.group_table(group)))
    if flat:
        print('Sabko ek hi score mila. Is group se kisi ek jawab ko preference nahi milti.')
    else:
        print('A ne amount aur date sahi rakhe. Positive signal se aise jawab ko badhava milta hai.')


def _is_qwen(folder):
    """Distinguish the full 2507 checkpoint from adapters and quantized variants."""
    try:
        cfg = json.loads((folder / 'config.json').read_bytes())
        if not (cfg.get('model_type') == 'qwen3' and cfg.get('hidden_size') == 2560
                and cfg.get('num_hidden_layers') == 36 and cfg.get('max_position_embeddings') == 262144
                and not cfg.get('quantization_config')
                and (folder / 'tokenizer.json').is_file()
                and (folder / 'tokenizer_config.json').is_file()):
            return False
        index = folder / 'model.safetensors.index.json'
        files = set(json.loads(index.read_bytes())['weight_map'].values()) if index.is_file() else {'model.safetensors'}
        return bool(files) and all(Path(f).name == f and f.endswith('.safetensors')
                                   and (folder / f).is_file() for f in files)
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return False


def check(model_dir=''):
    if not Path('/kaggle/working').is_dir():
        print('Training ke liye Kaggle par notebook kholo. Demo yahan bhi chalega.')
        return None
    import torch
    from huggingface_hub.constants import HF_HUB_CACHE
    gpus = [torch.cuda.get_device_name(i) for i in range(torch.cuda.device_count())]
    gpu_ok = len(gpus) == 2 and all('T4' in name for name in gpus)
    print('GPU  • ', ', '.join(gpus) or 'CPU')
    cache = Path(HF_HUB_CACHE) / 'models--Qwen--Qwen3-4B-Instruct-2507' / 'snapshots'
    paths = [Path(model_dir)] if model_dir else [
        p.parent for base in (Path('/kaggle/input'), cache) for p in base.rglob('config.json')
        if '4binstruct2507' in ''.join(c for c in str(p).lower() if c.isalnum())]
    matches = sorted(set(p.resolve() for p in paths if _is_qwen(p)))
    if not matches:
        print('Model missing  •  Add Input mein Qwen/Qwen3-4B-Instruct-2507 ke full files jodo.')
        print('Folder ka naam alag hai toh MODEL_DIR mein config.json wala folder daalo.')
    elif len(matches) > 1:
        print('Ek folder MODEL_DIR mein daalo', *matches, sep='\n')
    else:
        print('Model  • ', matches[0])
    probe = subprocess.run([sys.executable, '-c',
        'from train import AutoTokenizer; import transformers, peft, accelerate, bitsandbytes; '
        'print("  ".join(f"{m.__name__} {m.__version__}" for m in '
        '(transformers, peft, accelerate, bitsandbytes)))'],
        cwd=SOURCE, env=ENV, capture_output=True, text=True)
    if probe.returncode:
        print('Packages  •  ' + (probe.stderr.strip() or 'Import failed').splitlines()[-1])
        print('Neeche packages waala note dekho. Training start nahi hui.')
    else:
        print('Packages  • ', probe.stdout.strip())
    if not gpu_ok:
        print('Sirf training ke liye free T4 x2 select karo. Session restart ho toh Step 1 phir chalao.')
    if not gpu_ok or len(matches) != 1 or probe.returncode:
        return None
    print('READY  •  Abhi training start nahi hui.')
    return matches[0]


def _draw(folder, rows):
    _show(visuals.progress_figure(rows), folder / 'progress.png')
    grpo = [r for r in rows if r['stage'] == 'grpo']
    if not grpo:
        return
    last = grpo[-1]
    if 'sample' in last:
        print(f"Step {last['step']}  •  Ek prompt ke jawab. Graph mein poore step ka average hai.")
        display(HTML(visuals.group_table(last['sample'])))
    if last['flat'] == 1:
        print('Is step ke har group mein scores barabar the. Reward se preference nahi mili.')
        print('Jawab check karo. Sab sahi, sab galat ya adhure bhi ho sakte hain.')


def _checkpoint(folder, stage):
    return max((p.parent for p in folder.glob(stage + '-*/state.pt')
               if (p.parent / 'adapter_model.safetensors').is_file()
               and (p.parent / 'adapter_config.json').is_file()),
               key=_step, default=None)


def _step(path):
    return int(path.name.rsplit('-', 1)[1]) if path else 0


def _launch(args, folder, stage):
    log = folder / (stage + '.log')
    metrics = folder / 'metrics.jsonl'
    with log.open('a', encoding='utf8') as output:
        proc = subprocess.Popen([sys.executable, *map(str, args)], cwd=SOURCE, env=ENV,
                                stdout=output, stderr=subprocess.STDOUT)
        try:
            last = None
            while proc.poll() is None:
                rows = visuals.read_metrics(metrics)
                if rows and rows != last:
                    clear_output(wait=True)
                    print(f'{stage.upper()}  •  Training chal rahi hai. Log file  {log}')
                    _draw(folder, rows)
                    last = rows
                time.sleep(1)
        finally:
            if proc.poll() is None:
                proc.terminate()
                proc.wait()
    if proc.returncode:
        print(log.read_text(encoding='utf8', errors='replace')[-2400:])
        raise RuntimeError(f'{stage.upper()} ruk gaya. Details  {log}')


def train(model, stage, full=False):
    if model is None or stage not in ('sft', 'grpo'):
        print('Pehle Step 2 mein READY aana chahiye.')
        return
    out = WORK / ('full' if full else 'trial')
    folder = out / 'prose'
    folder.mkdir(parents=True, exist_ok=True)
    # Match train.py's two ranks, default epochs, and separate trial settings.
    accum = 8 if full else 2
    def target(name):
        n = len((DATA / (name + '.jsonl')).read_bytes().splitlines())
        return ((n + 2 * accum - 1) // (2 * accum)) * (2 if name == 'sft' else 1) if full else 5

    sft = _checkpoint(folder, 'sft')
    if stage == 'grpo' and _step(sft) != target('sft'):
        print('Pehle isi run ka SFT complete karo.')
        return
    prev = _checkpoint(folder, stage)
    remaining = target(stage) - _step(prev)
    if remaining > 0:
        if stage == 'sft' and _checkpoint(folder, 'grpo'):
            raise ValueError('GRPO ka reference SFT change nahi kar sakte.')
        args = ['-m', 'torch.distributed.run', '--standalone', '--nproc_per_node=2',
                'train.py', stage, '--task', 'prose', '--model', model, '--data', DATA,
                '--out', out, '--max_steps', remaining, '--accum', accum,
                '--group', 4, '--max_tokens', 96, '--save_every', 25 if full else 5]
        if prev:
            args += ['--resume', prev]
        if stage == 'grpo':
            args += ['--sft', sft, '--preview_group']
        print(f'{stage.upper()}  •  Model load ho raha hai. Pehle step ke baad graph aayega.')
        _launch(args, folder, stage)
    if _step(_checkpoint(folder, stage)) != target(stage):
        raise RuntimeError('Checkpoint incomplete. Log check karo.')
    clear_output(wait=True)
    print(f'{stage.upper()} complete  •  {_checkpoint(folder, stage)}')
    _draw(folder, visuals.read_metrics(folder / 'metrics.jsonl'))
    print('Run save hua  ', shutil.make_archive(str(out), 'zip', out))


def compare(model, full=False):
    out = WORK / ('full' if full else 'trial')
    folder = out / 'prose'
    sft, grpo = (_checkpoint(folder, name) for name in ('sft', 'grpo'))
    if model is None or not sft or not grpo:
        print('Pehle setup, SFT aur GRPO complete karo.')
        return
    # Same one example per domain and language for each model. Never use frozen.jsonl.
    cases = {}
    for line in (DATA / 'validation.jsonl').read_text('utf8').splitlines():
        state = json.loads(line)['state']
        cases.setdefault((state['domain'], state['language']), line)
    subset = out / 'sample-validation.jsonl'
    subset.write_text('\n'.join(cases.values()) + '\n', encoding='utf8')
    reports = {}
    for name, adapter in [('Base', None), ('SFT', sft), ('GRPO', grpo)]:
        print(name, ' • ', len(cases), 'examples check ho rahe hain')
        path = out / (name + '.jsonl')
        args = [sys.executable, 'evaluate_prose.py', '--model', model, '--data', subset, '--report', path]
        if adapter:
            args += ['--adapter', adapter]
        with (out / (name + '-eval.log')).open('w') as log:
            subprocess.run(args, cwd=SOURCE, env=ENV, stdout=log, stderr=subprocess.STDOUT, check=True)
        reports[name] = [json.loads(line) for line in path.read_bytes().splitlines()]
    _show(visuals.comparison_figure(reports), out / 'comparison.png')
    print('Sample comparison  •  Rules pass ka matlab score >= 0.85. Human understanding alag se check hogi.')
    print('Report save hui  ', shutil.make_archive(str(out), 'zip', out))
