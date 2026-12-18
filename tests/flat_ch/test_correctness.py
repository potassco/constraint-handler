import subprocess
from pathlib import Path

import clingo
import pytest

import tests.utils.testing as chut
from constraint_handler import add_to_control
from constraint_handler.engine import fch
from tests.test_encoding import (
    base_tests,
    core_join_tests,
    core_meet_tests,
    core_reasoning_modes_tests,
    ctrl_options,
    engine_tests,
    multimap_tests,
    type_tests,
    warning_tests,
)

REPO_ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture(scope="session", autouse=True)
def generate_flat_ch_files() -> None:
    subprocess.run(["fch", "--generate"], check=True, cwd=REPO_ROOT)


flat_ch_removed_category_tests = set(type_tests + warning_tests + multimap_tests + engine_tests)

flat_ch_currently_not_working_tests = {
    "core/bool_evaluate/absent",
    "core/bool_evaluate/forbidden",
    "core/bool_evaluate/inconsistent",
    "datatype/bool/conj_disj_bad",
    "datatype/bool/conj_disj_mixed",
    "datatype/bool/implication_bad",
    "datatype/bool/leqv_lxor/none",
    "datatype/float/add/none",
    "datatype/float/add/variadic",
    "datatype/float/ceil_floor/none",
    "datatype/float/equality_cross_type",
    "datatype/float/float_div/zero_divisor",
    "datatype/float/int_div/zero_divisor",
    "datatype/float/mod/none",
    "datatype/float/mult/nary",
    "datatype/float/mult/none",
    "datatype/float/mult/recovery",
    "datatype/float/mult/variadic",
    "datatype/float/nary_add",
    "datatype/float/ordering_cross_type",
    "datatype/float/pow/mixed",
    "datatype/float/pow/none",
    "datatype/float/sub/none",
    "datatype/int/equality_cross_type",
    "datatype/int/abs/none",
    "datatype/int/add/basic",
    "datatype/int/add/none",
    "datatype/int/add/variadic",
    "datatype/int/int_div/negative",
    "datatype/int/int_div/none",
    "datatype/int/minus/none",
    "datatype/int/mult/basic",
    "datatype/int/mult/none",
    "datatype/int/mult/variadic",
    "datatype/int/pow/recovery",
    "datatype/int/pow/none",
    "datatype/int/sub/none",
    "datatype/int/ordering_cross_type",
    "datatype/string/concat/none",
    "datatype/string/length/none",
    "datatype/string/order/geq",
    "datatype/string/order/gt",
    "datatype/string/order/leq",
    "datatype/string/order/lt",
    "datatype/string/order/none",
    "datatype/string/order/variable",
    "type/get/basic",  # type_get is not implemented in Flat CH
    "type/get/mixed",  # type_get is not implemented in Flat CH
    "core/conj_bad_none_recovery",
    "core/conditional_assign",
    "core/reasoning_modes",
    "core/reasoning_modes_with_show",
    "core/set_execution_input_alias",
    "core/variable/typed",  # type_get is not implemented in Flat CH
    "expression/python_bad_result",
    "expression/python_extract/basic",
    "expression/python_extract/tuple_containing_bad",
    "expression/python_extract/zero_dependency_check_mode",
    "error/recovery",
    "error/recovery_bool",
    "error/recovery_conditionals",
    "error/recovery_ensure",
    "execution/optional_run",
    "execution/python_augassign_types",
    "execution/python_integrity",
    "execution/python_syntax_error",
    "execution/python_syntax_error_branch_else",
    "execution/python_syntax_error_outputs_bad",
    "execution/warning_spurious",
    "execution/warning_spurious2",
    "expression/alternative_syntax/core",
    "expression/alternative_syntax/lambda",
    "expression/bad_equality",
    "expression/lambda/deeper",
    "expression/lambda/lambdas",
    "expression/lambda/recursive",
    "expression/lambda/zero_args",
    "optimization/multimap_bool",
    "optimization/multimap_float",
    "optimization/multimap_float_precision",
    "optimization/multimap_int",
    "optimization/multimap_labeled_values",
    "optimization/priority",
    "set/fold_bools",
    "set/inter/variadic",
    "set/iterations",
    "set/manipulations",
    "set/membership_nested",
    "set/missing_declare_repair",
    "set/nested",
    "set/selfref",
    "unit/bad_add",
    "unit/bad_concat",
    "unit/bad/bad_float_div",
    "unit/bad/bad_geq",
    "unit/bad/bad_gt",
    "unit/bad/bad_int_div",
    "unit/bad/bad_leq",
    "unit/bad/bad_lt",
    "unit/bad/bad_max",
    "unit/bad/bad_min",
    "unit/bad_float_div",
    "unit/bad_geq",
    "unit/bad_gt",
    "unit/bad_int_div",
    "unit/bad_leq",
    "unit/bad_leqv",
    "unit/bad_lt",
    "unit/bad_lxor",
    "unit/bad_max",
    "unit/bad_min",
    "unit/bad_mult",
    "unit/bad_sub",
    "unit/boolean_conj",
    "unit/boolean_disj",
    "unit/boolean_disj_none_bug",
    "unit/boolean_ite",
    "unit/boolean/boolean_limp",
    "unit/boolean_leqv",
    "unit/boolean_leqv_none_bug",
    "unit/boolean_limp",
    "unit/boolean_limp_none_bug",
    "unit/boolean_lxor",
    "unit/boolean_lxor_none_bug",
    "unit/equality_eq",
    "unit/equality_neq",
    "unit/float_add",
    "unit/float/float_float_div",
    "unit/float/float_geq",
    "unit/float/float_gt",
    "unit/float/float_int_div",
    "unit/float/float_leq",
    "unit/float/float_lt",
    "unit/float/float_max",
    "unit/float/float_min",
    "unit/float_float_div",
    "unit/float_geq",
    "unit/float_gt",
    "unit/float_int_div",
    "unit/float_leq",
    "unit/float_lt",
    "unit/float_max",
    "unit/float_min",
    "unit/float_mult",
    "unit/float_pow",
    "unit/float_sub",
    "unit/int_add",
    "unit/int/int_geq",
    "unit/int/int_gt",
    "unit/int/int_int_div",
    "unit/int/int_leq",
    "unit/int/int_lt",
    "unit/int/int_max",
    "unit/int/int_min",
    "unit/int_geq",
    "unit/int_gt",
    "unit/int_int_div",
    "unit/int_leq",
    "unit/int_lt",
    "unit/int_max",
    "unit/int_min",
    "unit/int_mult",
    "unit/int_pow",
    "unit/int_sub",
    "unit/nullary/python_pythonExtract",
    "unit/python_python",
    "unit/python_pythonExtract",
    "unit/set/set_eq",
    "unit/set/set_neq",
    "unit/set/set_set_isin",
    "unit/set/set_set_notin",
    "unit/set_eq",
    "unit/set_neq",
    "unit/set_set_isin",
    "unit/set_set_notin",
    "unit/set_subset",
    "unit/set_union",
    "unit/string_concat",
    "unit/string_geq",
    "unit/string_gt",
    "unit/string_leq",
    "unit/string_lt",
    "unit/symbol/symbol_geq",
    "unit/symbol/symbol_gt",
    "unit/symbol/symbol_leq",
    "unit/symbol/symbol_lt",
    "unit/symbol_geq",
    "unit/symbol_gt",
    "unit/symbol_leq",
    "unit/symbol_lt",
    "unit/tuple_eq",
    "unit/tuple_neq",
    "unit/unary/bad_abs",
    "unit/unary/bad_add",
    "unit/unary/bad_ceil",
    "unit/unary/bad_floor",
    "unit/unary/bad_hasValue",
    "unit/unary/bad_length",
    "unit/unary/bad_leqv",
    "unit/unary/bad_lxor",
    "unit/unary/bad_minus",
    "unit/unary/boolean_hasValue",
    "unit/unary/boolean_leqv",
    "unit/unary/boolean_lxor",
    "unit/unary/float_abs",
    "unit/unary/float_add",
    "unit/unary/float_ceil",
    "unit/unary/float_floor",
    "unit/unary/float_minus",
    "unit/unary/float_mult",
    "unit/unary/int_abs",
    "unit/unary/int_add",
    "unit/unary/int_ceil",
    "unit/unary/int_floor",
    "unit/unary/int_minus",
    "unit/unary/int_mult",
    "unit/unary/string_length",
    "variable/missing_domain_bad",
}.intersection(base_tests)

# FCH requires statically determined program structure. Both CH and FCH support
# expression-controlled activation of fixed declarations. ASP choices determining
# input statement presence are CH-only; such fixtures belong here, not in
# flat_ch_currently_not_working_tests.
flat_ch_unsupported_tests = {
    "core/custom_globals",
    "core/python_set_bool_brave",
    "core/reasoning_modes_new_strings",
    "core/reasoning_modes_new_nested_sets",
    "core/reasoning_modes_new_deeply_nested_sets",
    "core/reasoning_modes_new_normal_atoms",
    "core/reasoning_modes_new_bool_int",
    "core/reasoning_modes_optional_scalar",
    "core/reasoning_modes_sets",
    "core/reasoning_modes_sets_alternative_sources",
    "execution/python_integrity_should_be_ignored",
    "execution/python_set_empty_equality",
    "expression/python_extract/bad",
    "expression/python_extract/binding_leak",
    "expression/python_extract/dynamic",
    "expression/python_extract/set_compound_input",
    "expression/python_extract/set_compound_output",
    "expression/python_extract/set_input",
    "expression/python_extract/set_output",
    "expression/python_extract/set_projection",
    "expression/python_extract/static",
    "expression/python_extract/succeeds",
    "expression/tuple",
    "expression/tuple_arity_mismatch",
    "expression/tuple_computed_equality",
    "expression/tuple_extra",
    "expression/tuple_nested",
    "optimization/preferences",
    "python/dynamic",
    "python/set_output",
    "variable/dynamic_type",
    "variable/parallel_declaration",
}.intersection(base_tests)

flat_ch_supported_tests = [
    name
    for name in base_tests
    if name not in flat_ch_removed_category_tests
    and name not in flat_ch_currently_not_working_tests
    and name not in flat_ch_unsupported_tests
]

flat_ch_supported_core_tests = [name for name in flat_ch_supported_tests if name.startswith("core/")]
flat_ch_supported_non_core_tests = [name for name in flat_ch_supported_tests if not name.startswith("core/")]
flat_ch_skipped_core_tests = [
    (
        pytest.param(name, id=name, marks=pytest.mark.skip(reason="join and meet are not supported by FCH"))
        if name in core_join_tests or name in core_meet_tests or name in core_reasoning_modes_tests
        else name
    )
    for name in flat_ch_supported_core_tests
]


def solve_with_flat_ch(name: str, test, extra_args: list[str], expected_stats: dict[str, str] = {}):
    ctl = clingo.Control([*ctrl_options, *extra_args, "--stats=2"])
    add_to_control(ctl, {}, engine=fch)
    if name.startswith("tests/correctness/optimization/"):
        ctl.add("base", [], "_fch_enable_optimize_value_output.")

    ctl.load(name + ".lp")
    ctl.ground()

    if not test.outcome().is_certain() or expected_stats:
        ctl.solve(
            on_core=test.on_core,
            on_finish=test.on_finish,
            on_model=test.on_model,
            on_unsat=test.on_unsat,
            on_statistics=test.on_statistics,
        )
        chut.assert_statistics(ctl.statistics, expected_stats)


def run_test(name: str):
    file_name = "tests/correctness/" + name
    expectations, expected_stats = chut.build_expectations(file_name)
    for test, extra_options in expectations:
        solve_with_flat_ch(file_name, test, extra_options.clingo_options, expected_stats if not extra_options else {})
        test.assert_()


@pytest.mark.parametrize(
    "name",
    flat_ch_supported_non_core_tests,
)
def test_flat_ch_correctness(name: str):
    run_test(name)


@pytest.mark.parametrize(
    "name",
    flat_ch_skipped_core_tests,
)
def test_flat_ch_core_correctness(name: str):
    run_test(name)
