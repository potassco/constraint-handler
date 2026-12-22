% =============================================================================
% ASSIGN & BASE DOMAIN
% =============================================================================

% Every active set assignment assigns its evaluated value as a member of the set.
_fch_set_member_assigned(SET_NAME, TYPE, VAL) :-
    _fch_set_assign(SET_NAME, EXPR_ID, COND_EXPR_ID),
    _fch_dynamic_expr_val(COND_EXPR_ID, _fch_type_bool_id, true),
    _fch_dynamic_expr_val(EXPR_ID, TYPE, VAL).

% Every statically evaluated set base domain that is not already assigned is a candidate member of the set.
_fch_set_candidate(SET_NAME, TYPE, VAL) :-
    _fch_set_base_domain(SET_NAME, EXPR_ID, COND_EXPR_ID),
    _fch_dynamic_expr_val(COND_EXPR_ID, _fch_type_bool_id, true),
    _fch_static_expr_val(EXPR_ID, TYPE, VAL),
    not _fch_set_member_assigned(SET_NAME, TYPE, VAL).

% For every set, each candidate member may or may not be chosen as a dynamic member.
{ _fch_dynamic_set_member(SET_NAME, TYPE, VAL) : _fch_set_candidate(SET_NAME, TYPE, VAL) }.

% Assigned and dynamically chosen members are both real members of the set.
_fch_set_member(SET_NAME, TYPE, VAL) :-
    _fch_set_member_assigned(SET_NAME, TYPE, VAL).

_fch_set_member(SET_NAME, TYPE, VAL) :-
    _fch_dynamic_set_member(SET_NAME, TYPE, VAL).

% =============================================================================
% SET CONSTRUCTORS & VALUE PROPAGATION
% =============================================================================

_fch_set_expr_failed(OP_ID) :-
    _fch_dynamic_expr_val(OP_ID, _fch_type_fail_id, _).

_fch_set_handle(NAME) :- _fch_var_active(NAME, set).

_fch_set_handle(SET_ID) :- _fch_dynamic_expr_val(_, _fch_type_set_id, SET_ID).

% `set_make` creates one set member for each nested argument expression inside our standardized variadic arg schema.
_fch_set_member(OP_ID, TYPE, VAL) :-
    _fch_op_set_make_variadic(OP_ID, _),
    _fch_op_set_make_arg(OP_ID, _, EXPR_ID),
    _fch_static_expr_val(EXPR_ID, TYPE, VAL).

% Static set literals should not also go through the dynamic evaluation path.
_fch_static_set_make_arg(EXPR_ID) :-
    _fch_static_expr_val(EXPR_ID, _, _).

_fch_set_member(OP_ID, TYPE, VAL) :-
    _fch_op_set_make_variadic(OP_ID, _),
    _fch_op_set_make_arg(OP_ID, _, EXPR_ID),
    not _fch_static_set_make_arg(EXPR_ID),
    _fch_dynamic_expr_val(EXPR_ID, TYPE, VAL).

% `cardinality` of a set evaluates to its total size.
_fch_dynamic_expr_val(OP_ID, _fch_type_int_id, SIZE) :-
    _fch_op_cardinality(OP_ID, A1),
    _fch_dynamic_expr_val(A1, _fch_type_set_id, SET_NAME),
    _fch_set_size(SET_NAME, SIZE).

% The set size is the total count of distinct type/value members.
_fch_set_size(SET_NAME, SIZE) :-
    _fch_set_handle(SET_NAME),
    SIZE = #count{ T, V : _fch_set_member(SET_NAME, T, V) }.

% A set declaration is type metadata; an active definition of none means there is no set value.
_fch_set_explicit_none_definition(NAME) :-
    _fch_var_def(NAME, EXPR_ID, COND_EXPR_ID),
    _fch_dynamic_expr_val(COND_EXPR_ID, _fch_type_bool_id, true),
    _fch_dynamic_expr_val(EXPR_ID, _fch_type_none_id, none).

% If a variable expression tracks a structural set handle, it directly routes to that set handle.
_fch_dynamic_expr_val(EID, _fch_type_set_id, SET_NAME) :-
    _fch_expr_var(EID, SET_NAME),
    _fch_var_active(SET_NAME, set),
    not _fch_set_explicit_none_definition(SET_NAME).

% Operational set expressions return their own structural ID as the tracked set identifier.
_fch_dynamic_expr_val(OP_ID, _fch_type_set_id, OP_ID) :-
    _fch_op_set_make_variadic(OP_ID, _),
    not _fch_set_expr_failed(OP_ID).

_fch_dynamic_expr_val(OP_ID, _fch_type_set_id, OP_ID) :-
    _fch_op_union(OP_ID, _, _),
    not _fch_set_expr_failed(OP_ID).

_fch_dynamic_expr_val(OP_ID, _fch_type_set_id, OP_ID) :-
    _fch_op_inter(OP_ID, _, _),
    not _fch_set_expr_failed(OP_ID).

_fch_dynamic_expr_val(OP_ID, _fch_type_set_id, OP_ID) :-
    _fch_op_diff(OP_ID, _, _),
    not _fch_set_expr_failed(OP_ID).

% =============================================================================
% SET_ISIN & SET_NOTIN
% =============================================================================

_fch_set_isin_query(OP_ID, TYPE, VAL, SET_NAME) :-
    _fch_op_set_isin(OP_ID, A1, A2),
    _fch_dynamic_expr_val(A1, TYPE, VAL),
    _fch_dynamic_expr_val(A2, _fch_type_set_id, SET_NAME).

_fch_set_notin_query(OP_ID, TYPE, VAL, SET_NAME) :-
    _fch_op_set_notin(OP_ID, A1, A2),
    _fch_dynamic_expr_val(A1, TYPE, VAL),
    _fch_dynamic_expr_val(A2, _fch_type_set_id, SET_NAME).

_fch_set_query_hit(OP_ID, TYPE, VAL, SET_NAME) :-
    _fch_set_isin_query(OP_ID, TYPE, VAL, SET_NAME),
    _fch_set_member(SET_NAME, TYPE, VAL).

_fch_set_query_hit(OP_ID, TYPE, VAL, SET_NAME) :-
    _fch_set_notin_query(OP_ID, TYPE, VAL, SET_NAME),
    _fch_set_member(SET_NAME, TYPE, VAL).

_fch_dynamic_expr_val(OP_ID, _fch_type_bool_id, true) :-
    _fch_set_query_hit(OP_ID, TYPE, VAL, SET_NAME),
    _fch_set_isin_query(OP_ID, TYPE, VAL, SET_NAME).

_fch_dynamic_expr_val(OP_ID, _fch_type_bool_id, false) :-
    _fch_set_isin_query(OP_ID, TYPE, VAL, SET_NAME),
    not _fch_set_query_hit(OP_ID, TYPE, VAL, SET_NAME).

_fch_dynamic_expr_val(OP_ID, _fch_type_bool_id, true) :-
    _fch_set_notin_query(OP_ID, TYPE, VAL, SET_NAME),
    not _fch_set_query_hit(OP_ID, TYPE, VAL, SET_NAME).

_fch_dynamic_expr_val(OP_ID, _fch_type_bool_id, false) :-
    _fch_set_query_hit(OP_ID, TYPE, VAL, SET_NAME),
    _fch_set_notin_query(OP_ID, TYPE, VAL, SET_NAME).

% =============================================================================
% SET EQUALITY & INEQUALITY
% =============================================================================

_fch_set_equality(OP_ID, SET_NAME_1, SET_NAME_2) :-
    _fch_op_eq(OP_ID, A1, A2),
    _fch_dynamic_expr_val(A1, _fch_type_set_id, SET_NAME_1),
    _fch_dynamic_expr_val(A2, _fch_type_set_id, SET_NAME_2).

_fch_dynamic_expr_val(OP_ID, _fch_type_bool_id, false) :-
    _fch_set_equality(OP_ID, SET_NAME_1, SET_NAME_2),
    _fch_set_size(SET_NAME_1, N),
    _fch_set_size(SET_NAME_2, M),
    N != M.

_fch_dynamic_expr_val(OP_ID, _fch_type_bool_id, false) :-
    _fch_set_equality(OP_ID, SET_NAME_1, SET_NAME_2),
    _fch_set_member(SET_NAME_1, TYPE, VAL),
    not _fch_set_member(SET_NAME_2, TYPE, VAL).

_fch_dynamic_expr_val(OP_ID, _fch_type_bool_id, false) :-
    _fch_op_eq(OP_ID, A1, A2),
    _fch_dynamic_expr_val(A1, _fch_type_set_id, _),
    _fch_dynamic_expr_val(A2, TYPE_2, _),
    TYPE_2 != _fch_type_set_id.

_fch_dynamic_expr_val(OP_ID, _fch_type_bool_id, false) :-
    _fch_op_eq(OP_ID, A1, A2),
    _fch_dynamic_expr_val(A1, TYPE_1, _),
    TYPE_1 != _fch_type_set_id,
    _fch_dynamic_expr_val(A2, _fch_type_set_id, _).

_fch_dynamic_expr_val(OP_ID, _fch_type_bool_id, true) :-
    _fch_set_equality(OP_ID, _, _),
    not _fch_dynamic_expr_val(OP_ID, _fch_type_bool_id, false).

_fch_set_inequality(OP_ID, SET_NAME_1, SET_NAME_2) :-
    _fch_op_neq(OP_ID, A1, A2),
    _fch_dynamic_expr_val(A1, _fch_type_set_id, SET_NAME_1),
    _fch_dynamic_expr_val(A2, _fch_type_set_id, SET_NAME_2).

_fch_dynamic_expr_val(OP_ID, _fch_type_bool_id, true) :-
    _fch_set_inequality(OP_ID, SET_NAME_1, SET_NAME_2),
    _fch_set_size(SET_NAME_1, N),
    _fch_set_size(SET_NAME_2, M),
    N != M.

_fch_dynamic_expr_val(OP_ID, _fch_type_bool_id, true) :-
    _fch_set_inequality(OP_ID, SET_NAME_1, SET_NAME_2),
    _fch_set_member(SET_NAME_1, TYPE, VAL),
    not _fch_set_member(SET_NAME_2, TYPE, VAL).

_fch_dynamic_expr_val(OP_ID, _fch_type_bool_id, true) :-
    _fch_op_neq(OP_ID, A1, A2),
    _fch_dynamic_expr_val(A1, _fch_type_set_id, _),
    _fch_dynamic_expr_val(A2, TYPE_2, _),
    TYPE_2 != _fch_type_set_id.

_fch_dynamic_expr_val(OP_ID, _fch_type_bool_id, true) :-
    _fch_op_neq(OP_ID, A1, A2),
    _fch_dynamic_expr_val(A1, TYPE_1, _),
    TYPE_1 != _fch_type_set_id,
    _fch_dynamic_expr_val(A2, _fch_type_set_id, _).

_fch_dynamic_expr_val(OP_ID, _fch_type_bool_id, false) :-
    _fch_set_inequality(OP_ID, _, _),
    not _fch_dynamic_expr_val(OP_ID, _fch_type_bool_id, true).

% =============================================================================
% UNION & INTERSECTION
% =============================================================================

_fch_set_member(OP_ID, TYPE, VAL) :-
    _fch_op_union(OP_ID, A1, _),
    _fch_set_handle(OP_ID),
    _fch_dynamic_expr_val(A1, _fch_type_set_id, SET_NAME_1),
    _fch_set_member(SET_NAME_1, TYPE, VAL).

_fch_set_member(OP_ID, TYPE, VAL) :-
    _fch_op_union(OP_ID, _, A2),
    _fch_set_handle(OP_ID),
    _fch_dynamic_expr_val(A2, _fch_type_set_id, SET_NAME_2),
    _fch_set_member(SET_NAME_2, TYPE, VAL).

_fch_set_member(OP_ID, TYPE, VAL) :-
    _fch_op_inter(OP_ID, A1, A2),
    _fch_set_handle(OP_ID),
    _fch_dynamic_expr_val(A1, _fch_type_set_id, SET_NAME_1),
    _fch_dynamic_expr_val(A2, _fch_type_set_id, SET_NAME_2),
    _fch_set_member(SET_NAME_1, TYPE, VAL),
    _fch_set_member(SET_NAME_2, TYPE, VAL).

_fch_set_member(OP_ID, TYPE, VAL) :-
    _fch_op_diff(OP_ID, A1, A2),
    _fch_set_handle(OP_ID),
    _fch_dynamic_expr_val(A1, _fch_type_set_id, SET_NAME_1),
    _fch_dynamic_expr_val(A2, _fch_type_set_id, SET_NAME_2),
    _fch_set_member(SET_NAME_1, TYPE, VAL),
    not _fch_set_member(SET_NAME_2, TYPE, VAL).

% =============================================================================
% SUBSET
% =============================================================================

_fch_set_subset(OP_ID, SET_NAME_1, SET_NAME_2) :-
    _fch_op_subset(OP_ID, A1, A2),
    _fch_dynamic_expr_val(A1, _fch_type_set_id, SET_NAME_1),
    _fch_dynamic_expr_val(A2, _fch_type_set_id, SET_NAME_2).

_fch_dynamic_expr_val(OP_ID, _fch_type_bool_id, false) :-
    _fch_set_subset(OP_ID, SET_NAME_1, SET_NAME_2),
    _fch_set_size(SET_NAME_1, N),
    _fch_set_size(SET_NAME_2, M),
    N > M.

_fch_dynamic_expr_val(OP_ID, _fch_type_bool_id, false) :-
    _fch_set_subset(OP_ID, SET_NAME_1, SET_NAME_2),
    _fch_set_member(SET_NAME_1, TYPE, VAL),
    not _fch_set_member(SET_NAME_2, TYPE, VAL).

_fch_dynamic_expr_val(OP_ID, _fch_type_bool_id, true) :-
    _fch_set_subset(OP_ID, _, _),
    not _fch_dynamic_expr_val(OP_ID, _fch_type_bool_id, false).

% =============================================================================
% DYNAMIC RUNTIME PYTHON OUTPUT SET UNPACKING
% =============================================================================

_fch_set_from_python(ID, MEMBERS) :-
    _fch_python_exec_val(ID, _fch_type_set_id, MEMBERS).

_fch_dynamic_expr_val(ID, _fch_type_set_id, ID) :-
    _fch_python_exec_val(ID, _fch_type_set_id, _).

_fch_set_member_unpacking(ID, MEMBER, TAIL) :-
    _fch_set_from_python(ID, (MEMBER, TAIL)).

_fch_set_member_unpacking(ID, MEMBER, TAIL) :-
    _fch_set_member_unpacking(ID, _, (MEMBER, TAIL)),
    TAIL != ().

% Map Python-produced typed tuples back into internal set members.
_fch_set_member(ID, _fch_type_none_id, VALUE) :- _fch_set_member_unpacking(ID, (_fch_type_none_id, VALUE), _).
_fch_set_member(ID, _fch_type_int_id, VALUE) :- _fch_set_member_unpacking(ID, (_fch_type_int_id, VALUE), _).
_fch_set_member(ID, _fch_type_float_id, VALUE) :- _fch_set_member_unpacking(ID, (_fch_type_float_id, VALUE), _).
_fch_set_member(ID, _fch_type_string_id, VALUE) :- _fch_set_member_unpacking(ID, (_fch_type_string_id, VALUE), _).
_fch_set_member(ID, _fch_type_bool_id, VALUE) :- _fch_set_member_unpacking(ID, (_fch_type_bool_id, VALUE), _).
