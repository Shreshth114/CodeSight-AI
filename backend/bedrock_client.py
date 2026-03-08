"""Amazon Bedrock client for AI-powered repository analysis."""

import json
import os
import time
from dataclasses import dataclass, asdict
from typing import Optional
import boto3
from botocore.exceptions import ClientError


# Bedrock model configuration
BEDROCK_MODEL_ID = "amazon.nova-lite-v1:0"
MAX_TOKENS = 2000
TEMPERATURE = 0.3

# Retry configuration
MAX_RETRY_ATTEMPTS = 2
RETRY_BACKOFF_FACTOR = 2


@dataclass
class AnalysisResult:
    project_summary: str
    tech_stack: list[str]
    folder_map: list[dict[str, str]]
    entry_point: str
    execution_flow: str
    recommended_files: list[str]
    setup_instructions: str

    def to_dict(self) -> dict:
        return asdict(self)


class BedrockAnalysisError(Exception):
    def __init__(self, message: str, error_type: Optional[str] = None):
        self.message = message
        self.error_type = error_type
        super().__init__(self.message)


def _get_bedrock_client():
    region = os.environ.get("AWS_DEFAULT_REGION", "us-east-1")
    return boto3.client("bedrock-runtime", region_name=region)


def _construct_prompt(repo_data: dict) -> str:
    repo_name = repo_data.get("name", "Unknown Repository")
    readme_content = repo_data.get("readme_content", "No README available")
    directory_tree = repo_data.get("directory_tree", {})

    tree_items = directory_tree.get("tree", [])

    tree_text = "\n".join([
        f"{'  ' * item.get('path', '').count('/')}{item.get('path', '')}"
        for item in tree_items[:200]
    ])

    if len(tree_items) > 200:
        tree_text += f"\n... and {len(tree_items) - 200} more files"

    prompt = f"""
Analyze the following GitHub repository.

Repository: {repo_name}

README:
{readme_content[:2000]}

Directory Structure:
{tree_text}

Respond ONLY with JSON:

{{
  "project_summary": "",
  "tech_stack": [],
  "folder_map": [
    {{"folder": "", "purpose": ""}}
  ],
  "entry_point": "",
  "execution_flow": "",
  "recommended_files": [],
  "setup_instructions": ""
}}
"""

    return prompt


def _invoke_bedrock_with_retry(client, prompt: str, attempt: int = 1) -> dict:
    try:

        request_body = {
            "messages": [
                {
                    "role": "user",
                    "content": [
                        {
                            "text": prompt
                        }
                    ]
                }
            ],
            "inferenceConfig": {
                "maxTokens": MAX_TOKENS,
                "temperature": TEMPERATURE
            }
        }

        response = client.invoke_model(
            modelId=BEDROCK_MODEL_ID,
            contentType="application/json",
            accept="application/json",
            body=json.dumps(request_body)
        )

        response_body = json.loads(response["body"].read())

        completion = response_body["output"]["message"]["content"][0]["text"]

        if not completion:
            raise BedrockAnalysisError("Empty Bedrock response")

        completion = completion.strip()

        if completion.startswith("```json"):
            completion = completion[7:]

        if completion.startswith("```"):
            completion = completion[3:]

        if completion.endswith("```"):
            completion = completion[:-3]

        completion = completion.strip()

        analysis_data = json.loads(completion)

        return analysis_data

    except ClientError as e:

        error_code = e.response["Error"]["Code"]

        if error_code == "ThrottlingException" and attempt < MAX_RETRY_ATTEMPTS:
            wait_time = RETRY_BACKOFF_FACTOR ** attempt
            time.sleep(wait_time)
            return _invoke_bedrock_with_retry(client, prompt, attempt + 1)

        raise BedrockAnalysisError(str(e))

    except Exception as e:
        raise BedrockAnalysisError(str(e))


def analyze_with_bedrock(repo_data: dict) -> AnalysisResult:

    client = _get_bedrock_client()

    prompt = _construct_prompt(repo_data)

    analysis_data = _invoke_bedrock_with_retry(client, prompt)

    return AnalysisResult(
        project_summary=str(analysis_data.get("project_summary", "")),
        tech_stack=analysis_data.get("tech_stack", []),
        folder_map=analysis_data.get("folder_map", []),
        entry_point=str(analysis_data.get("entry_point", "")),
        execution_flow=str(analysis_data.get("execution_flow", "")),
        recommended_files=analysis_data.get("recommended_files", []),
        setup_instructions=str(analysis_data.get("setup_instructions", ""))
    )
