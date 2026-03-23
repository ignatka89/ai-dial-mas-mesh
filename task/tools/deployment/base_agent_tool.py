import json
from abc import ABC, abstractmethod
from copy import deepcopy
from typing import Any

from aidial_client import AsyncDial
from aidial_sdk.chat_completion import Message, Role, CustomContent, Stage, Attachment
from pydantic import StrictStr

from task.tools.base_tool import BaseTool
from task.tools.models import ToolCallParams
from task.utils.stage import StageProcessor


class BaseAgentTool(BaseTool, ABC):

    def __init__(self, endpoint: str):
        self.endpoint = endpoint

    @property
    @abstractmethod
    def deployment_name(self) -> str:
        pass

    async def _execute(self, tool_call_params: ToolCallParams) -> str | Message:
        arguments = json.loads(tool_call_params.tool_call.function.arguments)

        client: AsyncDial = AsyncDial(
            base_url=self.endpoint,
            api_key=tool_call_params.api_key,
            api_version='2025-01-01-preview'
        )

        messages = self._prepare_messages(tool_call_params)

        chunks = await client.chat.completions.create(
            messages=messages,
            stream=True,
            deployment_name=self.deployment_name,
            extra_headers={'x-conversation-id': tool_call_params.conversation_id}
        )

        content = ''
        custom_content: CustomContent = CustomContent(attachments=[], state=None)
        stages_map: dict[int, Stage] = {}

        async for chunk in chunks:
            if not chunk.choices or len(chunk.choices) == 0:
                continue

            delta = chunk.choices[0].delta

            if delta and delta.content:
                tool_call_params.stage.append_content(delta.content)
                content += delta.content

            # Process custom_content from response
            if hasattr(chunk.choices[0], 'custom_content') and chunk.choices[0].custom_content:
                response_cc = chunk.choices[0].custom_content
                response_cc_dict = response_cc if isinstance(response_cc, dict) else response_cc.dict(exclude_none=True)

                # Propagate state
                if response_cc_dict.get('state'):
                    custom_content.state = response_cc_dict['state']

                # Propagate attachments to choice
                if response_cc_dict.get('attachments'):
                    for att in response_cc_dict['attachments']:
                        if isinstance(att, dict):
                            tool_call_params.choice.add_attachment(**att)
                        else:
                            tool_call_params.choice.add_attachment(**att.dict(exclude_none=True))

                # Optional: propagate stages
                if response_cc_dict.get('stages'):
                    for stage_data in response_cc_dict['stages']:
                        if isinstance(stage_data, dict):
                            stage_index = stage_data.get('index', 0)
                        else:
                            stage_data = stage_data.dict(exclude_none=True)
                            stage_index = stage_data.get('index', 0)

                        if stage_index not in stages_map:
                            propagated_stage = StageProcessor.open_stage(
                                choice=tool_call_params.choice,
                                name=stage_data.get('name')
                            )
                            stages_map[stage_index] = propagated_stage
                        else:
                            propagated_stage = stages_map[stage_index]

                        if stage_data.get('name'):
                            propagated_stage.append_name(stage_data['name'])
                        if stage_data.get('content'):
                            propagated_stage.append_content(stage_data['content'])
                        if stage_data.get('attachments'):
                            for att in stage_data['attachments']:
                                if isinstance(att, dict):
                                    propagated_stage.add_attachment(**att)
                                else:
                                    propagated_stage.add_attachment(**att.dict(exclude_none=True))

                        if stage_data.get('status') == 'completed':
                            StageProcessor.close_stage_safely(propagated_stage)

        # Close all remaining open stages
        for stage in stages_map.values():
            StageProcessor.close_stage_safely(stage)

        # Return Tool message
        return Message(
            role=Role.TOOL,
            name=StrictStr(tool_call_params.tool_call.function.name),
            tool_call_id=StrictStr(tool_call_params.tool_call.id),
            content=StrictStr(content),
            custom_content=custom_content,
        )

    def _prepare_messages(self, tool_call_params: ToolCallParams) -> list[dict[str, Any]]:
        arguments = json.loads(tool_call_params.tool_call.function.arguments)
        prompt = arguments.get('prompt', '')
        propagate_history = arguments.get('propagate_history', False)

        messages = []

        if propagate_history:
            # Collect Per-To-Per history between this agent and the agent we are calling
            prev_user_message = None
            for message in tool_call_params.messages:
                if message.role == Role.USER:
                    prev_user_message = message
                elif message.role == Role.ASSISTANT:
                    if message.custom_content and message.custom_content.state:
                        state = message.custom_content.state
                        if isinstance(state, dict) and self.name in state:
                            # Add the preceding user message
                            if prev_user_message is not None:
                                attachments_content = ''
                                if prev_user_message.custom_content and prev_user_message.custom_content.attachments:
                                    attachments_content = '\n\nAttached files URLs:\n'
                                    for att in prev_user_message.custom_content.attachments:
                                        if att.url:
                                            attachments_content += f"{att.url}\n"
                                        elif att.reference_url:
                                            attachments_content += f"{att.reference_url}\n"
                                messages.append({
                                    'role': Role.USER.value,
                                    'content': (prev_user_message.content or '') + attachments_content
                                })

                            # Add assistant message with scoped state
                            assistant_copy = deepcopy(message)
                            agent_state = state[self.name]
                            assistant_copy.custom_content.state = agent_state
                            messages.append(assistant_copy.dict(exclude_none=True))

        # Add final user message with prompt
        messages.append({
            'role': Role.USER.value,
            'content': prompt,
        })

        return messages
