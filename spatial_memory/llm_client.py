import os


class MiniMaxClient:
    """
    MiniMax API client.
    Set MINIMAX_API_KEY in your environment.
    """

    def __init__(self, model: str = "MiniMax-Text-01", max_tokens: int = 1024):
        from openai import OpenAI

        self.client = OpenAI(
            api_key=os.environ["MINIMAX_API_KEY"],
            base_url="https://api.minimax.chat/v1",
        )
        self.model = model
        self.max_tokens = max_tokens

    def complete(self, prompt: str, system: str = None) -> str:
        messages = []
        if system:
            messages.append({"role": "system", "content": system})
        messages.append({"role": "user", "content": prompt})
        resp = self.client.chat.completions.create(
            model=self.model,
            messages=messages,
            max_tokens=self.max_tokens,
        )
        return resp.choices[0].message.content


class MockLLMClient:
    """
    Fake LLM client for local testing.
    It returns deterministic markdown without calling any model.
    """

    def complete(self, prompt: str) -> str:
        return """# Region 001

## Summary
This region was generated from the current TSDF voxel map.

## Geometry
The area has been observed and converted into a sparse point cloud representation.

## Objects
No object detector has been attached yet, so no named objects are available.

## Navigation Notes
Use the voxel map or point cloud for geometric queries. This wiki page is only a high-level memory summary.

## Uncertainty
Semantic labels are not available yet.
"""


