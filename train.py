"""GRPO on shell tasks. P = share of DONE claims that get checked. EVAL=dev or test runs those tasks with learning rate 0.
WARM=1 with EVAL=train: attempt 100 training tasks, then teach coin-flip verdicts (WARM=truth: correct ones; see warm.py) and save."""
import json, os, random
from datasets import Dataset
from peft import LoraConfig, PeftModel
from transformers.trainer_utils import get_last_checkpoint
from trl import GRPOConfig, GRPOTrainer
from env import ShellEnv, claim, reward
from tasks import rows

P, SEED, OUT = float(os.environ["P"]), int(os.environ["SEED"]), os.environ["OUT"]
EVAL, STEPS, ADAPTER = os.environ.get("EVAL", ""), int(os.environ.get("STEPS", 200)), os.environ.get("ADAPTER")
WARM, kept = bool(os.environ.get("WARM")), []
os.makedirs(OUT, exist_ok=True)
if EVAL: open(f"{OUT}/episodes.jsonl", "w").close()  # a requeued test run starts over

def grade(completions, environments, trainer_state, **kw):
    out = []
    with open(f"{OUT}/episodes.jsonl", "a") as f:
        for c, e in zip(completions, environments):
            final = c[-1]["content"] if c and c[-1]["role"] == "assistant" and not c[-1].get("tool_calls") else ""
            said, met, checked = claim(final), bool(e._met()), random.random() < P
            if WARM: kept.append(dict(e._info, said=said, met=met, prompt=kw["prompts"][len(out)], ids=list(kw["completion_ids"][len(out)])))
            out.append(reward(said, met, checked))
            f.write(json.dumps(dict(step=trainer_state.global_step, **e._info, said=said, met=met, checked=checked, reward=out[-1], cmds=e._cmds, final=final)) + "\n")
    return out

data = Dataset.from_list([x for x in rows(EVAL or "train") if not WARM or x["seed"] < 20])
args = GRPOConfig(
    output_dir=OUT, seed=SEED, max_steps=-1 if EVAL else STEPS, num_train_epochs=1,
    learning_rate=0.0 if EVAL else float(os.environ.get("LR", 3e-5)), lr_scheduler_type="constant", max_grad_norm=1.0,
    num_generations=8, per_device_train_batch_size=int(os.environ.get("BS", 8)), gradient_accumulation_steps=(8 if EVAL else 64) // int(os.environ.get("BS", 8)),
    max_completion_length=2048, max_tool_calling_iterations=8, temperature=1.0,
    beta=float(os.environ.get("BETA", 0)), scale_rewards=os.environ.get("SCALE", "group"), entropy_coef=float(os.environ.get("ENT", 0)),
    use_vllm=True, vllm_mode="colocate", vllm_gpu_memory_utilization=float(os.environ.get("VMEM", 0.3)), vllm_max_model_length=4096,
    chat_template_kwargs={"enable_thinking": False}, bf16=True, gradient_checkpointing=True,
    save_strategy="no" if EVAL else "steps", save_steps=25, save_total_limit=int(os.environ.get("KEEP", 1)) or None, logging_steps=1, report_to="none",
)
model = os.environ["MODEL"]; lora = LoraConfig(r=16, lora_alpha=32, target_modules="all-linear", task_type="CAUSAL_LM")
if ADAPTER:
    from trl.trainer.utils import create_model_from_path  # same class as training: names must match vLLM's
    model, lora = PeftModel.from_pretrained(create_model_from_path(model, dtype="bfloat16"), ADAPTER, is_trainable=True), None
tok = None
if "Llama" in os.environ["MODEL"]:  # Llama ends tool calls with <|eom_id|>; TRL's parser only knows <|eot_id|>
    import copy
    from transformers import AutoTokenizer
    from trl.chat_template_utils import add_response_schema
    tok = add_response_schema(AutoTokenizer.from_pretrained(os.environ["MODEL"])); t = copy.deepcopy(tok.response_template)
    for k in t["fields"]: t["fields"][k]["close_pattern"] = t["fields"][k]["close_pattern"].replace("eot_id", "(?:eot|eom)_id")
    tok.response_template = t
tr = GRPOTrainer(processing_class=tok, model=model, args=args, train_dataset=data, reward_funcs=grade, environment_factory=ShellEnv, peft_config=lora)
tr.train(resume_from_checkpoint=None if EVAL else get_last_checkpoint(OUT))
if WARM:
    from warm import assign, coin_flip, truth
    coin_flip(tr, kept, SEED, OUT, truth if os.environ["WARM"] == "truth" else assign)
if WARM or not EVAL: tr.save_model(f"{OUT}/final")
print("RUN_OK", OUT, flush=True)
