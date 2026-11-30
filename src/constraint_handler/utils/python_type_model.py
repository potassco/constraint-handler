"""Core type-model structures used by Python statement analysis."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

import clingo


class UnknownType:
    """Marker type used when expression type cannot be inferred."""


class UnsupportedType:
    """Marker type used when expression type is outside supported model types."""


@dataclass(frozen=True, slots=True)
class ListOf:
    element_types: TypeInfo


@dataclass(frozen=True, slots=True)
class TupleOf:
    element_types: tuple[TypeInfo, ...]


@dataclass(frozen=True, slots=True)
class RepeatedTupleOf:
    element_type: TypeInfo


@dataclass(frozen=True, slots=True)
class SetOf:
    element_types: TypeInfo


@dataclass(frozen=True, slots=True)
class DictOf:
    key_types: TypeInfo
    value_types: TypeInfo


class Scalar(Enum):
    NONE = type(None)
    BOOL = bool
    INT = int
    FLOAT = float
    STRING = str
    SYMBOL = clingo.Symbol


@dataclass(frozen=True, slots=True)
class FunctionType:
    input_types: tuple[TypeInfo, ...] | None
    return_type: TypeInfo


TypeInfo = (
    Scalar
    | ListOf
    | TupleOf
    | RepeatedTupleOf
    | SetOf
    | DictOf
    | FunctionType
    | type[UnknownType]
    | type[UnsupportedType]
)
