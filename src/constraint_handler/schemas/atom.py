from __future__ import annotations

from dataclasses import dataclass

import clingo

import constraint_handler.myClorm as myClorm
import constraint_handler.schemas.domain as domain  # fmt: skip
import constraint_handler.schemas.expression as expression
import constraint_handler.schemas.statement as statement

LABEL_ANONYMOUS: expression.constant = clingo.Function("_label_anonymous")


@dataclass(frozen=True, slots=True)
class FailIntegrity:
    pass


@dataclass(frozen=True, slots=True)
class Variable_assign:
    name: expression.constant
    value: expression.Expr
    condition: expression.Expr = expression.TRUE
    label: expression.constant = LABEL_ANONYMOUS


@dataclass(frozen=True, slots=True)
class Variable_choice:
    name: expression.constant
    value: expression.Expr
    condition: expression.Expr = expression.TRUE
    label: expression.constant = LABEL_ANONYMOUS


@dataclass(frozen=True, slots=True)
class Variable_declare:
    name: expression.constant
    domain: domain.Domain
    condition: expression.Expr = expression.TRUE
    label: expression.constant = LABEL_ANONYMOUS


@dataclass(frozen=True, slots=True)
class Variable_define:
    name: expression.constant
    value: expression.Expr
    condition: expression.Expr = expression.TRUE
    label: expression.constant = LABEL_ANONYMOUS


@dataclass(frozen=True, slots=True)
class Variable_default:
    name: expression.constant
    value: expression.Expr
    condition: expression.Expr = expression.TRUE
    priority: expression.constant = 0
    label: expression.constant = LABEL_ANONYMOUS


@dataclass(frozen=True, slots=True)
class Variable_domain:
    name: expression.constant
    value: expression.Expr
    condition: expression.Expr = expression.TRUE
    label: expression.constant = LABEL_ANONYMOUS


@dataclass(frozen=True, slots=True)
class Variable_element:
    name: expression.constant
    value: expression.Expr
    condition: expression.Expr = expression.TRUE
    label: expression.constant = LABEL_ANONYMOUS


type VariableAtom = Variable_assign | Variable_choice | Variable_declare | Variable_default | Variable_define | Variable_domain | Variable_element


@dataclass(frozen=True, slots=True)
class Bool_evaluate:
    expr: expression.Expr
    label: expression.constant = LABEL_ANONYMOUS


@dataclass(frozen=True, slots=True)
class Set_assign:
    name: expression.constant
    member: expression.Expr
    condition: expression.Expr = expression.TRUE
    label: expression.constant = LABEL_ANONYMOUS


@dataclass(frozen=True, slots=True)
class Set_baseDomain:
    name: expression.constant
    value: expression.Expr
    condition: expression.Expr = expression.TRUE
    label: expression.constant = LABEL_ANONYMOUS


type SetAtom = Set_assign | Set_baseDomain


@dataclass(frozen=True, slots=True)
class Multimap_assign:
    name: expression.constant
    key: expression.Expr
    val: expression.Expr
    condition: expression.Expr = expression.TRUE
    label: expression.constant = LABEL_ANONYMOUS


@dataclass(frozen=True, slots=True)
class Execution_declare:
    name: expression.constant
    body: statement.Stmt
    inputs_vars: myClorm.ImmutableList[expression.constant]
    outputs_vars: myClorm.ImmutableList[expression.constant]
    condition: expression.Expr = expression.TRUE
    label: expression.constant = LABEL_ANONYMOUS


@dataclass(frozen=True, slots=True)
class Optimize_maximizeSum:
    value: expression.Expr
    id: expression.constant = 0
    priority: expression.constant = 0
    condition: expression.Expr = expression.TRUE
    label: expression.constant = LABEL_ANONYMOUS


@dataclass(frozen=True, slots=True)
class Optimize_precision:
    value: expression.Expr
    priority: expression.constant


type OptimizeAtom = Optimize_maximizeSum | Optimize_precision


@dataclass(frozen=True, slots=True)
class Preference_maximizeScore:
    pass


@dataclass(frozen=True, slots=True)
class Preference_holds:
    value: expression.Expr
    factor: int = 1
    condition: expression.Expr = expression.TRUE
    label: expression.constant = LABEL_ANONYMOUS


@dataclass(frozen=True, slots=True)
class Preference_variableValue:
    variable: expression.constant
    value: expression.Expr
    factor: int = 1
    condition: expression.Expr = expression.TRUE
    label: expression.constant = LABEL_ANONYMOUS


type PreferenceAtom = Preference_maximizeScore | Preference_holds | Preference_variableValue


@dataclass(frozen=True, slots=True)
class Ensure:
    expr: expression.Expr
    label: expression.constant = LABEL_ANONYMOUS


@dataclass(frozen=True, slots=True)
class Check:
    expr: expression.Expr
    label: expression.constant = LABEL_ANONYMOUS


@dataclass(frozen=True, slots=True)
class Evaluate:
    expr: expression.Expr
    label: expression.constant = LABEL_ANONYMOUS


type MainAtom = Bool_evaluate | Check | Ensure | Evaluate
type Atom = Execution_declare | MainAtom | Multimap_assign | OptimizeAtom | PreferenceAtom | SetAtom | VariableAtom
