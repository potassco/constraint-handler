from __future__ import annotations

from dataclasses import dataclass

import constraint_handler.schemas.core as core
import constraint_handler.schemas.expression as expression


@dataclass(frozen=True, slots=True)
class Share_value:
    expr: expression.Expr


type Atom = (
    core.Bool_evaluate
    | core.Multimap_assign
    | core.Set_assign
    | core.Variable_assign
    | core.Variable_choice
    | core.Variable_declare
    | core.Variable_default
    | core.Variable_define
    | core.Variable_domain
    | core.Variable_element
    | Share_value
)


@dataclass(frozen=True, slots=True)
class Ch_solve:
    declaration: Atom
    label: expression.constant
