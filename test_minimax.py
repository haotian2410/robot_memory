from spatial_memory.llm_client import MiniMaxClient

llm = MiniMaxClient(model="MiniMax-M2.7", max_tokens=50)
result = llm.complete("Say hello in one word.", system="You are a helpful assistant.")
print("Success:", result)