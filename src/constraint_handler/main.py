import typing
from importlib.resources import files

import clingo
import clingo.script

import constraint_handler.evaluator as evaluator
import constraint_handler.myClorm as myClorm
import constraint_handler.post_processor as post_processor
import constraint_handler.propagator as propagator
import constraint_handler.schemas.atom as atom
import constraint_handler.schemas.core as core
import constraint_handler.schemas.expression as expression
import constraint_handler.schemas.post as post
import constraint_handler.schemas.result as result
import constraint_handler.schemas.solve as solve
import constraint_handler.solver_environment as solver_environment
import flat_ch.main as flat_main
from constraint_handler.engine import Engine, compile
from constraint_handler.ground_output import GroundProgramObserver
from constraint_handler.reasoning_modes.reasoning_modes_propagator import ReasoningMode, ReasoningModesPropagator
from constraint_handler.schemas.type_ import BaseType

module_main = [
    "main",
    "template/variable_involve",
]

m0_context = [
    "0_context/operator",
    "0_context/phase",
    "0_context/python_externals",
    "0_context/types",
]

m1_default_arguments = [
    "1_default_arguments/default_arguments",
]

m2_single_static_assignment = [
    "2_single_static_assignment/statement",
    "2_single_static_assignment/statement_wellformedCheck",
]

m3_sugar = [
    "3_sugar/sugar",
]

m4_variable_safety_checks = [
    "4_analysis/variable_safety_checks/confusing_name",
    "4_analysis/variable_safety_checks/empty_domain",
    "4_analysis/variable_safety_checks/multiple_declarations",
    "4_analysis/variable_safety_checks/reserved_name",
    "4_analysis/variable_safety_checks/undeclared",
]

m4_analysis = [
    "4_analysis/domain",
    "4_analysis/bad/safe",
    "4_analysis/float_normalize/float_normalize",
    "4_analysis/type_checking/type",
    "4_analysis/wf_check/wf_check",
] + m4_variable_safety_checks

m5_presolve = [
    "5_presolve/core",
    "5_presolve/to_core",
    "5_presolve/engine",
    "5_presolve/presolve",
]

m6_module = [
    "6_module/bool_evaluate",
    "6_module/defaults",
    "6_module/ensure",
    "6_module/evaluate",
    # "6_module/finiteDomain",
    # "6_module/optimize",
    "6_module/preference",
    "6_module/set",
    "6_module/value",
]

m6_datatype = [
    "6_solve/compile/bool",
    "6_solve/compile/conditionals",
    "6_solve/compile/equality",
    "6_solve/compile/float",
    "6_solve/compile/int",
    "6_solve/compile/multimap",
    "6_solve/compile/set",
    "6_solve/compile/string",
    "6_solve/compile/type",
]

m6_compile = [
    "6_solve/compile/direct",
    "6_solve/compile/python",
    "6_solve/compile/join",
    "6_solve/compile/meet",
]

m6_compile2 = [
    "6_solve/compile2/bad",
    "6_solve/compile2/boolean",
    "6_solve/compile2/domain",
    "6_solve/compile2/equality",
    "6_solve/compile2/float",
    "6_solve/compile2/int",
    "6_solve/compile2/none",
    "6_solve/compile2/python",
    "6_solve/compile2/set",
    "6_solve/compile2/string",
    "6_solve/compile2/symbol",
    "6_solve/compile2/tuple",
    "6_solve/compile2/value",
    "6_solve/compile2/variables",
]

m6_ground = [
    "6_solve/ground/gringoEval",
]

m6_propagator = [
    "6_solve/propagator/propagator",
]

m6_solve = (
    [
        "6_solve/dispatch",
        "6_solve/finiteDomain",
        "6_solve/optimize",
    ]
    + m6_datatype
    + m6_compile
    + m6_ground
    + m6_propagator
    + m6_compile2
    + m6_module
)

m7_output = [
    "7_output/bad_value",
    "7_output/evaluate",
    "7_output/value",
    "7_output/warning",
]

t_modules = {
    # Every phase in expression must also appear in expression_sequence.
    "expression": ("PHASE", ["sugar", "type_check", "compile", "compile2"]),
    "expression_sequence": ("PHASE", ["defaultArgs", "sugar", "type_check", "compile", "compile2", "implode"]),
    "correction": ("PHASE", ["constantFolding", "float_normalize", "safe", "type_check", "wf_check"]),
}
modules = (
    module_main
    + m0_context
    + m1_default_arguments
    + m2_single_static_assignment
    + m3_sugar
    + m4_analysis
    + m5_presolve
    + m6_solve
    + m7_output
)

python_enabled = False


def _build_fch_environment(environment):
    merged_environment = dict(evaluator._shared_environment)
    if environment is not None:
        merged_environment.update(environment)

    merged_environment.setdefault("solver_environment", solver_environment)
    merged_environment.setdefault("FailIntegrityExn", solver_environment.FailIntegrityExn)
    return merged_environment


def add_to_control(
    ctrl: clingo.Control,
    environment=None,
    _environment_ids=dict(),
    engine: Engine = compile,
    reasoning_mode: ReasoningMode = ReasoningMode.STANDARD,
    ground_output: typing.TextIO | None = None,
):
    """Add encoding logic to the provided Control instance.

    The environment supplies locals for Python statements and expressions.
    Pass an open text stream as ``ground_output`` to dump ground statements
    at the end of each ``ground()`` call.
    """
    if engine.name == "fch":
        flat_main.add_to_control(ctrl, _build_fch_environment(environment), api="ch")
        return

    if ground_output is not None:
        observer = GroundProgramObserver(ctrl, ground_output)
        ctrl.register_observer(observer)
        ctrl.ground = observer.ground

    global python_enabled
    if not python_enabled:
        clingo.script.enable_python()
        python_enabled = True
    for mod in modules:
        file = files("constraint_handler.data").joinpath(f"{mod}.lp")
        ctrl.load(str(file))
    for file_name, map in t_modules.items():
        kw, sub = map
        data = files("constraint_handler.data.template").joinpath(f"{file_name}.lp").read_text()
        for phase in sub:
            ndata = data.replace(kw, phase)
            ctrl.add(ndata)
    if environment is not None:
        eid = id(environment)
        if eid in _environment_ids:
            idx = _environment_ids[eid]
        else:
            idx = len(_environment_ids)
            evaluator._solver_environment[idx] = environment
            _environment_ids[eid] = idx
        ctrl.add(f"main_solverIdentifier({idx}).")
    ctrl.add(engine.program())
    setup_propagator(ctrl, reasoning_mode)


def setup_propagator(ctrl: clingo.Control, reasoning_mode: ReasoningMode):
    prop = propagator.ConstraintHandlerPropagator()
    post_prop = post_processor.OptimizePostProcessingPropagator()

    reasoning_mode_prop = ReasoningModesPropagator(reasoning_mode)

    ctrl.register_propagator(prop)
    ctrl.register_propagator(reasoning_mode_prop)
    ctrl.register_propagator(post_prop)
    prop.get_configuration(ctrl)
    original_solve = ctrl.solve

    def combine_on_model(on_model: typing.Callable[[clingo.Model], bool | None] | None = None):
        def om(model):
            if prop.on_model(model) == False:
                return False
            post_processor.set_optimize_valuation(post_prop, model)
            reasoning_mode_prop.on_model(model)
            post_processor.extend_with_reasoning_mode_atoms(reasoning_mode_prop, model)
            if on_model is not None:
                return on_model(model)

        return om

    def new_solve(*args, **kwargs):
        post_prop.reset_optimize_value_symbols()
        reasoning_mode_prop.prepare(ctrl)
        if len(args) > 1:
            args = (args[0], combine_on_model(args[1])) + args[2:]
        elif "on_model" in kwargs:
            kwargs["on_model"] = combine_on_model(kwargs["on_model"])
        else:
            kwargs["on_model"] = combine_on_model()
        return original_solve(*args, **kwargs)

    ctrl.solve = new_solve


def set_globals(environment=None):
    """The environment argumennt specifies the globals used in the python statements and expressions.
    By default, the globals import the math module.
    Calling set_globals with no arguments clears the globals."""
    if environment is not None:
        evaluator._shared_environment = environment
    else:
        evaluator._shared_environment = dict()


def add_to_globals(environment):
    evaluator._shared_environment.update(environment)


def add_declarations(ctrl: clingo.Control, declarations):
    for declaration in declarations:
        ctrl.add(f"{myClorm.pytocl(declaration)}.")


def add_core(ctrl: clingo.Control, declarations, label=atom.LABEL_ANONYMOUS):
    add_declarations(ctrl, (core.Ch_core(declaration, label) for declaration in declarations))


def add_solve(ctrl: clingo.Control, declarations, label=atom.LABEL_ANONYMOUS):
    add_declarations(ctrl, (solve.Ch_solve(declaration, label) for declaration in declarations))


def add_post(ctrl: clingo.Control, declarations, label=atom.LABEL_ANONYMOUS):
    add_declarations(ctrl, (post.Ch_post(declaration, label) for declaration in declarations))


def find_values(model: clingo.Model):
    return myClorm.findInModel(model, result.ResultAtom)


def find_python_values(model: clingo.Model) -> typing.Mapping[expression.constant, expression.constant | BaseType]:
    """Map variable names directly to native scalars; collection conversion is not implemented."""
    values = {}
    for symbol, record in find_values(model).items():
        if not isinstance(record, result.Value):
            continue
        if not isinstance(record.val, expression.Val) or record.val.type_ in (
            BaseType.set,
            BaseType.multimap,
        ):
            raise NotImplementedError("Native set and multimap conversion is not implemented")
        values[record.name] = (
            symbol.arguments[1].arguments[1] if record.val.type_ == BaseType.symbol else record.val.value
        )
    return values


def find_core(model: clingo.Model, label=None):
    declarations = myClorm.findInModel(model, core.Ch_core)
    return {
        symbol: declaration.declaration
        for symbol, declaration in declarations.items()
        if label is None or declaration.label == label
    }


def find_solve(model: clingo.Model, label=None):
    declarations = myClorm.findInModel(model, solve.Ch_solve)
    return {
        symbol: declaration.declaration
        for symbol, declaration in declarations.items()
        if label is None or declaration.label == label
    }


def find_post(model: clingo.Model, label=None):
    declarations = myClorm.findInModel(model, post.Ch_post)
    return {
        symbol: declaration.declaration
        for symbol, declaration in declarations.items()
        if label is None or declaration.label == label
    }
