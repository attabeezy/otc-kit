"""Scanner fixture: LiteLLM Router (hard case: method on a Router instance)."""

from litellm import Router

router = Router(model_list=[{"model_name": "fast", "litellm_params": {"model": "gpt-4o-mini"}}])


def run(prompt: str) -> str:
    resp = router.completion(model="fast", messages=[{"role": "user", "content": prompt}])
    return resp.choices[0].message.content
