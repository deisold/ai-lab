"""Handle CLI startup, user commands and response rendering.

Check the local model before chat, manage conversation IDs and pasted input,
and delegate requests to the application service while displaying progress."""

import argparse
import os
import sys
from urllib.parse import urlsplit
from uuid import uuid4
from langchain_core.messages import HumanMessage, SystemMessage
from openai import APIError, APIStatusError, NotFoundError
from rich.console import Console
from rich.markdown import Markdown
from rich.text import Text
from ..bootstrap import create_application
from ..config.settings import load_settings
from ..errors.embedding_error import EmbeddingError
from ..errors.knowledge_storage_error import KnowledgeStorageError
from ..models.chat_request import ChatRequest
from ..models.knowledge_input import KnowledgeInput
from ..ports.brain_service_protocol import BrainServiceProtocol
from ..repositories.skill_registry import SkillRegistry
from ..system_prompt import load_conversation_instructions
from .terminal_progress import model_progress

HELP = "/help, /new, /skills, /skill NAME, /admin, /quit"
ADMIN_HELP = "/documents, /learn [SOURCE] (finish text with /end), /forget DOCUMENT_ID, /exit"


def chat_loop(service: BrainServiceProtocol, registry: SkillRegistry) -> None:
    conversation_id = str(uuid4())
    console = Console()
    admin = False
    print(f"Local AI Brain\n{HELP}")
    while True:
        try:
            prompt = "You (Admin)> " if admin else "You> "
            message = (
                console.input(Text(prompt, style="bold yellow"))
                if console.is_terminal else input(prompt)
            ).strip()
            if not message:
                continue
            if message == "/quit":
                return
            if message == "/help":
                print(f"{HELP}\n{ADMIN_HELP}" if admin else HELP)
            elif message == "/admin":
                admin = not admin
                print(f"Admin mode enabled.\n{ADMIN_HELP}" if admin else "Admin mode disabled.")
            elif message == "/exit":
                print("Admin mode disabled." if admin else "You are already in chat mode.")
                admin = False
            elif message == "/new":
                conversation_id = str(uuid4())
                print("Started a new conversation.")
            elif not admin and message.split(maxsplit=1)[0] in {"/learn", "/forget", "/documents"}:
                print("Enter /admin to use this command.")
            elif message == "/documents":
                documents = service.list_documents()
                for document_id, source in documents.items():
                    print(f"{document_id}  {source!r}")
                if not documents:
                    print("No stored documents.")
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
                print("Unknown command. Enter /help to list available commands.")
            else:
                with model_progress("Thinking…"):
                    response = service.chat(ChatRequest(conversation_id=conversation_id, message=message))
                if console.is_terminal:
                    console.print("Brain>", style="bold")
                    console.print(Markdown(response.answer))
                else:
                    print(f"Brain> {response.answer}")
        except (EOFError, KeyboardInterrupt):
            print()
            return
        except (EmbeddingError, KnowledgeStorageError) as exc:
            print(str(exc), file=sys.stderr)
        except APIError as exc:
            status = f"HTTP {exc.status_code}" if isinstance(exc, APIStatusError) else type(exc).__name__
            detail = exc.message
            api_key = os.getenv("LLM_API_KEY")
            if api_key:
                detail = detail.replace(api_key, "[redacted]")
            print(f"Inference request failed ({status}). {' '.join(detail.split())[:500]}", file=sys.stderr)
        except Exception as exc:
            # Keep the CLI usable after provider/validation failures; never dump credentials.
            print(f"Request failed ({type(exc).__name__}). Check input and local model configuration.", file=sys.stderr)


def main() -> int:
    parser = argparse.ArgumentParser(description="Local AI Brain CLI")
    parser.add_argument("--check", action="store_true", help="Check the local model and Qdrant, then exit")
    args = parser.parse_args()
    try:
        settings = load_settings()
    except Exception as exc:
        model = os.getenv("LLM_MODEL")
        if model is None:
            detail = "LLM_MODEL is missing."
        elif not model.strip():
            detail = "LLM_MODEL is set but blank."
        else:
            detail = f"Could not load LLM settings ({type(exc).__name__}). LLM_MODEL={model!r}."
        print(f"Startup failed. {detail}", file=sys.stderr)
        return 1

    try:
        application = create_application(settings)
        qdrant_ok = True
        try:
            application.qdrant_version()
        except KnowledgeStorageError as exc:
            qdrant_ok = False
            print(f"Qdrant startup check failed. {exc}", file=sys.stderr)
        with model_progress("Warming up ..."):
            answer = application.provider.reply([
                SystemMessage(content=load_conversation_instructions()),
                HumanMessage(content="What is your name?"),
            ])
        if not answer.text.strip():
            raise ValueError("Model returned an empty startup response")
        print(answer.text)
        if not args.check:
            chat_loop(application.service, application.skills)
        return 0 if qdrant_ok or not args.check else 1
    except (EOFError, KeyboardInterrupt):
        return 0
    except NotFoundError:
        endpoint = urlsplit(settings.base_url)
        host = endpoint.netloc.rsplit("@", 1)[-1]
        server = f"{endpoint.scheme}://{host}{endpoint.path}"
        print(f"Startup failed. {server} returned HTTP 404 for LLM_MODEL={settings.model!r}.", file=sys.stderr)
        return 1
    except Exception as exc:
        print(f"Startup failed ({type(exc).__name__}). LLM_MODEL={settings.model!r}.", file=sys.stderr)
        return 1
