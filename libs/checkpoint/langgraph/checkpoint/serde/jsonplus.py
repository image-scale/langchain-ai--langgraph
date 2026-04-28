"""JSON Plus Serializer with msgpack support."""

from __future__ import annotations

import dataclasses
import json
import logging
import pathlib
import re
import uuid
from collections import deque
from datetime import date, datetime, time, timedelta, timezone
from decimal import Decimal
from functools import lru_cache
from ipaddress import IPv4Address, IPv6Address
from typing import Any, Callable, Optional, Sequence, Tuple, Type, Union
from zoneinfo import ZoneInfo

import ormsgpack

from langgraph.checkpoint.serde._msgpack import (
    SAFE_TYPES,
    STRICT_MSGPACK_ENABLED,
    AllowedMsgpackModules,
)
from langgraph.checkpoint.serde.event_hooks import SerdeEvent, emit_serde_event

logger = logging.getLogger("langgraph.checkpoint.serde.jsonplus")


class InvalidModuleError(Exception):
    """Raised when trying to deserialize from an invalid module."""

    pass


# Extension type codes for msgpack
EXT_CONSTRUCTOR = 0
EXT_METHOD_SINGLE_ARG = 1


def _msgpack_enc(obj: Any) -> bytes:
    """Encode an object for msgpack extension."""
    return ormsgpack.packb(obj, option=ormsgpack.OPT_NON_STR_KEYS)


def _msgpack_dec(data: bytes) -> Any:
    """Decode msgpack extension data."""
    return ormsgpack.unpackb(data, option=ormsgpack.OPT_NON_STR_KEYS)


def _msgpack_ext_hook_to_json(code: int, data: bytes) -> Any:
    """Hook to convert msgpack extensions to JSON-compatible dicts."""
    decoded = _msgpack_dec(data)
    if code == EXT_CONSTRUCTOR:
        if len(decoded) == 3:
            module, name, args = decoded
            if module == "pathlib" and name == "Path":
                return list(args)
            if module == "re" and name == "compile":
                return list(args)
            if module == "decimal" and name == "Decimal":
                return str(args[0])
            if module == "uuid" and name == "UUID":
                return str(uuid.UUID(int=args[0]))
            if module == "datetime" and name == "datetime":
                dt = datetime(*args[:6], tzinfo=_decode_timezone(args[6]) if len(args) > 6 and args[6] else None)
                return dt.isoformat()
            if module == "datetime" and name == "date":
                return list(args)
            if module == "datetime" and name == "time":
                return {
                    "hour": args[0],
                    "minute": args[1],
                    "second": args[2],
                    "microsecond": args[3] if len(args) > 3 else 0,
                    "tzinfo": args[4] if len(args) > 4 else None,
                    "fold": args[5] if len(args) > 5 else 0,
                }
            if module == "zoneinfo" and name == "ZoneInfo":
                return args[0]
            if module == "ipaddress":
                return str(args[0])
            if module == "collections" and name == "deque":
                return list(args[0])
            if module in ("set", "frozenset"):
                return list(args[0])
        # For pydantic/dataclass, return as dict
        if len(decoded) >= 3:
            module, name, data_dict = decoded[:3]
            if isinstance(data_dict, dict):
                return data_dict
    elif code == EXT_METHOD_SINGLE_ARG:
        # Method call - return the base object
        if len(decoded) >= 3:
            module, name, args = decoded[:3]
            if module == "pathlib" and name == "Path":
                return pathlib.Path(*args) if isinstance(args, (list, tuple)) else args
    return decoded


def _decode_timezone(tz_data: Any) -> Optional[timezone]:
    """Decode timezone data."""
    if tz_data is None:
        return None
    if isinstance(tz_data, str):
        return ZoneInfo(tz_data)
    if isinstance(tz_data, list) and len(tz_data) == 1 and isinstance(tz_data[0], list):
        # Fixed offset
        offset_args = tz_data[0]
        if len(offset_args) >= 3:
            return timezone(timedelta(days=offset_args[0], seconds=offset_args[1], microseconds=offset_args[2]))
    return None


@lru_cache(maxsize=1024)
def _is_safe_type(module: str, name: str) -> bool:
    """Check if a type is safe for deserialization."""
    full_name = f"{module}.{name}"
    return full_name in SAFE_TYPES


def _normalize_allowlist(
    allowed: AllowedMsgpackModules,
) -> Optional[set[Tuple[str, str]]]:
    """Normalize allowlist to a set of (module, name) tuples."""
    if allowed is True:
        return None  # Allow all
    if allowed is False:
        return None  # Use default behavior
    if allowed is None:
        return set()  # Strict mode - empty set blocks all
    result = set()
    for item in allowed:
        if isinstance(item, tuple):
            result.add(item)
        elif isinstance(item, type):
            result.add((item.__module__, item.__name__))
    return result


class JsonPlusSerializer:
    """Serializer using JSON for simple types and msgpack for complex types."""

    def __init__(
        self,
        *,
        pickle_fallback: bool = True,
        allowed_msgpack_modules: AllowedMsgpackModules = True,
        allowed_json_modules: Optional[Sequence[Tuple[str, str]]] = None,
        __unpack_ext_hook__: Optional[Callable[[int, bytes], Any]] = None,
    ) -> None:
        self.pickle_fallback = pickle_fallback
        self._allowed_msgpack_modules = _normalize_allowlist(allowed_msgpack_modules)
        self._allowed_json_modules = set(allowed_json_modules) if allowed_json_modules else None
        self._unpack_ext_hook = __unpack_ext_hook__ or self._default_ext_hook

    def _default_ext_hook(self, code: int, data: bytes) -> Any:
        """Default extension hook for msgpack."""
        decoded = _msgpack_dec(data)

        if code == EXT_CONSTRUCTOR:
            if len(decoded) >= 3:
                module, name, args = decoded[:3]

                # Check if this is a method call that should be blocked
                if code == EXT_METHOD_SINGLE_ARG:
                    method_name = decoded[3] if len(decoded) > 3 else None
                    if method_name:
                        logger.warning(
                            f"Blocked deserialization of method call {module}.{name}.{method_name}"
                        )
                        # Return the base object without calling the method
                        return self._construct_object(module, name, args)

                return self._construct_object(module, name, args)

        elif code == EXT_METHOD_SINGLE_ARG:
            if len(decoded) >= 4:
                module, name, args, method_name = decoded
                logger.warning(
                    f"Blocked deserialization of method call {module}.{name}.{method_name}"
                )
                # Return the base object without calling the method
                return self._construct_object(module, name, args)

        return decoded

    def _check_allowed(self, module: str, name: str) -> Tuple[bool, str]:
        """Check if a type is allowed for deserialization.

        Returns (is_allowed, action) where action is one of:
        - "allow" - type is allowed
        - "warn" - type is allowed but with warning
        - "block" - type is blocked
        """
        # Safe types are always allowed
        if _is_safe_type(module, name):
            return True, "allow"

        # If strict mode via env var and no explicit allowlist
        if STRICT_MSGPACK_ENABLED and self._allowed_msgpack_modules is None:
            emit_serde_event({"kind": "msgpack_blocked", "module": module, "name": name})
            return False, "block"

        # If explicit allowlist is set
        if self._allowed_msgpack_modules is not None:
            if (module, name) in self._allowed_msgpack_modules:
                return True, "allow"
            emit_serde_event({"kind": "msgpack_blocked", "module": module, "name": name})
            return False, "block"

        # Default: allow with warning
        emit_serde_event({"kind": "msgpack_unregistered_allowed", "module": module, "name": name})
        return True, "warn"

    def _construct_object(self, module: str, name: str, args: Any) -> Any:
        """Construct an object from its serialized form."""
        # Standard library types - always safe
        if module == "pathlib" and name == "Path":
            return pathlib.Path(*args) if isinstance(args, (list, tuple)) else pathlib.Path(args)
        if module == "re" and name == "compile":
            return re.compile(*args)
        if module == "decimal" and name == "Decimal":
            return Decimal(args[0] if isinstance(args, (list, tuple)) else args)
        if module == "uuid" and name == "UUID":
            if isinstance(args, (list, tuple)):
                return uuid.UUID(int=args[0])
            return uuid.UUID(args)
        if module == "datetime":
            if name == "datetime":
                tz = None
                if len(args) > 6 and args[6]:
                    tz = _decode_timezone(args[6])
                return datetime(*args[:6], tzinfo=tz)
            if name == "date":
                return date(*args)
            if name == "time":
                tz = None
                if len(args) > 4 and args[4]:
                    tz = _decode_timezone(args[4])
                return time(*args[:4], tzinfo=tz)
            if name == "timedelta":
                return timedelta(*args)
            if name == "timezone":
                if isinstance(args, (list, tuple)) and len(args) >= 1:
                    if isinstance(args[0], (list, tuple)):
                        return timezone(timedelta(*args[0]))
                return timezone.utc
        if module == "zoneinfo" and name == "ZoneInfo":
            return ZoneInfo(args[0] if isinstance(args, (list, tuple)) else args)
        if module == "ipaddress":
            if name == "IPv4Address":
                return IPv4Address(args[0] if isinstance(args, (list, tuple)) else args)
            if name == "IPv6Address":
                return IPv6Address(args[0] if isinstance(args, (list, tuple)) else args)
        if module == "collections" and name == "deque":
            return deque(args[0] if isinstance(args, (list, tuple)) else args)
        if module == "builtins":
            if name == "set":
                return set(args[0] if isinstance(args, (list, tuple)) else args)
            if name == "frozenset":
                return frozenset(args[0] if isinstance(args, (list, tuple)) else args)
        if module == "numpy" and name == "ndarray":
            import numpy as np
            # args should be (dtype_str, shape, data)
            if isinstance(args, dict):
                dtype = np.dtype(args["dtype"])
                shape = tuple(args["shape"])
                data = args["data"]
                return np.frombuffer(data, dtype=dtype).reshape(shape).copy()

        # Custom types - need to check allowlist
        is_allowed, action = self._check_allowed(module, name)

        if not is_allowed:
            logger.warning(
                f"Blocked deserialization of unregistered type {module}.{name}. "
                f"Add it to allowed_msgpack_modules to allow."
            )
            # Return as dict
            if isinstance(args, dict):
                return args
            return args

        if action == "warn":
            logger.warning(
                f"Deserializing unregistered type {module}.{name}. "
                f"Add it to allowed_msgpack_modules to silence this warning."
            )

        # Try to import and construct the type
        try:
            import importlib

            mod = importlib.import_module(module)
            cls = getattr(mod, name)

            # Handle different types
            if isinstance(args, dict):
                # Try pydantic model
                if hasattr(cls, "model_validate"):
                    return cls.model_validate(args)
                # Try pydantic v1
                if hasattr(cls, "parse_obj"):
                    return cls.parse_obj(args)
                # Try dataclass
                if dataclasses.is_dataclass(cls):
                    return cls(**args)
                # Try regular constructor
                return cls(**args)
            elif isinstance(args, (list, tuple)):
                return cls(*args)
            else:
                return cls(args)
        except Exception:
            # Return as dict if construction fails
            if isinstance(args, dict):
                return args
            return args

    def _revive_lc2(self, obj: dict) -> Any:
        """Revive LangChain v2 serialized objects."""
        if obj.get("lc") != 2:
            return obj
        type_ = obj.get("type")
        id_ = obj.get("id", [])

        if type_ == "constructor" and len(id_) >= 2:
            module = id_[0]
            name = id_[1]

            # Check if module is allowed
            if self._allowed_json_modules is not None:
                if (module, name) not in self._allowed_json_modules:
                    raise InvalidModuleError(f"Module {module}.{name} not in allowed list")
            else:
                # Default: only allow known safe modules
                if not module.startswith("langchain"):
                    raise InvalidModuleError(f"Module {module} not allowed")

            import importlib
            mod = importlib.import_module(module)
            cls = getattr(mod, name)
            kwargs = obj.get("kwargs", {})
            return cls(**kwargs)

        return obj

    def with_msgpack_allowlist(
        self, allowlist: Sequence[Union[Type, Tuple[str, str]]]
    ) -> "JsonPlusSerializer":
        """Create a new serializer with additional allowed types."""
        if not allowlist:
            return self

        new_allowed = _normalize_allowlist(allowlist)
        if new_allowed is None:
            new_allowed = set()

        current = self._allowed_msgpack_modules
        if current is not None:
            new_allowed = current | new_allowed

        # If we have a custom unpack hook, preserve it
        if self._unpack_ext_hook is not self._default_ext_hook:
            return JsonPlusSerializer(
                pickle_fallback=self.pickle_fallback,
                allowed_msgpack_modules=list(new_allowed) if new_allowed else None,
                allowed_json_modules=list(self._allowed_json_modules) if self._allowed_json_modules else None,
                __unpack_ext_hook__=self._unpack_ext_hook,
            )

        return JsonPlusSerializer(
            pickle_fallback=self.pickle_fallback,
            allowed_msgpack_modules=list(new_allowed) if new_allowed else None,
            allowed_json_modules=list(self._allowed_json_modules) if self._allowed_json_modules else None,
        )

    def _encode_msgpack_ext(self, obj: Any) -> ormsgpack.Ext:
        """Encode an object as a msgpack extension."""
        # Standard library types
        if isinstance(obj, pathlib.Path):
            return ormsgpack.Ext(
                EXT_CONSTRUCTOR,
                _msgpack_enc(("pathlib", "Path", obj.parts)),
            )
        if isinstance(obj, re.Pattern):
            return ormsgpack.Ext(
                EXT_CONSTRUCTOR,
                _msgpack_enc(("re", "compile", (obj.pattern, obj.flags))),
            )
        if isinstance(obj, Decimal):
            return ormsgpack.Ext(
                EXT_CONSTRUCTOR,
                _msgpack_enc(("decimal", "Decimal", (str(obj),))),
            )
        if isinstance(obj, uuid.UUID):
            return ormsgpack.Ext(
                EXT_CONSTRUCTOR,
                _msgpack_enc(("uuid", "UUID", (obj.int,))),
            )
        if isinstance(obj, datetime):
            tz_data = None
            if obj.tzinfo:
                if hasattr(obj.tzinfo, "key"):
                    tz_data = obj.tzinfo.key
                else:
                    offset = obj.utcoffset()
                    if offset:
                        tz_data = [[offset.days, offset.seconds, offset.microseconds]]
            return ormsgpack.Ext(
                EXT_CONSTRUCTOR,
                _msgpack_enc((
                    "datetime",
                    "datetime",
                    (obj.year, obj.month, obj.day, obj.hour, obj.minute, obj.second, tz_data),
                )),
            )
        if isinstance(obj, date) and not isinstance(obj, datetime):
            return ormsgpack.Ext(
                EXT_CONSTRUCTOR,
                _msgpack_enc(("datetime", "date", (obj.year, obj.month, obj.day))),
            )
        if isinstance(obj, time):
            tz_data = None
            if obj.tzinfo:
                if hasattr(obj.tzinfo, "key"):
                    tz_data = obj.tzinfo.key
                else:
                    offset = obj.utcoffset()
                    if offset:
                        tz_data = [[offset.days, offset.seconds, offset.microseconds]]
            return ormsgpack.Ext(
                EXT_CONSTRUCTOR,
                _msgpack_enc((
                    "datetime",
                    "time",
                    (obj.hour, obj.minute, obj.second, obj.microsecond, tz_data, obj.fold),
                )),
            )
        if isinstance(obj, timedelta):
            return ormsgpack.Ext(
                EXT_CONSTRUCTOR,
                _msgpack_enc(("datetime", "timedelta", (obj.days, obj.seconds, obj.microseconds))),
            )
        if isinstance(obj, timezone):
            offset = obj.utcoffset(None)
            if offset:
                return ormsgpack.Ext(
                    EXT_CONSTRUCTOR,
                    _msgpack_enc((
                        "datetime",
                        "timezone",
                        ((offset.days, offset.seconds, offset.microseconds),),
                    )),
                )
            return ormsgpack.Ext(
                EXT_CONSTRUCTOR,
                _msgpack_enc(("datetime", "timezone", ((0, 0, 0),))),
            )
        if isinstance(obj, ZoneInfo):
            return ormsgpack.Ext(
                EXT_CONSTRUCTOR,
                _msgpack_enc(("zoneinfo", "ZoneInfo", (str(obj),))),
            )
        if isinstance(obj, (IPv4Address, IPv6Address)):
            return ormsgpack.Ext(
                EXT_CONSTRUCTOR,
                _msgpack_enc(("ipaddress", type(obj).__name__, (str(obj),))),
            )
        if isinstance(obj, deque):
            return ormsgpack.Ext(
                EXT_CONSTRUCTOR,
                _msgpack_enc(("collections", "deque", (list(obj),))),
            )
        if isinstance(obj, set):
            return ormsgpack.Ext(
                EXT_CONSTRUCTOR,
                _msgpack_enc(("builtins", "set", (self._serialize_set(obj),))),
            )
        if isinstance(obj, frozenset):
            return ormsgpack.Ext(
                EXT_CONSTRUCTOR,
                _msgpack_enc(("builtins", "frozenset", (self._serialize_set(obj),))),
            )

        # Pydantic models
        if hasattr(obj, "model_dump"):
            data = obj.model_dump()
            return ormsgpack.Ext(
                EXT_CONSTRUCTOR,
                _msgpack_enc((type(obj).__module__, type(obj).__name__, data)),
            )
        if hasattr(obj, "dict"):
            data = obj.dict()
            return ormsgpack.Ext(
                EXT_CONSTRUCTOR,
                _msgpack_enc((type(obj).__module__, type(obj).__name__, data)),
            )

        # Dataclasses
        if dataclasses.is_dataclass(obj) and not isinstance(obj, type):
            data = dataclasses.asdict(obj)
            return ormsgpack.Ext(
                EXT_CONSTRUCTOR,
                _msgpack_enc((type(obj).__module__, type(obj).__name__, data)),
            )

        # Numpy arrays
        try:
            import numpy as np
            if isinstance(obj, np.ndarray):
                # Ensure array is contiguous
                arr = np.ascontiguousarray(obj)
                return ormsgpack.Ext(
                    EXT_CONSTRUCTOR,
                    _msgpack_enc(("numpy", "ndarray", {
                        "dtype": str(arr.dtype),
                        "shape": list(arr.shape),
                        "data": arr.tobytes(),
                    })),
                )
        except ImportError:
            pass

        raise TypeError(f"Cannot serialize {type(obj)}")

    def _serialize_set(self, obj: Union[set, frozenset]) -> list:
        """Serialize a set to a list, handling nested sets."""
        result = []
        for item in obj:
            if isinstance(item, (set, frozenset)):
                result.append(self._serialize_set(item))
            else:
                result.append(item)
        return result

    def _default(self, obj: Any) -> Any:
        """Default handler for msgpack serialization."""
        try:
            return self._encode_msgpack_ext(obj)
        except TypeError:
            pass

        # Try to get a dict representation
        if hasattr(obj, "model_dump"):
            return obj.model_dump()
        if hasattr(obj, "dict"):
            return obj.dict()
        if dataclasses.is_dataclass(obj) and not isinstance(obj, type):
            return dataclasses.asdict(obj)

        raise TypeError(f"Cannot serialize {type(obj)}")

    def dumps(self, obj: Any) -> bytes:
        """Serialize an object to bytes."""
        return self.dumps_typed(obj)[1]

    def loads(self, data: bytes) -> Any:
        """Deserialize bytes to an object."""
        return self.loads_typed(("msgpack", data))

    def dumps_typed(self, obj: Any) -> Tuple[str, bytes]:
        """Serialize an object to typed bytes."""
        # Handle bytes directly
        if isinstance(obj, bytes):
            return ("bytes", obj)
        if isinstance(obj, bytearray):
            return ("bytearray", bytes(obj))

        # Try pandas first - needs pickle
        try:
            import pandas as pd
            if isinstance(obj, (pd.DataFrame, pd.Series)):
                if self.pickle_fallback:
                    import pickle
                    return ("pickle", pickle.dumps(obj))
                raise TypeError(f"Cannot serialize {type(obj)} without pickle_fallback")
        except ImportError:
            pass

        # Try msgpack
        try:
            data = ormsgpack.packb(
                obj,
                default=self._default,
                option=ormsgpack.OPT_NON_STR_KEYS | ormsgpack.OPT_SERIALIZE_NUMPY,
            )
            return ("msgpack", data)
        except TypeError:
            if self.pickle_fallback:
                import pickle
                return ("pickle", pickle.dumps(obj))
            raise

    def loads_typed(self, data: Tuple[str, bytes]) -> Any:
        """Deserialize typed bytes to an object."""
        type_, payload = data

        if type_ == "bytes":
            return payload
        if type_ == "bytearray":
            return bytearray(payload)
        if type_ == "pickle":
            import pickle
            return pickle.loads(payload)
        if type_ == "json":
            obj = json.loads(payload)
            return self._revive_json(obj)
        if type_ == "msgpack":
            return ormsgpack.unpackb(
                payload,
                ext_hook=self._unpack_ext_hook,
                option=ormsgpack.OPT_NON_STR_KEYS,
            )

        raise ValueError(f"Unknown serialization type: {type_}")

    def _revive_json(self, obj: Any) -> Any:
        """Revive JSON serialized objects."""
        if isinstance(obj, dict):
            if "lc" in obj:
                return self._revive_lc2(obj)
            return {k: self._revive_json(v) for k, v in obj.items()}
        if isinstance(obj, list):
            return [self._revive_json(item) for item in obj]
        return obj
