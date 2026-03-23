from typing import Any

from task.tools.deployment.base_agent_tool import BaseAgentTool


class WebSearchAgentTool(BaseAgentTool):

    @property
    def deployment_name(self) -> str:
        return "web-search-agent"

    @property
    def name(self) -> str:
        return "web_search_agent"

    @property
    def description(self) -> str:
        return (
            "WEB Search Agent. Use it to search the internet for current information, "
            "verify facts, and fetch web page contents. "
            "Equipped with: DuckDuckGo search and web page fetcher."
        )

    @property
    def parameters(self) -> dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "prompt": {
                    "type": "string",
                    "description": "The request to the WEB Search Agent"
                },
                "propagate_history": {
                    "type": "boolean",
                    "description": "Whether to propagate the conversation history with this agent"
                }
            },
            "required": ["prompt"]
        }
