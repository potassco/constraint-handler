from __future__ import annotations

import itertools
from dataclasses import fields, is_dataclass, replace
from typing import Any, Callable, Protocol

import clingo
from clingo import Function

from flat_ch.core.domain import (
    DeclarationKind,
    ExecutionDeclare,
    Expression,
    ILambda,
    ILambdaCall,
    ISetAssign,
    ISetBaseDomain,
    IValue,
    IVariableDeclare,
    IVariableDefine,
    IVariableDomain,
    IVariableRef,
    ProgramInput,
    VariableDefault,
)
from flat_ch.core.serialization import SerializerProtocol
from flat_ch.core.ssa import SSA
from flat_ch.core.types import Type


class RegistrationProtocol(Protocol):
    def register(self, term: clingo.Symbol) -> clingo.Number: ...


def native_static_result() -> clingo.Symbol:
    return Function("registered_ir_ready", [])


def _substitute_lambda_parameters(expression: Any, bindings: dict[str | clingo.Symbol, Expression]) -> Any:
    if isinstance(expression, IVariableRef):
        return bindings.get(expression.name, expression)
    if isinstance(expression, ILambda):
        scoped_bindings = {name: value for name, value in bindings.items() if name not in expression.parameters}
        return replace(expression, body=_substitute_lambda_parameters(expression.body, scoped_bindings))
    if isinstance(expression, tuple):
        return tuple(_substitute_lambda_parameters(item, bindings) for item in expression)
    if is_dataclass(expression):
        return replace(
            expression,
            **{
                field.name: _substitute_lambda_parameters(getattr(expression, field.name), bindings)
                for field in fields(expression)
                if field.init
            },
        )
    return expression


def _lower_lambda_calls(
    value: Any,
    definitions: dict[str | clingo.Symbol, ILambda],
    active_calls: tuple[str | clingo.Symbol, ...] = (),
) -> Any:
    if isinstance(value, ILambdaCall):
        if isinstance(value.function, ILambda):
            function = value.function
            function_name = None
        else:
            function_name = value.function
            function = definitions.get(function_name)
            if function is None:
                raise ValueError(f"Undefined lambda: {function_name}")
            if function_name in active_calls:
                raise ValueError(f"Recursive lambda call: {function_name}")

        if len(function.parameters) != len(value.arguments):
            raise ValueError(f"Lambda expects {len(function.parameters)} arguments, got {len(value.arguments)}")

        arguments = tuple(_lower_lambda_calls(argument, definitions, active_calls) for argument in value.arguments)
        bindings = dict(zip(function.parameters, arguments, strict=True))
        body = _substitute_lambda_parameters(function.body, bindings)
        next_active_calls = active_calls if function_name is None else (*active_calls, function_name)
        return _lower_lambda_calls(body, definitions, next_active_calls)

    if isinstance(value, ILambda):
        raise ValueError("Lambda values are only supported when called directly or by a named lambda")
    if isinstance(value, tuple):
        return tuple(_lower_lambda_calls(item, definitions, active_calls) for item in value)
    if is_dataclass(value):
        return replace(
            value,
            **{
                field.name: _lower_lambda_calls(getattr(value, field.name), definitions, active_calls)
                for field in fields(value)
                if field.init
            },
        )
    return value


class ProgramRegistry:
    """The core data store.

    It doesn't know about ASP syntax variations; it only stores clean IR.
    """

    def __init__(
        self,
        registration_factory: Callable[[ProgramRegistry, SerializerProtocol], RegistrationProtocol],
        serializer: SerializerProtocol,
    ) -> None:
        self.sequential_inputs: list[ProgramInput] = []
        self.serializer = serializer
        self.current_registration_id: int | None = None
        self._registration_ids = itertools.count(1)
        self._ssa = SSA()
        self._registration = registration_factory(self, serializer)

    def register(self, term: clingo.Symbol) -> clingo.Number:
        reg_id = next(self._registration_ids)
        self.current_registration_id = reg_id
        try:
            self._registration.register(term)
        finally:
            self.current_registration_id = None
        return clingo.Number(reg_id)

    def get_program_ir(self) -> list[ProgramInput]:
        sequential_inputs = self._lower_named_lambdas()
        declared_names = {node.name for node in sequential_inputs if isinstance(node, IVariableDeclare)}
        domain_names = {node.name for node in sequential_inputs if isinstance(node, IVariableDomain)}
        declarations: list[ProgramInput] = []
        for node in sequential_inputs:
            if (
                isinstance(node, (IVariableDefine, IVariableDomain, VariableDefault))
                and node.name not in declared_names
            ):
                declarations.append(
                    IVariableDeclare(
                        node.name,
                        registration_id=node.registration_id,
                        declaration_kind=(
                            DeclarationKind.DOMAIN if node.name in domain_names else DeclarationKind.DEFINITION
                        ),
                    )
                )
        return declarations + sequential_inputs

    def _lower_named_lambdas(self) -> list[ProgramInput]:
        definitions: dict[str | clingo.Symbol, ILambda] = {}
        sequential_inputs: list[ProgramInput] = []
        for node in self.sequential_inputs:
            if isinstance(node, IVariableDefine) and isinstance(node.expression, ILambda):
                if node.condition != IValue(Type.BOOL, True):
                    raise ValueError(f"Conditional lambda definition is not supported: {node.name}")
                if node.name in definitions and definitions[node.name] != node.expression:
                    raise ValueError(f"Multiple lambda definitions for {node.name}")
                definitions[node.name] = node.expression
            else:
                sequential_inputs.append(node)

        if definitions:
            sequential_inputs = [
                node
                for node in sequential_inputs
                if not (isinstance(node, IVariableDeclare) and node.name in definitions)
            ]

        return [_lower_lambda_calls(node, definitions) for node in sequential_inputs]

    def debug_print(self, mode: str) -> None:
        program_ir = self.get_program_ir()
        print(f"[FCH IR:{mode}] declarations={len(program_ir)}")
        for decl in program_ir:
            print(f"[FCH IR:{mode}] {decl}")

    def update_var(
        self,
        name: str,
        domain_extensions: tuple[tuple[Expression, Expression], ...],
        condition: Expression = IValue(Type.BOOL, True),
        declaration_kind: DeclarationKind = DeclarationKind.DOMAIN,
    ) -> None:
        self.sequential_inputs.append(IVariableDeclare(name, condition, self.current_registration_id, declaration_kind))
        for expression, domain_condition in domain_extensions:
            self.update_domain(name, expression, domain_condition)

    def update_domain(self, name: str, expression: Expression, condition: Expression = IValue(Type.BOOL, True)) -> None:
        self.sequential_inputs.append(IVariableDomain(name, expression, condition, self.current_registration_id))

    def update_set_base_domain(
        self, name: str, expression: Expression, condition: Expression = IValue(Type.BOOL, True)
    ) -> None:
        self.sequential_inputs.append(ISetBaseDomain(name, expression, condition))

    def update_set_assign(
        self, name: str, expression: Expression, condition: Expression = IValue(Type.BOOL, True)
    ) -> None:
        self.sequential_inputs.append(ISetAssign(name, expression, condition))

    def add_execution(self, execution: ExecutionDeclare) -> None:
        """Pipes an execution block directly through SSA and appends pure IR nodes."""
        lowered_inputs: list[ProgramInput] = self._ssa.apply(execution)
        self.sequential_inputs.extend(lowered_inputs)
