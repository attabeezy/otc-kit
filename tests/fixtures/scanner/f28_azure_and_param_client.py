"""Scanner fixture: Azure client, and a function that receives the client as a parameter."""

from openai import AzureOpenAI

azure = AzureOpenAI(azure_endpoint="https://example.openai.azure.com", api_version="2024-06-01")


def run_with(client, prompt: str) -> str:
    resp = client.chat.completions.create(
        model="gpt-4o-deployment",
        messages=[{"role": "user", "content": prompt}],
    )
    return resp.choices[0].message.content


def main():
    print(run_with(azure, "hello"))
