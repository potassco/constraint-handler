from __future__ import annotations

from dataclasses import dataclass

import clingo

import constraint_handler.schemas.domain as domain  # fmt: skip
import constraint_handler.schemas.expression as expression


@dataclass(frozen=True, slots=True)
class Variable_assign:
    name: expression.constant
    value: expression.Expr
    condition: expression.Expr


@dataclass(frozen=True, slots=True)
class Variable_choice:
    name: expression.constant
    value: expression.Expr
    condition: expression.Expr


@dataclass(frozen=True, slots=True)
class Variable_declare:
    name: expression.constant
    domain: domain.Domain
    condition: expression.Expr


@dataclass(frozen=True, slots=True)
class Variable_define:
    name: expression.constant
    value: expression.Expr
    condition: expression.Expr


@dataclass(frozen=True, slots=True)
class Variable_default:
    name: expression.constant
    value: expression.Expr
    condition: expression.Expr
    priority: expression.constant


@dataclass(frozen=True, slots=True)
class Variable_domain:
    name: expression.constant
    value: expression.Expr
    condition: expression.Expr


@dataclass(frozen=True, slots=True)
class Variable_element:
    name: expression.constant
    value: expression.Expr
    condition: expression.Expr


@dataclass(frozen=True, slots=True)
class Bool_evaluate:
    expr: expression.Expr


@dataclass(frozen=True, slots=True)
class Set_assign:
    name: expression.constant
    member: expression.Expr
    condition: expression.Expr


@dataclass(frozen=True, slots=True)
class Set_baseDomain:
    name: expression.constant
    value: expression.Expr
    condition: expression.Expr


@dataclass(frozen=True, slots=True)
class Multimap_assign:
    name: expression.constant
    key: expression.Expr
    val: expression.Expr
    condition: expression.Expr


@dataclass(frozen=True, slots=True)
class Optimize_component:
    value: expression.Expr
    precision: expression.Expr
    id: expression.constant
    priority: expression.constant
    condition: expression.Expr


@dataclass(frozen=True, slots=True)
class Preference_maximizeScore:
    pass


@dataclass(frozen=True, slots=True)
class Preference_holds:
    factor: int
    condition: expression.Expr


type PreferenceAtom = Preference_maximizeScore | Preference_holds


@dataclass(frozen=True, slots=True)
class Ensure:
    expr: expression.Expr


@dataclass(frozen=True, slots=True)
class Check:
    expr: expression.Expr


@dataclass(frozen=True, slots=True)
class Evaluate:
    expr: expression.Expr


@dataclass(frozen=True, slots=True)
class Engine_request:
    engine: expression.constant


@dataclass(frozen=True, slots=True)
class Warning_raise:
    kind: expression.constant
    message: expression.constant
    condition: expression.Expr


type Atom = Bool_evaluate | Check | Engine_request | Ensure | Evaluate | Multimap_assign | Optimize_component | PreferenceAtom | Set_assign | Set_baseDomain | Variable_assign | Variable_choice | Variable_declare | Variable_default | Variable_define | Variable_domain | Variable_element | Warning_raise


@dataclass(frozen=True, slots=True)
class Ch_core:
    declaration: Atom
    label: expression.constant
