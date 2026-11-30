"""Load grounded variable declarations and values for the propagator."""

from collections.abc import Callable
from typing import cast

import clingo
from clingo import Symbol

import constraint_handler.schemas.propagator_atom as prop_atom
from constraint_handler import myClorm
from constraint_handler.propagator.PropagatorConstants import OTHER_ENGINE_VAR_NAME, propagator_warning_t
from constraint_handler.propagator.PropagatorVariables import (
    BoolEvaluateVariable,
    DictVariable,
    EvaluateVariable,
    SetVariable,
    SharedValue,
    Variable,
    VariableManager,
)
from constraint_handler.schemas import expression, internal, type_, warning


def load_variables(
    init: clingo.PropagateInit,
    manager: VariableManager,
    errors: propagator_warning_t,
    add_watch: Callable[[int], None],
) -> None:
    """Load declarations and cross-engine values in dependency order.

    Args:
        init: Clingo propagation initialization object.
        manager: Manager receiving loaded variables.
        errors: Collection receiving input warnings.
        add_watch: Register a watch while respecting check-only mode.
    """
    get_variable_interface(init, manager)
    get_variables(init, manager, errors, add_watch)
    get_bool_evaluate(init, manager, add_watch)
    get_set_declarations(init, manager, add_watch)
    get_multimap_declarations(init, manager, add_watch)
    get_engine_variables(init, manager, errors, add_watch)


def load_evaluations(
    init: clingo.PropagateInit,
    manager: VariableManager,
    evaluate_variables: list[EvaluateVariable],
    shared_values: list[SharedValue],
    add_watch: Callable[[int], None],
) -> None:
    """Load explicit evaluations after objective expressions are registered.

    Args:
        init: Clingo propagation initialization object.
        manager: Manager receiving loaded variables.
        evaluate_variables: Collection receiving explicit evaluations.
        shared_values: Collection receiving shared-value declarations.
        add_watch: Register a watch while respecting check-only mode.
    """
    get_evaluate(init, manager, evaluate_variables, add_watch)
    get_shared_values(init, shared_values)


def get_engine_variables(
    ctl: clingo.PropagateInit,
    manager: VariableManager,
    errors: propagator_warning_t,
    add_watch: Callable[[int], None],
) -> None:
    """
    Load atoms that represent the values of variables from the input program.

    This reads `_se_value`, `_set_contains`, and `Multimap_value` atoms and updates the
    corresponding variables with the assigned values.
    This is used for variables whose values are defined by other engines

    Args:
        ctl: Clingo PropagateInit object.
        manager: Manager receiving loaded variables.
        errors: Collection receiving input warnings.
        add_watch: Register a watch while respecting check-only mode.
    """
    if len(manager) == 0:
        # if there are no variables, we can skip this part since propagator is not used
        return
    value_atoms = myClorm.findInPropagateInit(ctl, internal._se_value)
    set_value_atoms = myClorm.findInPropagateInit(ctl, internal._set_contains)
    multimap_value_atoms = myClorm.findInPropagateInit(ctl, prop_atom.Multimap_value)

    for atom, _literal in value_atoms.items():
        if not isinstance(atom.expr, expression.Variable):
            # ignore other stuff
            continue

        # if it is a variable, get the symbol for it
        _name = myClorm.pytocl(atom.expr).arguments[0]
        if _name not in manager:
            if (
                isinstance(atom.val, internal.Ref)
                and isinstance(atom.val.expr, expression.Variable)
                and atom.val.expr == atom.expr
            ):
                # If the set references itself, it should get its values later from _set_contains,
                # Here, we make the set variable
                # TODO: make a difference for sets and multimaps,
                # currently, Ref is only implemented for sets so we do nothing for multimaps here
                manager.add_variable(_name, SetVariable(OTHER_ENGINE_VAR_NAME, _name, _literal))
                add_watch(_literal)
                add_watch(-_literal)
                manager.add_literal_var(_literal, manager.get_variable(_name, SetVariable.__name__))
                continue
            # If the value references something else, or it is not a reference,
            # we make a normal variable and add the value to it,
            manager.add_variable(_name, Variable(OTHER_ENGINE_VAR_NAME, _name))

        variable: Variable = cast(Variable, manager.get_variable(_name, Variable.__name__))
        expr: expression.Expr = atom.val.expr if isinstance(atom.val, internal.Ref) else atom.val

        value = manager.get_variable_value(expr, _literal)
        variable.add_value(value, _literal)
        manager.add_expr_owner(value, variable)

        add_watch(_literal)
        add_watch(-_literal)
        manager.add_literal_var(_literal, manager.get_variable(_name, Variable.__name__))

    for atom, _literal in set_value_atoms.items():
        if not isinstance(atom.expr, expression.Variable):
            continue
        _name = myClorm.pytocl(atom.expr).arguments[0]

        if _name not in manager:
            errors.append(
                warning.Warning(
                    warning.Variable(warning.VariableWarning.undeclared),  # ty:ignore[unresolved-attribute]
                    (_name,),
                    f"Warning: Got set value of another engine for variable that does not exist! Ignoring value {_name}, {atom.val}.",
                )
            )
            continue

        set_variable = cast(SetVariable, manager.get_variable(_name, SetVariable.__name__))

        expr: expression.Expr = atom.val.expr if isinstance(atom.val, internal.Ref) else atom.val

        value = manager.get_variable_value(expr, _literal)
        set_variable.add_value(value, None)
        manager.add_expr_owner(value, set_variable)
        add_watch(_literal)
        add_watch(-_literal)

    for atom, _literal in multimap_value_atoms.items():
        name = atom.name
        if name not in manager:
            multimap_variable = DictVariable(OTHER_ENGINE_VAR_NAME, name, _literal)
            manager.add_variable(name, multimap_variable)
        else:
            if manager.has_var_type(name, DictVariable.__name__):
                # TODO: fix issue where value(myvar, ref(dict...)) makes a variable when it should not
                multimap_variable = DictVariable(OTHER_ENGINE_VAR_NAME, name, _literal)
                manager.add_variable(name, multimap_variable)
            multimap_variable = cast(DictVariable, manager.get_variable(name, DictVariable.__name__))

        key_value = manager.get_variable_value(atom.key, 1)
        value = manager.get_variable_value(atom.cst, _literal)
        multimap_variable.add_value(key_value, value)
        manager.add_expr_owner(key_value, multimap_variable)
        manager.add_expr_owner(value, multimap_variable)

        add_watch(_literal)
        add_watch(-_literal)
        manager.add_literal_var(_literal, manager.get_variable(name, DictVariable.__name__))


def get_variable_interface(ctl: clingo.PropagateInit, manager: VariableManager) -> None:

    user_var_names = myClorm.findInPropagateInit(ctl, prop_atom.Propagator_variable_interface)

    for atom in user_var_names:
        manager.add_user_variable_name(atom.variable)


def get_variables(
    ctl: clingo.PropagateInit,
    manager: VariableManager,
    errors: propagator_warning_t,
    add_watch: Callable[[int], None],
) -> None:
    """
    Load base variable declarations/definitions/domains from ASP facts.

    Reads variable-related atoms and creates/extends `Variable` instances.
    Note that nogoods are added to prevent True assignments to values that are parts of domains that are assigned False.

    Args:
        ctl: Clingo PropagateInit object.
        manager: Manager receiving loaded variables.
        errors: Collection receiving input warnings.
        add_watch: Register a watch while respecting check-only mode.
    """
    var_declares = myClorm.findInPropagateInit(ctl, prop_atom.Propagator_variable_declare)
    var_defines = myClorm.findInPropagateInit(ctl, prop_atom.Propagator_variable_define)
    var_domains = myClorm.findInPropagateInit(ctl, prop_atom.Propagator_variable_domain)

    from_facts_literals: dict[Symbol, int] = {}
    for declaration, _literal in var_declares.items():
        symbol_var = declaration.name
        if not manager.has_var_type(symbol_var, Variable.__name__):
            manager.add_variable(
                symbol_var, Variable(declaration.label, symbol_var, symbol_var in manager.user_variable_names)
            )
        else:
            print(
                f"Warning!!: Variable {symbol_var} was defined via declare at least 2 times! This may cause unexpected behavior."
            )

        variable: Variable = cast(Variable, manager.get_variable(symbol_var, Variable.__name__))

        add_watch(_literal)
        add_watch(-_literal)

        manager.add_literal_var(_literal, variable)

        if isinstance(declaration.domain, prop_atom.FromFacts):
            from_facts_literals[symbol_var] = _literal
        else:
            errors.append(
                warning.Warning(
                    warning.Propagator(),
                    (symbol_var,),
                    f"Unknown domain type '{declaration.domain}' for variable '{symbol_var}'",
                )
            )

    for definition, _literal in var_defines.items():
        symbol_var = definition.name
        if not manager.has_var_type(symbol_var, Variable.__name__):
            define_variable = Variable(definition.label, symbol_var, symbol_var in manager.user_variable_names)
            manager.add_variable(symbol_var, define_variable)

        define_variable: Variable = cast(Variable, manager.get_variable(symbol_var, Variable.__name__))
        value = manager.get_variable_value(definition.value, _literal)
        define_variable.add_value(value, _literal)
        manager.add_expr_owner(value, define_variable)
        add_watch(_literal)
        add_watch(-_literal)

        # TODO: make sure we dont need this literal being watched for Variables
        # self.literal2var.setdefault(_literal, []).append(define_variable)
        # here we dont add a nogood since its the same literal

    for domain, _literal in var_domains.items():
        # These values are assigned the "from_facts" domain literal for the given variable
        if not manager.has_var_type(domain.name, Variable.__name__):
            continue
        domain_variable: Variable = cast(Variable, manager.get_variable(domain.name, Variable.__name__))

        domain_literal = from_facts_literals[domain.name]
        value = manager.get_variable_value(domain.value, _literal)
        domain_variable.add_value(value, _literal)
        manager.add_expr_owner(value, domain_variable)
        add_watch(_literal)
        add_watch(-_literal)

        ctl.add_clause([-_literal, domain_literal])
        # literal defining the domain should also be included, not just the variable declaration literal!
        # ctl.add_clause([-literal, _literal])

        # self.literal2var.setdefault(_literal, []).append(domain_variable)

    for var in manager.get_variables_by_type(Variable.__name__):
        var = cast(Variable, var)
        if len(var.expressions) == 0:
            value = manager.get_variable_value(expression.Bad.bad, 1)
            var.add_value(value, 1)
            manager.add_expr_owner(value, var)


def get_shared_values(ctl: clingo.PropagateInit, shared_values: list[SharedValue]) -> None:
    """
    Load shared value declarations from ASP facts and create SharedValueVariable instances.

    Args:
        ctl: Clingo PropagateInit object.
        shared_values: Collection receiving shared-value declarations.
    """

    shared_value_atoms = myClorm.findInPropagateInit(ctl, prop_atom.Propagator_share_value)
    for atom, literal in shared_value_atoms.items():
        shared_value_var: SharedValue = SharedValue(atom.expr, literal)

        shared_values.append(shared_value_var)


def get_evaluate(
    ctl: clingo.PropagateInit,
    manager: VariableManager,
    evaluate_variables: list[EvaluateVariable],
    add_watch: Callable[[int], None],
) -> None:
    """
    Load `evaluate` atoms into `EvaluateVariable` instances.
    Also load "bool_evaluate" atoms and create the corresponding variables.

    Args:
        ctl: Clingo PropagateInit object.
        manager: Manager receiving loaded variables.
        evaluate_variables: Collection receiving explicit evaluations.
        add_watch: Register a watch while respecting check-only mode.
    """

    evaluate_atoms = myClorm.findInPropagateInit(ctl, prop_atom.Propagator_evaluate)
    for atom, literal in evaluate_atoms.items():
        var = EvaluateVariable(atom.ref, atom.expr, literal)
        evaluate_variables.append(var)


def get_bool_evaluate(
    ctl: clingo.PropagateInit,
    manager: VariableManager,
    add_watch: Callable[[int], None],
) -> None:
    """
    Load `evaluate` atoms into `EvaluateVariable` instances.
    Also load "bool_evaluate" atoms and create the corresponding variables.

    Args:
        ctl: Clingo PropagateInit object.
        manager: Manager receiving loaded variables.
        evaluate_variables: Collection receiving explicit evaluations.
        add_watch: Register a watch while respecting check-only mode.
    """

    bool_evaluate_atoms = myClorm.findInPropagateInit(ctl, prop_atom.Propagator_bool_evaluate)
    bool_evaluated_atoms = myClorm.findInPropagateInit(ctl, internal._propagator_bool_evaluated)

    true_val = expression.Val(type_.BaseType.bool, True)  # ty:ignore[unresolved-attribute]
    false_val = expression.Val(type_.BaseType.bool, False)  # ty:ignore[unresolved-attribute]

    for atom, literal in bool_evaluate_atoms.items():
        b_vals = {}
        for evaluated, b_literal in bool_evaluated_atoms.items():
            if evaluated.expr == atom.expr:
                b_vals[evaluated.value] = b_literal
                # self.add_watch(b_literal)
                # self.add_watch(-b_literal)

        value = manager.get_variable_value(atom.expr, literal)
        bool_var = BoolEvaluateVariable(
            atom.label,
            value,
            b_vals[true_val],
            b_vals[false_val],
            b_vals[expression.Bad.bad],
        )
        manager.add_expr_owner(value, bool_var)

        add_watch(literal)
        add_watch(-literal)
        manager.add_literal_var(literal, bool_var)
        # for blit in b_vals.values():
        #     self.literal2var.setdefault(blit, []).append(bool_var)
        # Var name is given here so it works well with the rest of the system
        # It should do nothing and also should never appear in any assignments!!
        manager.add_variable(bool_var.var, bool_var)


def get_set_declarations(ctl: clingo.PropagateInit, manager: VariableManager, add_watch: Callable[[int], None]) -> None:
    """
    Load set declarations and assignments from ASP facts.

    Args:
        ctl: Clingo propagation initializer.
        manager: Manager receiving loaded variables.
        add_watch: Register a watch while respecting check-only mode.
    """

    declares = myClorm.findInPropagateInit(ctl, prop_atom.Propagator_set_declare)
    for declaration, literal in declares.items():
        variable = SetVariable(
            declaration.label,
            declaration.name,
            literal,
            is_user_variable=declaration.name in manager.user_variable_names,
        )
        manager.add_variable(declaration.name, variable)
        manager.add_literal_var(literal, variable)

        add_watch(literal)
        add_watch(-literal)

    assigns = myClorm.findInPropagateInit(ctl, prop_atom.Propagator_set_assign)
    for assignment, literal in assigns.items():
        try:
            setvar: SetVariable = cast(SetVariable, manager.get_variable(assignment.name, SetVariable.__name__))
        except KeyError:
            continue
        condition_value = manager.get_variable_value(assignment.condition, literal)
        value = manager.get_variable_value(assignment.member, literal)
        setvar.add_value(value, condition_value)
        manager.add_expr_owner(value, setvar)
        manager.add_expr_owner(condition_value, setvar)

        add_watch(literal)
        add_watch(-literal)


def get_multimap_declarations(
    ctl: clingo.PropagateInit, manager: VariableManager, add_watch: Callable[[int], None]
) -> None:
    """
    Load multimap (dict) declarations and assignments from ASP facts.

    Args:
        ctl: Clingo PropagateInit object.
        manager: Manager receiving loaded variables.
        add_watch: Register a watch while respecting check-only mode.
    """
    declares = myClorm.findInPropagateInit(ctl, prop_atom.Propagator_multimap_declare)
    for declaration, literal in declares.items():
        variable = DictVariable(
            declaration.label,
            declaration.name,
            literal,
            is_user_variable=declaration.name in manager.user_variable_names,
        )
        manager.add_variable(declaration.name, variable)
        manager.add_literal_var(literal, variable)

        add_watch(literal)
        add_watch(-literal)

    assigns = myClorm.findInPropagateInit(ctl, prop_atom.Propagator_multimap_assign)
    for assignment, literal in assigns.items():
        try:
            dictvar: DictVariable = cast(DictVariable, manager.get_variable(assignment.name, DictVariable.__name__))
        except KeyError:
            continue
        key_value = manager.get_variable_value(assignment.key, 1)
        value = manager.get_variable_value(assignment.val, literal)
        condition_value = manager.get_variable_value(assignment.condition, literal)
        dictvar.add_value(key_value, value, condition_value)
        manager.add_expr_owner(key_value, dictvar)
        manager.add_expr_owner(value, dictvar)
        manager.add_expr_owner(condition_value, dictvar)

        add_watch(literal)
        add_watch(-literal)
