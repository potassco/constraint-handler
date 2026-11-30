from __future__ import annotations

from dataclasses import dataclass

import constraint_handler.schemas.expression as expression


@dataclass(frozen=True, slots=True)
class Evaluate:
    ref: expression.Expr
    expr: expression.Expr


@dataclass(frozen=True, slots=True)
class Variable_interface:
    variable: expression.constant


type Atom = Evaluate | Variable_interface


@dataclass(frozen=True, slots=True)
class Ch_post:
    declaration: Atom
    label: expression.constant
