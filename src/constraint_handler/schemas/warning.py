from __future__ import annotations

import typing
from dataclasses import dataclass

# import constraint_handler.schemas.expression as expression
import constraint_handler.utils.common as common


@dataclass(frozen=True, slots=True)
class Correction:
    reason: typing.Any


@dataclass(frozen=True, slots=True)
class Error:
    kind: Kind
    message: typing.Any


ExpressionWarning = common.PPEnum(
    "ExpressionWarning",
    ["notImplemented", "evaluatorError", "normalizedFloat", "pythonError", "syntaxError", "zeroDivisionError"],
)


@dataclass(frozen=True, slots=True)
class Expression:
    symbol: ExpressionWarning


@dataclass(frozen=True, slots=True)
class OtherError:
    pass


PreferenceWarning = common.PPEnum("PreferenceWarning", ["unsupported"])


@dataclass(frozen=True, slots=True)
class Preference:
    symbol: PreferenceWarning


@dataclass(frozen=True, slots=True)
class Propagator:
    pass


StatementWarning = common.PPEnum("StatementWarning", ["notImplemented", "evaluatorError", "pythonError", "syntaxError"])


@dataclass(frozen=True, slots=True)
class Statement:
    symbol: StatementWarning


TypeWarning = common.PPEnum("TypeWarning", ["notSupported", "noConsistentType", "untyped"])


@dataclass(frozen=True, slots=True)
class Type:
    symbol: TypeWarning


VariableWarning = common.PPEnum(
    "VariableWarning",
    ["badValue", "emptyDomain", "multipleDeclarations", "undeclared", "confusingName"],
)


@dataclass(frozen=True, slots=True)
class Variable:
    symbol: VariableWarning


type Kind = Correction | Expression | OtherError | Preference | Propagator | Statement | Type | Variable


@dataclass(frozen=True, slots=True)
class Warning:
    id: Kind
    declarations: tuple[typing.Any, ...]  # expression.constant
    info: typing.Any


@dataclass(frozen=True, slots=True)
class Warning_raised0:
    __predicate_name__: typing.ClassVar[str] = "Warning_raised"


@dataclass(frozen=True, slots=True)
class Warning_raised1:
    symbol: Kind
    __predicate_name__: typing.ClassVar[str] = "Warning_raised"


@dataclass(frozen=True, slots=True)
class Warning_raised2:
    symbol: Kind
    declarations: tuple[typing.Any, ...]
    __predicate_name__: typing.ClassVar[str] = "Warning_raised"


type Warning_raised = Warning_raised0 | Warning_raised1 | Warning_raised2


@dataclass(frozen=True, slots=True)
class Warning_forbid:
    symbol: Kind
    label: typing.Any  # expression.constant


@dataclass(frozen=True, slots=True)
class Warning_ignore:
    symbol: Kind
    label: typing.Any  # expression.constant
