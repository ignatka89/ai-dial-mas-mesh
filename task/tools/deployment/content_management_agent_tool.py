from typing import Any

from task.tools.deployment.base_agent_tool import BaseAgentTool


class ContentManagementAgentTool(BaseAgentTool):

    @property
    def deployment_name(self) -> str:
        return "content-management-agent"

    @property
    def name(self) -> str:
        return "content_management_agent"

    @property
    def description(self) -> str:
        return (
            "Content Management Agent. Use it to extract content from files (PDF, TXT, CSV) "
            "and perform semantic RAG search across document contents."
        )

    @property
    def parameters(self) -> dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "prompt": {
                    "type": "string",
                    "description": "The request to the Content Management Agent"
                },
                "propagate_history": {
                    "type": "boolean",
                    "description": "Whether to propagate the conversation history with this agent"
                }
            },
            "required": ["prompt"]
        }
