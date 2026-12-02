"""Dynamic agent discovery and safe loading for 2-agent competitive matches."""

import importlib.util
import inspect
from pathlib import Path

from competitive.agents.base import Agent


class AgentLoadError(Exception):
    """Raised when an agent file cannot be imported or lacks a valid entry point."""


_EXCLUDED_FILES = frozenset({"__init__.py", "base.py", "agent_template.py"})


def discover_agent_files(agents_dir):
    """Return sorted agent Python files inside competitive/agents/."""
    directory = Path(agents_dir)
    if not directory.exists():
        return []
    return sorted(
        path
        for path in directory.glob("*.py")
        if path.name not in _EXCLUDED_FILES
    )


def load_agent_from_file(filepath, player_id=1):
    """Load and instantiate an Agent from a Python file with friendly error messages."""
    path = Path(filepath)
    if not path.exists():
        raise AgentLoadError(f"Agent file not found: {path}")
    if path.suffix.lower() != ".py":
        raise AgentLoadError(f"Agent file must be a .py file: {path.name}")

    module_name = f"custom_competitive_agent_{abs(hash((str(path.resolve()), player_id)))}"
    try:
        spec = importlib.util.spec_from_file_location(module_name, str(path))
        if spec is None or spec.loader is None:
            raise AgentLoadError(f"Could not create module spec for {path.name}")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
    except AgentLoadError:
        raise
    except Exception as exc:
        raise AgentLoadError(f"Failed to import {path.name}: {exc}") from exc

    if callable(getattr(module, "create_agent", None)):
        try:
            agent = module.create_agent(player_id)
        except TypeError:
            agent = module.create_agent()
        except Exception as exc:
            raise AgentLoadError(
                f"create_agent() failed in {path.name}: {exc}"
            ) from exc
        if not hasattr(agent, "act") or not callable(agent.act):
            raise AgentLoadError(
                f"create_agent() in {path.name} did not return an Agent with act(state)"
            )
        return agent

    for _, obj in inspect.getmembers(module, inspect.isclass):
        if (
            issubclass(obj, Agent)
            and obj is not Agent
            and obj.__module__ == module.__name__
            and not inspect.isabstract(obj)
        ):
            try:
                return obj(player_id=player_id)
            except TypeError:
                try:
                    return obj()
                except Exception as exc:
                    raise AgentLoadError(
                        f"Could not instantiate {obj.__name__} in {path.name}: {exc}"
                    ) from exc

    raise AgentLoadError(
        f"{path.name} must define create_agent(player_id) or a subclass of Agent"
    )
