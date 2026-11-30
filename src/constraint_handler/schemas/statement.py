from __future__ import annotations

from dataclasses import dataclass

import constraint_handler.schemas.expression as expression


@dataclass(frozen=True, slots=True)
class Assert:
    expr: expression.Expr


@dataclass(frozen=True, slots=True)
class Assign:
    var: expression.constant
    expr: expression.Expr


@dataclass(frozen=True, slots=True)
class If:
    cond: expression.Expr
    then: Stmt
    else_: Stmt


@dataclass(frozen=True, slots=True)
class Noop:
    pass


@dataclass(frozen=True, slots=True)
class Statement_python:
    code: str


@dataclass(frozen=True, slots=True)
class Seq2:
    fst: Stmt
    snd: Stmt


type Stmt = Assert | Assign | If | Noop | Statement_python | Seq2
