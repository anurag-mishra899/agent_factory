"""Dynamic tool creation from database schemas."""

import ast
import importlib
import math
import json
import os
import re
import random
from datetime import datetime, timedelta
from typing import Any, Type
from pydantic import BaseModel, Field, create_model
from langchain_core.tools import StructuredTool

from ..models.tool import Tool as ToolModel

# Default safe modules that can be imported in tool implementations
DEFAULT_SAFE_MODULES = [
    "math",
    "json",
    "os",
    "re",
    "random",
    "datetime",
    "httpx",
    "collections",
    "itertools",
    "functools",
    "string",
    "textwrap",
    "urllib.parse",
    "base64",
    "hashlib",
    "time",
]

# Load additional allowed modules from environment variable
# Format: TOOL_ALLOWED_MODULES="requests,numpy,pandas"
_extra_modules = os.environ.get("TOOL_ALLOWED_MODULES", "")
ALLOWED_MODULE_NAMES = set(DEFAULT_SAFE_MODULES)
if _extra_modules:
    ALLOWED_MODULE_NAMES.update(m.strip() for m in _extra_modules.split(",") if m.strip())

# Cache for loaded modules
_module_cache: dict[str, Any] = {}


def create_model_from_schema(schema: dict[str, Any]) -> Type[BaseModel]:
    """Generate a Pydantic model from a JSON schema.

    Args:
        schema: JSON schema dict with 'properties' and optional 'required' fields.

    Returns:
        Dynamically created Pydantic model class.
    """
    properties = schema.get("properties", {})
    required = set(schema.get("required", []))

    field_definitions = {}
    for field_name, field_schema in properties.items():
        field_type = _get_python_type(field_schema.get("type", "string"))
        description = field_schema.get("description", "")
        default = field_schema.get("default")

        if field_name in required:
            field_definitions[field_name] = (field_type, Field(..., description=description))
        else:
            field_definitions[field_name] = (
                field_type,
                Field(default=default, description=description),
            )

    return create_model("DynamicToolInput", **field_definitions)


def _get_python_type(json_type: str) -> type:
    """Map JSON schema type to Python type."""
    type_map = {
        "string": str,
        "integer": int,
        "number": float,
        "boolean": bool,
        "array": list,
        "object": dict,
    }
    return type_map.get(json_type, str)


def _safe_import(name: str, globals_dict=None, locals_dict=None, fromlist=(), level=0):
    """Safe import function that only allows whitelisted modules.

    Dynamically loads modules on first use and caches them.
    Supports submodules like 'urllib.parse' if the parent is allowed.
    """
    # Check if module or its parent is in the allowed list
    base_module = name.split(".")[0]
    is_allowed = name in ALLOWED_MODULE_NAMES or base_module in ALLOWED_MODULE_NAMES

    if not is_allowed:
        raise ImportError(
            f"Module '{name}' is not allowed in tool implementations. "
            f"Allowed modules: {', '.join(sorted(ALLOWED_MODULE_NAMES))}. "
            f"Add to TOOL_ALLOWED_MODULES env var if needed."
        )

    # Return from cache if already loaded
    if name in _module_cache:
        return _module_cache[name]

    # Dynamically import the module
    try:
        module = importlib.import_module(name)
        _module_cache[name] = module
        return module
    except ImportError as e:
        raise ImportError(f"Failed to import allowed module '{name}': {e}")


def execute_tool_code(implementation: str, kwargs: dict[str, Any]) -> Any:
    """Execute tool implementation code safely.

    The implementation should define a function called 'execute' that takes
    the tool arguments as keyword arguments.

    Args:
        implementation: Python code string containing an 'execute' function.
        kwargs: Arguments to pass to the execute function.

    Returns:
        Result from the execute function.

    Raises:
        ValueError: If the implementation is invalid or execution fails.
    """
    # Validate the code is syntactically correct
    try:
        ast.parse(implementation)
    except SyntaxError as e:
        raise ValueError(f"Invalid tool implementation syntax: {e}")

    # Create a restricted namespace for execution
    namespace = {
        "__builtins__": {
            "__import__": _safe_import,
            "print": print,
            "len": len,
            "str": str,
            "int": int,
            "float": float,
            "bool": bool,
            "list": list,
            "dict": dict,
            "tuple": tuple,
            "set": set,
            "range": range,
            "enumerate": enumerate,
            "zip": zip,
            "map": map,
            "filter": filter,
            "sorted": sorted,
            "min": min,
            "max": max,
            "sum": sum,
            "abs": abs,
            "round": round,
            "pow": pow,
            "eval": eval,  # Needed for Calculator tool
            "isinstance": isinstance,
            "type": type,
            "hasattr": hasattr,
            "getattr": getattr,
            "setattr": setattr,
            "delattr": delattr,
            "repr": repr,
            "chr": chr,
            "ord": ord,
            "hex": hex,
            "bin": bin,
            "oct": oct,
            "any": any,
            "all": all,
            "slice": slice,
            "reversed": reversed,
            "format": format,
            "None": None,
            "True": True,
            "False": False,
            "Exception": Exception,
            "ValueError": ValueError,
            "TypeError": TypeError,
            "KeyError": KeyError,
            "IndexError": IndexError,
            "AttributeError": AttributeError,
            "ImportError": ImportError,
            "ZeroDivisionError": ZeroDivisionError,
            "StopIteration": StopIteration,
        }
    }

    # Modules are loaded dynamically via _safe_import when import statements are executed

    # Execute the implementation code
    try:
        exec(implementation, namespace)
    except Exception as e:
        raise ValueError(f"Failed to load tool implementation: {e}")

    # Get the execute function
    if "execute" not in namespace:
        raise ValueError("Tool implementation must define an 'execute' function")

    execute_fn = namespace["execute"]
    if not callable(execute_fn):
        raise ValueError("'execute' must be a callable function")

    # Execute with the provided arguments
    try:
        return execute_fn(**kwargs)
    except Exception as e:
        raise ValueError(f"Tool execution failed: {e}")


def create_tool_from_schema(tool_model: ToolModel) -> StructuredTool:
    """Convert stored tool definition to LangChain tool.

    Args:
        tool_model: Tool database model with schema and implementation.

    Returns:
        LangChain StructuredTool instance.
    """
    # Generate Pydantic model from schema
    args_schema = create_model_from_schema(tool_model.parameters_schema)

    def tool_func(**kwargs: Any) -> Any:
        """Dynamic tool function that executes stored implementation."""
        return execute_tool_code(tool_model.implementation, kwargs)

    return StructuredTool(
        name=tool_model.name,
        description=tool_model.description,
        args_schema=args_schema,
        func=tool_func,
    )
