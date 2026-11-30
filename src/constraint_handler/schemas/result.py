from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import clingo

import constraint_handler.schemas.domain as domain  # fmt: skip
import constraint_handler.schemas.expression as expression
import constraint_handler.schemas.type_ as type_m
import constraint_handler.schemas.warning as warning


@dataclass(frozen=True, slots=True)
class EvalResult:
    value: Any
    errors: tuple[tuple[warning.Kind, str], ...]


@dataclass(frozen=True, slots=True)
class Bool_evaluated:
    expr: expression.Expr
    value: expression.ReducedExpr


@dataclass(frozen=True, slots=True)
class Set_value:
    name: expression.constant
    elt: expression.ReducedExpr


@dataclass(frozen=True, slots=True)
class Multimap_value:
    name: expression.constant
    key: expression.ReducedExpr
    cst: expression.ReducedExpr


@dataclass(frozen=True, slots=True)
class Optimize_modelValue:
    label: expression.constant
    priority: expression.constant
    total: expression.ReducedExpr


@dataclass(frozen=True, slots=True)
class Optimize_value:
    label: expression.constant
    priority: expression.constant
    total: expression.ReducedExpr


@dataclass(frozen=True, slots=True)
class Preference_score:
    score: int


type OptimizeResult = Optimize_modelValue | Optimize_value


@dataclass(frozen=True, slots=True)
class Value:
    name: expression.constant
    val: expression.ReducedExpr

    def __repr__(self):
        return f"Value({str(self.name)},{str(self.val)})"


@dataclass(frozen=True, slots=True)
class Variable_declared:
    name: expression.constant


@dataclass(frozen=True, slots=True)
class Variable_defined:
    name: expression.constant


@dataclass(frozen=True, slots=True)
class Variable_typed:
    name: expression.constant
    type_: type_m.BaseType | type_m.OtherType | clingo.Symbol


@dataclass(frozen=True, slots=True)
class Evaluated:
    expr: expression.Expr
    value: expression.ReducedExpr


type ResultAtom = Bool_evaluated | Evaluated | Set_value | Multimap_value | OptimizeResult | Preference_score | Value | Variable_declared | Variable_defined | Variable_typed | warning.Warning | warning.Warning_raised
