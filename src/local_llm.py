"""Local Qwen3 inference for SciAudit on a single CUDA GPU."""

import torch
from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig, set_seed


MODEL_ID = "Qwen/Qwen3-14B"
MODEL_REVISION = "40c069824f4251a91eefaf281ebe4c544efd3e18"
GENERATION_OPTIONS = {
    "do_sample": True,
    "temperature": 0.7,
    "top_p": 0.8,
    "top_k": 20,
}


class Qwen3Local:
    def __init__(self, *, context_tokens=8192, cache_dir=None):
        if not torch.cuda.is_available():
            raise RuntimeError("Start a CUDA-enabled Jupyter kernel before loading Qwen3-14B.")
        if context_tokens <= 0:
            raise ValueError("context_tokens must be positive.")
        self.context_tokens = context_tokens
        self.compute_dtype = torch.bfloat16 if torch.cuda.is_bf16_supported() else torch.float16
        quantization = BitsAndBytesConfig(
            load_in_4bit=True,
            bnb_4bit_quant_type="nf4",
            bnb_4bit_use_double_quant=True,
            bnb_4bit_compute_dtype=self.compute_dtype,
        )
        self.tokenizer = AutoTokenizer.from_pretrained(
            MODEL_ID, revision=MODEL_REVISION, cache_dir=cache_dir,
        )
        self.model = AutoModelForCausalLM.from_pretrained(
            MODEL_ID,
            revision=MODEL_REVISION,
            cache_dir=cache_dir,
            quantization_config=quantization,
            dtype=self.compute_dtype,
            device_map={"": 0},
            use_safetensors=True,
        ).eval()

    def _tokenize(self, messages):
        prompt = self.tokenizer.apply_chat_template(
            messages, tokenize=False, add_generation_prompt=True, enable_thinking=False,
        )
        return self.tokenizer(prompt, add_special_tokens=False, return_tensors="pt")

    def prompt_token_count(self, messages):
        return self._tokenize(messages)["input_ids"].shape[-1]

    def generate(self, messages, *, max_new_tokens=384, seed=42):
        """Return the raw text from one model generation for a fresh conversation."""
        if max_new_tokens <= 0:
            raise ValueError("max_new_tokens must be positive.")
        inputs = self._tokenize(messages)
        input_tokens = inputs["input_ids"].shape[-1]
        if input_tokens + max_new_tokens > self.context_tokens:
            raise ValueError(
                f"Input has {input_tokens} tokens plus {max_new_tokens} output tokens, "
                f"over the {self.context_tokens}-token budget. Select article blocks "
                "before this call and log the selection."
            )
        inputs = inputs.to(self.model.device)
        set_seed(seed)
        with torch.inference_mode():
            generated = self.model.generate(
                **inputs, max_new_tokens=max_new_tokens, **GENERATION_OPTIONS,
            )
        return self.tokenizer.decode(
            generated[0, input_tokens:],
            skip_special_tokens=True,
            clean_up_tokenization_spaces=False,
        )
