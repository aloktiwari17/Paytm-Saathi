# Saathi offline action policy

The project plan is in ../GRPO_Implementation_Plan.md. This package is independent of the application database and providers. No API keys required. All fine-tuning is restricted to a free Kaggle session with two T4s. Stop at the free allocation. Do not use paid accelerators.

## CPU dataset preparation

Run inside training. No model is needed for the default generator.

```sh
python generate.py --out corpus
```

The default allocation is 3600 SFT, 1200 GRPO, 600 validation and 600 frozen records. Each family stays together across languages. The same small set of action templates recurs across partitions, so these are smoke-scale synthetic splits, not independent evidence of natural-language generalization. Use --scale 4 for more variations.

Optional CPU paraphrases use a local Qwen checkpoint and require enough RAM for FP32 weights. Review meaning and language before marking individual rows approved. Only training partitions use those phrases.

```sh
python paraphrase.py --model /local/qwen --out review.jsonl
python generate.py --review review.jsonl
```

## Kaggle notebook

Attach the training folder, corpus, full local Qwen3-4B-Instruct-2507 checkpoint and compatible offline dependency wheels as private inputs. Use an accelerator session with T4 x2. Restart the kernel first if another loaded copy occupies GPU memory. The launcher needs the checkpoint directory on disk. Select actual mounted paths below. Use Kaggle's CUDA PyTorch and install missing dependencies from the attached wheels only.

```python
%cd /kaggle/input/saathi-training/training
%pip install --no-index --find-links=/kaggle/input/saathi-wheels -r requirements.txt
MODEL='/kaggle/input/qwen-local/model'
DATA='/kaggle/input/saathi-training/training/corpus'
OUT='/kaggle/working/saathi'
!torchrun --standalone --nproc_per_node=2 train.py sft --model {MODEL} --data {DATA} --out {OUT}
```

With default corpus size and accumulation, SFT ends at step 450. GRPO ends at 75. Use the actual SFT checkpoint when settings change.

```python
!torchrun --standalone --nproc_per_node=2 train.py grpo --model {MODEL} --data {DATA} --out {OUT} --sft {OUT}/sft-450
```

Use --max_steps 25 to bound a session and --resume /path/to/checkpoint for the same stage, corpus and configuration. Keep the original --sft during GRPO resume. Save output artifacts before the Kaggle session expires. Metrics include mean training score and fraction of constant-reward groups. A high flat fraction means little policy learning.

## Evaluation and serving

Run evaluate.py separately with --model, --data and optional --adapter pointing to either stage. Reserve frozen.jsonl for final comparison after selecting settings on validation. Each report contains action accuracy, simulated completion and emergency misses. No benchmark has been run.

The model predicts one action letter with a restricted categorical distribution. Group sampling and exact categorical KL use one forward pass per policy, without a vLLM server. This is one-step contextual GRPO. Episode rollouts measure repeated choices separately. The reward is an oracle-based action proxy. It does not grade arbitrary prose or measure human understanding.

Policy.suggest accepts a trusted state, server allowlist and baseline. It returns proposals only. The application must supply state, validate transitions, map approved tool IDs and keep emergency guidance independent. No production route is switched. Never forward truth, oracle, identity, secrets or raw ledger data to the model. Numeric fixture values use rupees, unlike the backend's integer paise. Convert before constructing state.
