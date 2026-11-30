from __future__ import annotations

from dataclasses import dataclass

import constraint_handler.schemas.domain as domain
import constraint_handler.schemas.expression as expression
import constraint_handler.schemas.result as result
import constraint_handler.schemas.warning as warning

Evaluated = result.Evaluated
Multimap_value = result.Multimap_value
Set_value = result.Set_value
Value = result.Value

BoolDomain = domain.BoolDomain
FromFacts = domain.FromFacts
Join = domain.Join
Meet = domain.Meet


@dataclass(frozen=True, slots=True)
class Propagator_variable_declare:
    name: expression.constant
    domain: domain.Domain
    label: expression.constant


@dataclass(frozen=True, slots=True)
class Propagator_variable_define:
    name: expression.constant
    value: expression.Expr
    label: expression.constant


@dataclass(frozen=True, slots=True)
class Propagator_variable_domain:
    name: expression.constant
    value: expression.Expr
    label: expression.constant


@dataclass(frozen=True, slots=True)
class Propagator_bool_evaluate:
    expr: expression.Expr
    label: expression.constant


@dataclass(frozen=True, slots=True)
class Propagator_set_declare:
    name: expression.constant
    label: expression.constant


@dataclass(frozen=True, slots=True)
class Propagator_set_assign:
    name: expression.constant
    member: expression.Expr
    condition: expression.Expr
    label: expression.constant


@dataclass(frozen=True, slots=True)
class Propagator_multimap_declare:
    name: expression.constant
    label: expression.constant


@dataclass(frozen=True, slots=True)
class Propagator_multimap_assign:
    name: expression.constant
    key: expression.Expr
    val: expression.Expr
    condition: expression.Expr
    label: expression.constant


@dataclass(frozen=True, slots=True)
class Propagator_optimize_maximizeSum:
    value: expression.Expr
    id: expression.constant
    priority: expression.constant
    label: expression.constant


@dataclass(frozen=True, slots=True)
class Propagator_share_value:
    expr: expression.Expr
    label: expression.constant


@dataclass(frozen=True, slots=True)
class Propagator_evaluate:
    ref: expression.Expr
    expr: expression.Expr
    label: expression.constant


@dataclass(frozen=True, slots=True)
class Propagator_warning_forbid:
    symbol: warning.Kind
    label: expression.constant


@dataclass(frozen=True, slots=True)
class Propagator_warning_ignore:
    symbol: warning.Kind
    label: expression.constant


@dataclass(frozen=True, slots=True)
class Propagator_variable_interface:
    variable: expression.constant
    label: expression.constant
