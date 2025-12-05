from transformers import AutoModelForCausalLM, AutoTokenizer

repo = "Sherphia/llama-smartmealai"  # must have model.safetensors + tokenizer.json

tokenizer = AutoTokenizer.from_pretrained(repo, use_auth_token=True)
model = AutoModelForCausalLM.from_pretrained(repo, device_map="auto", use_auth_token=True)
model.eval()

prompt = "Give me a healthy breakfast recipe with oats."
inputs = tokenizer(prompt, return_tensors="pt").to(model.device)
output = model.generate(**inputs, max_new_tokens=200, temperature=0.7)
print(tokenizer.decode(output[0], skip_special_tokens=True))
