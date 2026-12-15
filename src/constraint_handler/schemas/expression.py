from __future__ import annotations

import types
import typing
from dataclasses import dataclass

import clingo

import constraint_handler.myClorm as myClorm
import constraint_handler.schemas.operators as operators
import constraint_handler.schemas.type_ as type_m
import constraint_handler.utils.common as common

Bad = common.Bad


@dataclass(frozen=True, slots=True)
class CustomOperator:
    name: clingo.Symbol


@dataclass(frozen=True, slots=True)
class Python:
    fn: str


@dataclass(frozen=True, slots=True)
class PythonExtract:
    stmt: str
    expr: str


Operator = (
    operators.ArithmeticOperator
    | operators.ComparisonOperator
    | operators.LogicOperator
    | operators.StringOperator
    | operators.MultimapOperator
    | operators.SetOperator
    | operators.ConditionalOperator
    | operators.TypeOperator
    | Python
    | PythonExtract
)


constant = bool | float | int | str | types.NoneType | clingo.Symbol


@dataclass(frozen=True, slots=True)
class Val:
    type_: type_m.BaseType | clingo.Symbol
    value: constant | type_m.BaseType

    @classmethod
    def cltopy(cls, symbol, target_args=()):
        if symbol.type != clingo.SymbolType.Function or symbol.name != "val" or len(symbol.arguments) != 2:
            raise myClorm.FailedInstantiationExn(f"'{symbol}' is not a val/2 term")
        tag, payload = symbol.arguments
        type_ = myClorm.cltopy(tag, type_m.BaseType | clingo.Symbol)
        value_type = type_m.BaseType if type_ == type_m.BaseType.type else constant
        return cls(type_, myClorm.cltopy(payload, value_type))

    def __repr__(self):
        return f"Val({str(self.type_)},{str(self.value)})"


@dataclass(frozen=True, slots=True)
class Ref:
    type_: type_m.BaseType | clingo.Symbol
    value: constant

    def __repr__(self):
        return f"Ref({str(self.type_)},{str(self.value)})"


@dataclass(frozen=True, slots=True)
class Operation:
    op: Operator | Variable | Lambda
    args: myClorm.ImmutableList["Expr"]

    def __repr__(self):
        comma = ","
        return f"{self.op}({comma.join(str(arg) for arg in self.args)})"


@dataclass(frozen=True, slots=True)
class Variable:
    arg: constant

    def __repr__(self):
        return f"{self.arg}"


@dataclass(frozen=True, slots=True)
class Lambda:
    vars: myClorm.ImmutableList[clingo.Symbol]
    expr: "Expr"

    def __repr__(self):
        return f"Lambda({[str(x) for x in self.vars]},{str(self.expr)})"


type ReducedExpr = Bad | Val | Ref | frozenset[ReducedExpr] | tuple[ReducedExpr, ...]  # TODO handle Lambda
type Expr = Bad | Variable | Operation | Python | Val | Ref | Lambda | frozenset[Expr] | tuple[Expr, ...]


TRUE: typing.Final = Val(type_m.BaseType.bool, True)
FALSE: typing.Final = Val(type_m.BaseType.bool, False)
