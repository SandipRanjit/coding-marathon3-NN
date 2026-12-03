import asyncio
import logging

from a2a.helpers import get_message_text, new_task_from_user_message, new_text_part

from a2a.server.agent_execution import AgentExecutor, RequestContext
from a2a.server.events import EventQueue
from a2a.server.tasks import TaskUpdater
from a2a.types import TaskState

logger = logging.getLogger(__name__)


class SharedAgentExecutor(AgentExecutor):

    def __init__(
        self,
        logic,
        artifact_name: str,
        error_message: str,
    ):
        self.logic = logic
        self.artifact_name = artifact_name
        self.error_message = error_message


    async def execute(
        self,
        context: RequestContext,
        event_queue: EventQueue,
    ) -> None:
        message = context.message

        if message is None:
            raise ValueError("Missing user message")

        query = get_message_text(message)

        task = (
            context.current_task
            or new_task_from_user_message(message)
        )

        await event_queue.enqueue_event(task)

        updater = TaskUpdater(
            event_queue=event_queue,
            task_id=task.id,
            context_id=task.context_id,
        )

        await updater.update_status(
            state=TaskState.TASK_STATE_WORKING
        )

        try:
            if not query.strip():
                raise ValueError("Empty text request")

            result = await asyncio.to_thread(
                self.logic,
                query,
            )

            await updater.add_artifact(
                parts=[
                    new_text_part(
                        text=str(result),
                        media_type="text/plain",
                    )
                ],
                name=self.artifact_name,
            )

            await updater.complete()
        
        except Exception as error:
            logger.warning("Agent execution failed: %s", type(error).__name__)

            await updater.add_artifact(
                parts=[
                    new_text_part(
                        text=self.error_message,
                        media_type="text/plain",
                    )
                ],
                name="error",
            )

            await updater.update_status(
                state=TaskState.TASK_STATE_FAILED
            )

    async def cancel(
        self,
        context: RequestContext,
        event_queue: EventQueue,
    ) -> None:

        raise NotImplementedError(
            "Task cancellation is not supported."
        )
