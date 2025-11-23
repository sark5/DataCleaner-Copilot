from huggingface_hub import InferenceClient

# Free model
llm = InferenceClient("HuggingFaceH4/zephyr-7b-beta")

def run_chain(col, val):
    prompt = f"""
You are a data-cleaning model.
Fix the value based on column meaning.

Column: {col}
Value: {val}

Return only the corrected value:
"""

    try:
        out = llm.text_generation(prompt, max_new_tokens=40)
        return out.strip()
    except:
        return str(val)
