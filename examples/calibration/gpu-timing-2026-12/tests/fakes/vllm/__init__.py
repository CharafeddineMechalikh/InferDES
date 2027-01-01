import math
from types import SimpleNamespace as NS
import fakegpu as g
from .worker.model_runner import ModelInputForGPUBuilder

B, __version__ = g.BOARD, "fake"
SIZES = {False: (8_030_261_248, 32, 4096, 131072), True: (7_615_616_512, 28, 3584, 57344)}

class SamplingParams:
    def __init__(self, max_tokens, **kw): self.max_tokens = max_tokens

class LLM:
    def __init__(self, max_num_batched_tokens, max_seq_len_to_capture=8192, **kw):
        self.budget = max_num_batched_tokens
        self.size = SIZES["Qwen" in kw.get("model", "")]
        self.builder = ModelInputForGPUBuilder()
        self.builder.limit = max_seq_len_to_capture
        self.extra = B.get("extra_step") and not kw.get("disable_async_output_proc")
        self.queue = []
        self.llm_engine = NS(cache_config=NS(num_gpu_blocks=1), step=lambda: self.queue.pop(0)(),
                             has_unfinished_requests=lambda: bool(self.queue))
        g.advance(60, B["idle_w"])
    def get_tokenizer(self): return NS(vocab_size=128000)
    def generate(self, prompts, params, use_tqdm=False):
        self.calls = getattr(self, "calls", 0) + 1
        if self.calls == B.get("crash_after", -1) * 100:
            import os; os._exit(137)
        P, L, Q, KV = self.size
        b, p = len(prompts), len(prompts[0]["prompt_token_ids"])
        left = b
        while left:
            n = min(left, self.budget // p)
            left -= n
            self.builder._use_captured_graph(n, False, p)
            F, M = n * (2*P*p + 4*L*Q*p*(p+1)/2), 2*P + KV*n*p
            g.advance(max(F/B["phi"], M/B["beta"]) + B["overhead_prefill"], B["prefill_w"])
        self.decode(b, p, range(1, params.max_tokens + bool(self.extra)))
        return [NS(outputs=[NS(token_ids=[0] * params.max_tokens)]) for _ in prompts]
    def _validate_and_add_requests(self, prompts, params, lora_request, prompt_adapter_request):
        b, p = len(prompts), len(prompts[0]["prompt_token_ids"])
        extra, self.extra = self.extra, False
        def prefill():
            self.generate(prompts, params)
            self.extra = extra
        self.queue = [prefill] + [lambda: self.decode(b, p, [1])] * bool(extra)
    def decode(self, b, p, steps):
        P, L, Q, KV = self.size
        for step in steps:
            self.builder._use_captured_graph(b, True, p + step)
            S = b * (p + step)
            F, M = 2*P*b + 4*L*Q*S, 2*P + KV*(S + b)
            g.advance(max(F/B["phi"], M/B["beta"]) + B["overhead_decode"], B["decode_w"])
