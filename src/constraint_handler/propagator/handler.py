from collections.abc import Iterable, Sequence

import clingo

import constraint_handler.schemas.propagator_atom as prop_atom
from constraint_handler import evaluator, myClorm
from constraint_handler.propagator import variable_loader
from constraint_handler.propagator.model_builder import ModelBuilder
from constraint_handler.propagator.optimization_modes import OptimizationModeHandler
from constraint_handler.propagator.PropagatorConstants import (
    OTHER_ENGINE_VAR_NAME,
    PROPAGATOR_CHECK_MODE_ATOM,
    EvaluationResult,
    ValueStatus,
    propagator_warning_t,
)
from constraint_handler.propagator.PropagatorVariables import (
    EvaluateVariable,
    Evaluations,
    OptimizationHandler,
    SharedValue,
    VariableManager,
    VariableType,
    VariableValue,
    is_evaluation_possible,
)
from constraint_handler.propagator.reasoning_modes import ReasoningModeHandler
from constraint_handler.schemas import expression, internal, result, warning


class ConstraintHandlerPropagator(clingo.Propagator):
    """
    Propagator that evaluates constraint_handler variables during solving.

    The propagator maintains a mapping from clingo symbols and solver literals to
    variable objects (see `constraint_handler.propagator.PropagatorVariables`). During
    propagation/check it evaluates affected variables, checks ensure constraints,
    and can add nogoods for conflicts or for pruning based on optimization or reasoning mode(brave/cautious).

    Attributes:
        variable_manager: Manager for all variables and their associations.
        evaluations: Collection of evaluated expressions and their results.
        evaluatevars: List of `EvaluateVariable` instances to evaluate.
        optimization: Controller for objective sums, pruning, and optimal-model enumeration.
        shared_values: Collection of shared-value declarations.
        environment: Evaluation environment built from solver identifier.
        check_only: If True, `propagate` becomes a no-op. Will only evaluate variables in `check`.
        errors: Warnings collected while evaluating variables or reading the input program.
        configuration_errors: Collection of configuration-related warnings.
        reasoning_mode_handler: Handler for reasoning mode (standard, brave, cautious).
        python_model: Stores the python-level model for output.
        nogood_queue: Queue of nogoods to be added during propagation.
        forbidden_warnings: Mapping from warning kinds to their literals.
        ignored_warnings: Mapping from warning kinds to their literal and truth value in the solver.
        watches: Set of solver literals being watched.
    """

    def __init__(self) -> None:
        """
        Initialize the propagator.
        """
        self.variable_manager: VariableManager = VariableManager()
        self.evaluations: Evaluations = Evaluations()

        self.evaluatevars: list[EvaluateVariable] = []

        self.optimization: OptimizationModeHandler = OptimizationModeHandler()
        self.shared_values: list[SharedValue] = []

        self.environment: myClorm.ImmutableList[expression.constant] = myClorm.ImmutableList()

        self.check_only = False

        self.errors: propagator_warning_t = []
        self.configuration_errors: propagator_warning_t = []

        self.reasoning_mode_handler = ReasoningModeHandler()
        self.python_model: set[result.ResultAtom] | None = None

        self.nogood_queue: list[Iterable[int]] = []

        self.forbidden_warnings: dict[warning.Kind, int] = {}
        self.ignored_warnings: dict[warning.Kind, tuple[int, bool]] = {}

        self.watches: set[int] = set()

    def get_configuration(self, ctl: clingo.Control) -> None:
        """
        Read clingo configuration and initialize reasoning and optimization settings.

        The mode handlers configure their respective encodings and report incompatible heuristics.

        Args:
            ctl: Clingo control instance.
        """
        self.reasoning_mode_handler.configure(ctl)
        self.optimization.configure(ctl)

    def _reset_init_state(self, check_only: bool) -> None:
        """Reset state derived from the current solver initialization."""
        self.variable_manager = VariableManager()
        self.evaluations = Evaluations()
        self.evaluatevars.clear()
        self.optimization.reset()
        self.reasoning_mode_handler.reset()
        self.environment = {}
        self.errors.clear()
        self.errors.extend(self.configuration_errors)
        self.check_only = check_only
        self.shared_values.clear()
        self.nogood_queue.clear()
        self.forbidden_warnings.clear()
        self.ignored_warnings.clear()
        self.watches.clear()
        self.python_model = None

    def init(self, init: clingo.PropagateInit) -> None:
        """
        Function implementing the init method of a Propagator.
        See clingo Propagator documentation for more details.

        Args:
            init: Clingo PropagateInit object
        """
        self._reset_init_state(PROPAGATOR_CHECK_MODE_ATOM in init.symbolic_atoms)

        init.check_mode = clingo.PropagatorCheckMode.Total

        self.get_solver_identifier(init)

        variable_loader.load_variables(init, self.variable_manager, self.errors, self.add_watch)
        self.optimization.get_optimization_sums(init, self.variable_manager.get_variable_value, self.add_watch)
        variable_loader.load_evaluations(
            init, self.variable_manager, self.evaluatevars, self.shared_values, self.add_watch
        )

        self.set_parents()

        self.reasoning_mode_handler.add_helper_atoms(init, self.variable_manager.get_variables())
        self.optimization.add_helper_atoms(init, self.add_watch)

        self.variable_manager.compute_ranks()

        # valuations = self.preprocess()
        # self.ensure_pairs_dict = self.ensure_pairs(valuations)

        # self.apply_preprocessing(valuations, init)

        self.evaluations.init(list(self.variable_manager.get_variables()))

        self.add_watches_to_ctl(init)

        # run propagate with literal 1
        # We do this explicitly here since it does not happen on solve calls after the first one
        self.propagate(init, [1])

        # if optimization is used add the arning to the configuration warnings
        if self.optimization.enabled:
            for _warning in self.optimization.warnings:
                self.configuration_errors.append(_warning)

        # if we handle any variables, then we add the reasoning mode warnings
        if len(self.variable_manager) > 0:
            for _warning in self.reasoning_mode_handler.warnings:
                self.configuration_errors.append(_warning)

        self.get_forbidden_warnings(init)

    def add_watch(self, lit: int) -> None:
        """
        Add a watch literal to the set of watched literals if check_only is disabled

        Args:
            lit: Literal to watch.
        """
        if not self.check_only:
            self.watches.add(lit)

    def add_watches_to_ctl(self, ctl: clingo.PropagateInit) -> None:
        """
        Register all watch literals

        Args:
            ctl: Clingo PropagateInit object.
        """
        for lit in self.watches:
            ctl.add_watch(lit)

    def check(self, control: clingo.PropagateControl) -> None:
        """
        Perform a full consistency check using the current solver assignment.

        This evaluates all variables, checks ensure constraints and forbidden
        warnings, and applies optimization pruning by adding nogoods when
        necessary.

        Args:
            control: Clingo PropagateControl object.
        """
        if self.add_nogoods_from_queue(control):
            # backtracking due to nogoods in queue
            return

        if self.check_only:
            # Since there are no watches, undo is never called
            # Hence, we undo stuff here
            # This is probably severly inefficient as we re-evaluate everything every time
            # maybe there is a way to do this more efficiently?
            if self.optimization.activate_equal_stage(control.assignment):
                # if we are now in the second stage of optimization,
                # we can now look for equal valued solutions
                print("Now in optimization stage 2, looking for equal or better solutions")

            self.reset_evaluations(0)

            to_evaluate: set[VariableType] = set()
            to_evaluate_expressions: set[VariableValue] = set()
            for var in self.variable_manager.get_variables():
                if var.get_value() == ValueStatus.NOT_SET:
                    # print("var checking in check: ", var)
                    to_evaluate.add(var)

            for expr in self.variable_manager.get_all_expressions():
                if expr.value == ValueStatus.NOT_SET:
                    to_evaluate_expressions.add(expr)

            backtrack = self.evaluated_solver_assignment(control, to_evaluate, to_evaluate_expressions)

            if backtrack:
                # backtracking due to conflicts in evaluation of variables
                return

        # If not backtracking, check optimization sums
        backtrack = self.evaluate_optimization_sum(control)
        if backtrack:
            # backtracking due to optimization sum being worse than best value
            return

        if control.assignment.is_total:
            self.check_total(control)

    def check_total(self, control: clingo.PropagateControl) -> None:
        """
        Handle a total assignment.

        This evaluates `evaluate` atoms, updates the python-side model for
        brave/cautious reasoning, and updates the incumbent objective value.

        Args:
            control: Clingo PropagateControl object.
        """
        self.check_evaluate(control)
        self.check_shared_values(control)
        self.handle_warning_ignore(control)
        backtrack = self.evaluate_model(control)
        if backtrack:
            # backtracking due to brave/cautious model being updated
            return

        # if everything is good, we update the best value
        # TODO: Maybe we have to move this next stuff to the on_model function
        # in case there are multiple propagators?
        best_value_update = self.optimization.update_best_value()
        if best_value_update is not None:
            old_value, new_value = best_value_update
            print(f"New best optimization value found: {new_value} (old: {old_value})")

    def handle_warning_ignore(self, ctl: clingo.PropagateControl) -> None:
        for __warning, (literal, observed) in self.ignored_warnings.items():
            if ctl.assignment.is_true(literal):
                self.ignored_warnings[__warning] = (literal, True)
            else:
                self.ignored_warnings[__warning] = (literal, False)

    def evaluate_model(self, ctl: clingo.PropagateControl) -> bool:
        """
        Update and (if needed) refine the accumulated python model.

        In STANDARD mode this only rebuilds the python model and never
        backtracks. In BRAVE/CAUTIOUS mode, the model is accumulated across
        models and nogoods may be enqueued to force progress between stages.

        Args:
            ctl: Clingo propagation control.

        Returns:
            bool: True if nogoods were added and propagation should stop.
        """
        self.update_python_model()
        assert self.python_model is not None
        model, nogoods, enqueue_now = self.reasoning_mode_handler.process_model(
            self.python_model,
            ctl,
            lambda symbol: self.variable_manager[symbol].values(),
            self.get_reasons,
        )
        self.python_model = model
        self.nogood_queue.extend(nogoods)
        if enqueue_now:
            return self.add_nogoods_from_queue(ctl)
        return False

    def add_nogoods_from_queue(self, ctl: clingo.PropagateControl | clingo.PropagateInit) -> bool:
        """
        Add queued nogoods until the queue is empty or clingo refuses one.

        Args:
            ctl: Clingo propagation control or initialization object.

        Returns:
            bool: True if adding a nogood failed (propagation must stop).
        """
        while len(self.nogood_queue) > 0:
            ng = self.nogood_queue.pop(0)
            if not self.add_nogood(ctl, ng, lock=True):
                return True

        return False

    def check_evaluate(self, ctl: clingo.PropagateControl) -> None:
        """
        Evaluate `evaluate` atoms against the current assignments.

        Args:
            ctl: Clingo PropagateControl object.
        """
        for var in self.evaluatevars:
            var.evaluate(self.evaluations, ctl, self.environment)

    def check_shared_values(self, ctl: clingo.PropagateControl) -> None:
        """
        Evaluate shared values against the current assignments.

        Args:
            ctl: Clingo PropagateControl object.
        """
        for var in self.shared_values:
            var.evaluate(self.evaluations, ctl, self.environment)

    def propagate(
        self,
        control: clingo.PropagateControl | clingo.PropagateInit,
        changes: Sequence[int],
    ) -> None:
        """
        Propagate after a solver assignment change.
        Checks which variables are affected by the change, evaluates them,
        and applies optimization pruning if enabled.

        Args:
            control: Clingo propagation control or initialization object.
            changes: Sequence of (signed) solver literals that changed.
        """
        # print("Propagating...", changes)
        if self.check_only:
            return

        if self.add_nogoods_from_queue(control):
            # backtracking due to nogoods in queue
            return

        to_evaluate: set[VariableType] = set()
        to_evaluate_expressions: set[VariableValue] = set()
        for rlit in changes:
            self.optimization.activate_equal_stage(control.assignment, rlit)

            to_evaluate.update(self.variable_manager.get_literal_vars(rlit))

            to_evaluate_expressions.update(self.variable_manager.get_literal_exprs(rlit))

        backtrack = self.evaluated_solver_assignment(control, to_evaluate, to_evaluate_expressions)
        if backtrack:
            # backtracking due to conflicts in evaluation of variables
            return

        # If not backtracking, check optimization sums
        self.evaluate_optimization_sum(control)

    def evaluate_optimization_sum(self, ctl: clingo.PropagateControl) -> bool:
        """
        Evaluate the current objective value and optionally prune.

        If the objective is already worse than the incumbent and the relevant
        parts are fully assigned, a nogood is added to exclude the current
        partial/total assignment.

        Args:
            ctl: Clingo propagation control.

        Returns:
            bool: True if a nogood was added requiring a backtrack.
        """
        extra_literals = self.optimization.evaluate_optimization_sums(ctl)
        if extra_literals is None:
            return False
        self.add_nogood_for_variable(ctl, self.optimization.sums, extra_literals=extra_literals)
        return True

    @staticmethod
    def add_nogood(
        ctl: clingo.PropagateControl | clingo.PropagateInit,
        literals: Iterable[int],
        lock: bool = False,
    ) -> bool:
        if isinstance(ctl, clingo.PropagateInit):
            return ctl.add_clause([-literal for literal in literals])
        return ctl.add_nogood(literals, lock=lock)

    def add_nogood_for_variable(
        self,
        ctl: clingo.PropagateControl | clingo.PropagateInit,
        var: VariableType | OptimizationHandler,
        extra_literals: Iterable[int] | None = None,
        conflict: bool = True,
    ) -> bool:
        """
        Add a nogood blocking the current assignment for a variable.

        The nogood is constructed from the literals that explain the variable's
        current value.

        It is also possible to include extra literals that should be added to the nogood (e.g. to block only for the current optimization stage).

        Args:
            ctl: Clingo PropagateControl object.
            var: Variable (or optimization handler) to block.
            extra_literals: Additional literals to include in the nogood.
            conflict: Whether to treat the nogood as a conflict.
        Returns:
            bool: True if propagation must stop False otherwise
        Raises:
            AssertionError: If we expected the nogood to be a conflict but the solver did not detect it
        """
        ng: set[int] = self.get_reasons(var)
        if extra_literals:
            ng = ng.union(extra_literals)
        prop_stop = self.add_nogood(ctl, ng, lock=True)
        if conflict and prop_stop:
            assert (
                False
            ), f"Added violated constraint but solver did not detect it for variable {var} with reasons {ng} and truth values {[ctl.assignment.value(lit) for lit in ng]}"

        return not prop_stop

    def evaluated_solver_assignment(
        self,
        ctl: clingo.PropagateControl,
        to_evaluate: set[VariableType],
        to_evaluate_expressions: set[VariableValue],
    ) -> bool:
        """
        Evaluate scheduled variables and expressions in dependency-rank order.

        As values become available, dependent expressions and their owning
        variables are scheduled for evaluation.

        Args:
            ctl: Clingo PropagateControl object.
            to_evaluate: Variables that may have been affected by recent changes.
            to_evaluate_expressions: Expressions that may have been affected by recent changes.

        Returns:
            bool: True if propagation should stop (conflict/forbidden warning),
            False otherwise.
        """

        if len(to_evaluate) == 0 and len(to_evaluate_expressions) == 0:
            return False

        eval_by_rank: dict[int, set[VariableType]] = {}
        eval_by_rank_expr: dict[int, set[VariableValue]] = {}
        for v in to_evaluate:
            eval_by_rank.setdefault(self.variable_manager.get_var_rank(v.var), set()).add(v)
        for expr in to_evaluate_expressions:
            eval_by_rank_expr.setdefault(self.variable_manager.get_expr_rank(expr), set()).add(expr)

        rank = 0
        max_rank = max(max(eval_by_rank.keys(), default=0), max(eval_by_rank_expr.keys(), default=0))

        while rank <= max_rank:
            max_rank = self.evaluate_expressions_at_rank(
                ctl,
                rank,
                eval_by_rank_expr,
                eval_by_rank,
                max_rank,
            )

            backtrack, max_rank = self.evaluate_variables_at_rank(
                ctl,
                rank,
                eval_by_rank,
                eval_by_rank_expr,
                max_rank,
            )
            if backtrack:
                return True
            rank += 1

        return False

    def evaluate_expressions_at_rank(
        self,
        ctl: clingo.PropagateControl,
        rank: int,
        eval_by_rank_expr: dict[int, set[VariableValue]],
        eval_by_rank: dict[int, set[VariableType]],
        max_rank: int,
    ) -> int:
        """
        Evaluate expressions at one rank and schedule their eligible owners.

        Args:
            ctl: Clingo PropagateControl object.
            rank: The current rank to evaluate.
            eval_by_rank_expr: Dictionary mapping ranks to sets of expressions to evaluate.
            eval_by_rank: Dictionary mapping ranks to sets of variables to evaluate.
            max_rank: The maximum rank encountered so far.

        Returns:
            int: The updated maximum rank.
        """
        if rank not in eval_by_rank_expr:
            return max_rank

        while eval_by_rank_expr[rank]:
            expr = eval_by_rank_expr[rank].pop()
            if not is_evaluation_possible(expr):
                continue

            expr_result = expr.evaluate(self.evaluations, ctl, self.environment)
            if not expr_result:
                continue

            for var in self.variable_manager.get_expr_owners(expr):
                var.expressions_evaluated_counter += 1
                if is_evaluation_possible(var):
                    var_rank = self.variable_manager.get_var_rank(var.var)
                    eval_by_rank.setdefault(var_rank, set()).add(var)
                    max_rank = max(max_rank, var_rank)

        return max_rank

    def evaluate_variables_at_rank(
        self,
        ctl: clingo.PropagateControl,
        rank: int,
        eval_by_rank: dict[int, set[VariableType]],
        eval_by_rank_expr: dict[int, set[VariableValue]],
        max_rank: int,
    ) -> tuple[bool, int]:
        """
        Evaluate variables at one rank and schedule their dependent expressions.

        Args:
            ctl: Clingo PropagateControl object.
            rank: The current rank to evaluate.
            eval_by_rank: Dictionary mapping ranks to sets of variables to evaluate.
            eval_by_rank_expr: Dictionary mapping ranks to sets of expressions to evaluate.
            max_rank: The maximum rank encountered so far.

        Returns:
            tuple[bool, int]:
                - True if a conflict was detected and backtracking is needed, False otherwise.
                - The updated maximum rank.
        """
        if rank not in eval_by_rank:
            return False, max_rank

        while eval_by_rank[rank]:
            var = eval_by_rank[rank].pop()
            if not is_evaluation_possible(var):
                continue

            result = self.evaluate_variable(ctl, var)
            if result is None:
                return True, max_rank
            if not result:
                continue

            self.evaluations.add_var_to_evaluations(var)
            for expr in self.variable_manager.get_var_exprs(var.var):
                expr.vars_counter += 1
                if is_evaluation_possible(expr):
                    expr_rank = self.variable_manager.get_expr_rank(expr)
                    eval_by_rank_expr.setdefault(expr_rank, set()).add(expr)
                    max_rank = max(max_rank, expr_rank)

        return False, max_rank

    def evaluate_variable(self, ctl: clingo.PropagateControl, var: VariableType) -> bool | None:
        """
        Evaluate one variable against the current assignment.

        Args:
            ctl: Clingo PropagateControl object.
            var: Variable to evaluate.

        Returns:
            bool | None:
                - True if the variable's value changed.
                - False if it did not change.
                - None if evaluation detected a conflict (nogood added).
        """
        eval_result: EvaluationResult = var.evaluate(ctl)

        if eval_result == EvaluationResult.CONFLICT:
            self.add_nogood_for_variable(ctl, var)
            return None
        elif eval_result == EvaluationResult.INFER:
            if self.add_nogood_for_variable(ctl, var, extra_literals=var.infer(), conflict=False):
                return None

        # check if any errors are forbidden
        for _warning in var.get_errors():
            if _warning.id in self.forbidden_warnings:
                literal = self.forbidden_warnings[_warning.id]
                if ctl.assignment.is_true(literal):
                    # Forbidden warning exists, making program unsat
                    self.add_nogood_for_variable(ctl, var)
                    return None

        return eval_result == EvaluationResult.CHANGED

    def get_reasons(self, var: VariableType | OptimizationHandler, seen: set[VariableType] | None = None) -> set[int]:
        """Compute the set of literals explaining a variable's current value.

        This is used when constructing nogoods for conflicts, forbidden warnings,
        and optimization pruning.

        Args:
            var: Variable whose reasons should be collected.
            seen: Set of variables already visited to avoid infinite recursion. Defaults to None.
        Returns:
            set[int]: Set of signed solver literals.
        """
        if seen is None:
            seen = set()
        reasons = var.active_literals
        for dvar in var.vars():
            if dvar not in self.variable_manager:
                continue
            for vartype in self.variable_manager[dvar].values():
                if vartype not in seen:
                    seen.add(vartype)
                    reasons = reasons.union(self.get_reasons(vartype, seen))

        return reasons

    def undo(self, thread_id: int, assignment: clingo.Assignment, changes: Sequence[int]) -> None:
        """
        Undo propagator state on backtracking.

        This resets variable evaluations whose decision level is higher or equal to the current backtracking level
        and clears derived optimization state.

        Args:
            thread_id: Clingo thread id (unused).
            assignment: Current assignment after backtracking.
            changes: Literals undone by clingo.
        """
        self.reset_evaluations(assignment.decision_level)

    def reset_evaluations(self, decision_level: int) -> None:
        """Reset evaluations and dependency counters at or above a decision level.

        Args:
            decision_level: Decision level threshold for resetting expressions,
                variables, and optimization sums.
        """
        for expr in self.variable_manager.get_all_expressions():
            if expr.reset(decision_level):
                for var in self.variable_manager.get_expr_owners(expr):
                    var.expressions_evaluated_counter -= 1

        for var in self.variable_manager.get_variables():
            if var.reset(decision_level):
                was_registered = (
                    var.var in self.evaluations.evaluations or var.var in self.evaluations.false_assignments
                )
                self.evaluations.remove_var_from_evaluations(var)
                if was_registered:
                    for expr in self.variable_manager.get_var_exprs(var.var):
                        expr.vars_counter -= 1

        self.optimization.reset_sums(decision_level)

    def get_solver_identifier(self, ctl: clingo.PropagateInit) -> None:
        """
        Initialize the Python evaluation environment using the solver identifier.

        Args:
            ctl: Clingo PropagateInit object.
        """

        for id in myClorm.findInPropagateInit(ctl, internal.Main_solverIdentifiers):
            self.environment = id.id

    def get_forbidden_warnings(self, ctl: clingo.PropagateInit) -> None:
        """
        Load `warning_forbid` atoms.

        Args:
            ctl: Clingo propagation initializer.
        """

        forbidden_warnings = myClorm.findInPropagateInit(ctl, prop_atom.Propagator_warning_forbid)
        ignored_warnings = myClorm.findInPropagateInit(ctl, prop_atom.Propagator_warning_ignore)

        for warning, literal in forbidden_warnings.items():
            self.forbidden_warnings[warning.symbol] = literal

        for warning, literal in ignored_warnings.items():
            # Initially, set to False, and only set to True if the warning is actually observed
            # The actual value is set in the check function
            self.ignored_warnings[warning.symbol] = literal, False

        # If a forbidden warning exists already, add empty constraint to make the program unsat
        # Since the warning comes from just reading the input
        for __warning in self.errors + self.configuration_errors:
            if __warning.id in self.forbidden_warnings:
                literal = self.forbidden_warnings[__warning.id]
                if ctl.assignment.is_true(literal):
                    ctl.add_clause([])
                    return

    def set_parents(self) -> None:
        """
        Remove engine variables that are not referenced by other managed variables.

        Parent links are built only to identify unused engine variables, so no
        links need to be built when the manager contains none.
        """
        if not any(var.name == OTHER_ENGINE_VAR_NAME for var in self.variable_manager.get_variables()):
            return

        useless_other_engine_vars: list[VariableType] = []

        for var in self.variable_manager.get_variables():
            for symbol_var in var.vars():
                if symbol_var == var.var:
                    # don't add self as parent
                    # for self referencing variables
                    continue
                if symbol_var not in self.variable_manager:
                    continue

                for dvar in self.variable_manager[symbol_var].values():
                    dvar.parents.append(var)

        for var in self.variable_manager.get_variables():
            if var.name == OTHER_ENGINE_VAR_NAME and var.parents == []:
                useless_other_engine_vars.append(var)

        for var in useless_other_engine_vars:
            # Variable is an compile/ground engine variable with no parents, removing it since it is useless for us
            self.variable_manager.delete_variable_type(var.var, var)

            # Now we delete this variable from the literal2var mapping
            for lit in var.literals:
                self.variable_manager.delete_literal_var(lit, var)
            for expr in var.expressions:
                for lit in expr.literals:
                    # Might already be removed if the literal is shared with another expression.
                    self.variable_manager.delete_literal_var(lit, var)
                self.variable_manager.remove_expr_owner(expr, var)

    def update_python_model(self) -> None:
        """
        Build the python-side model representation from current variable values.

        Populates `self.python_model` with result atoms (values, sets, multimaps,
        evaluated atoms) and warning atoms. This is used by `on_model` to extend
        the clingo model and by brave/cautious reasoning to accumulate results.
        """
        errors = []
        if self.optimization.enabled:
            errors.extend(self.optimization.get_errors())
        errors.extend(self.errors)
        errors.extend(self.configuration_errors)
        self.python_model = ModelBuilder(self.ignored_warnings).build(
            self.variable_manager.get_variables(), self.evaluatevars, errors
        )

    def on_model(self, model: clingo.Model) -> None:
        """
        Extend the clingo model using python-side result atoms.

        Args:
            model: Current clingo model.
        """
        # add to the clingo output the final result based on reasoning mode
        # For brave and cautious, we output the accumulated result (similar to clingo)
        # For standard, we output the current model
        assert self.python_model is not None
        for pyAtom in self.python_model:
            clAtom = myClorm.pytocl(pyAtom)
            if not model.contains(clAtom):
                model.extend([clAtom])

        self.add_shared_values(model)
        if self.optimization.record_model(model):
            # Stop search once the requested number of optimal models is found.
            model.context.add_clause([])

    def add_shared_values(self, model: clingo.Model) -> None:
        """
        Add evaluated shared-value atoms to the model.

        Args:
            model: Clingo model to extend.
        """
        assert self.python_model is not None

        for shared_value in self.shared_values:
            val, errors = evaluator.reducedExpr(shared_value.value)
            clAtom = myClorm.pytocl(internal._shared_value(shared_value.expr, val))
            if not model.contains(clAtom):
                model.extend([clAtom])
