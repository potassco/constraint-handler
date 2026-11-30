from __future__ import annotations

import typing
from dataclasses import dataclass

import clingo

import constraint_handler.schemas.expression as expression
import constraint_handler.schemas.type_ as type_m


@dataclass(frozen=True, slots=True)
class Main_solverIdentifiers:
    id: list[expression.constant]
    __predicate_name__: typing.ClassVar[str] = "_main_solverIdentifiers"


@dataclass(frozen=True, slots=True)
class Ref:
    type_: type_m.BaseType | clingo.Symbol
    expr: expression.Expr


@dataclass(frozen=True, slots=True)
class _set_contains:
    expr: expression.Expr
    val: expression.Val | Ref


@dataclass(frozen=True, slots=True)
class _se_value:
    expr: expression.Expr
    val: expression.Val | Ref


@dataclass(frozen=True, slots=True)
class _bool_evaluate:
    expr: expression.Expr
    label: expression.constant


@dataclass(frozen=True, slots=True)
class _bool_evaluated:
    expr: expression.Expr
    value: expression.ReducedExpr


@dataclass(frozen=True, slots=True)
class _propagator_bool_evaluated:
    expr: expression.Expr
    value: expression.ReducedExpr


@dataclass(frozen=True, slots=True)
class _shared_value:
    expr: expression.Expr
    val: expression.ReducedExpr


@dataclass(frozen=True, slots=True)
class _variable_declared:
    name: expression.constant


@dataclass(frozen=True, slots=True)
class _optimize_component:
    expr: expression.Expr
    original: expression.Expr
    precision: clingo.Symbol
    id: expression.constant
    priority: expression.Expr | expression.constant
    condition: expression.Expr
    label: expression.constant


@dataclass(frozen=True, slots=True)
class Valid:
    result: typing.Any
