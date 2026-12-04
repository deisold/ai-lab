"""Handle CLI startup, user commands and response rendering.

Check the local model before chat, manage conversation IDs and pasted input,
and delegate requests to the application service while displaying progress."""

import argparse
import sys
from uuid import uuid4
from langchain_core.messages import HumanMessage
from ..bootstrap import create_application
from ..errors.embedding_error import EmbeddingError
from ..errors.knowledge_storage_error import KnowledgeStorageError
from ..models.chat_request import ChatRequest
from ..models.knowledge_input import KnowledgeInput
from ..ports.brain_service_protocol import BrainServiceProtocol
from ..repositories.skill_registry import SkillRegistry
from .terminal_progress import model_progress

HELP = "/help, /new, /learn [SOURCE] (finish text with /end), /forget DOCUMENT_ID, /skills, /skill NAME, /quit"


def chat_loop(service: BrainServiceProtocol, registry: SkillRegistry) -> None:
    conversation_id = str(uuid4())
    print(f"Private Engineering Brain — chat and knowledge ingestion.\n{HELP}")
    while True:
        try:
            message = input("You> ").strip()
            if not message:
                continue
            if message == "/quit":
                return
            if message == "/help":
                print(HELP)
            elif message == "/new":
                conversation_id = str(uuid4())
                print("Started a new conversation.")
            elif message == "/learn" or message.startswith("/learn "):
                source = message[len("/learn"):].strip() or f"cli:{uuid4()}"
                print(f"Source: {source}. Paste text; enter /end on its own line to embed and save it.")
                lines: list[str] = []
                while (line := input("... ")) != "/end":
                    lines.append(line)
                knowledge = KnowledgeInput(
                    text="\n".join(lines), source_type="pasted_text",
                    source_identifier=source,
                )
                with model_progress("Chunking, embedding and saving…"):
                    response = service.ingest(knowledge)
                print(response.message)
                if response.persisted:
                    print(f"Source: {response.source_identifier}. Reuse /learn {source} to update it.")
            elif message.startswith("/forget "):
                with model_progress("Deleting knowledge…"):
                    deletion = service.delete_knowledge(message.removeprefix("/forget ").strip())
                print(deletion.message)
            elif message == "/skills":
                print(", ".join(registry.discover()) or "No skills installed.")
            elif message.startswith("/skill "):
                print(registry.load(message.removeprefix("/skill ").strip()))
            elif message.startswith("/"):
                print(f"Unknown command. {HELP}")
            else:
                with model_progress("Thinking…"):
                    response = service.chat(ChatRequest(conversation_id=conversation_id, message=message))
                print(f"Brain> {response.answer}")
        except (EOFError, KeyboardInterrupt):
            print()
            return
        except (EmbeddingError, KnowledgeStorageError) as exc:
            print(str(exc), file=sys.stderr)
        except Exception as exc:
            # Keep the CLI usable after provider/validation failures; never dump credentials.
            print(f"Request failed ({type(exc).__name__}). Check input and local model configuration.", file=sys.stderr)


def main() -> int:
    parser = argparse.ArgumentParser(description="Private Engineering Brain CLI")
    parser.add_argument("--check", action="store_true", help="Check the configured local model and exit")
    args = parser.parse_args()
    try:
        application = create_application()
        with model_progress("Warming up ..."):
            answer = application.provider.reply([HumanMessage(content="What is your name?")])
        if not answer.text.strip():
            raise ValueError("Model returned an empty startup response")
        print(answer.text)
        if not args.check:
            chat_loop(application.service, application.skills)
        return 0
    except (EOFError, KeyboardInterrupt):
        return 0
    except Exception as exc:
        print(f"Startup failed ({type(exc).__name__}). Set LM_STUDIO_MODEL in .env, verify the endpoint and start LM Studio.", file=sys.stderr)
        return 1
