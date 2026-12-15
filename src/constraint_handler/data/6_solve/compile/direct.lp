%%%%%%%%%%%%%%%%% interface variable_define/3
direct_query(E)  :- _expression(compile,LBL,DECL,E).
direct_query(SE) :- direct_query(operation(OP,ES)), not _direct_lazy(OP), _expression_operationIndex(compile,operation(OP,ES),IDX,SE).
direct_query(SE) :- direct_query(E), _expression_tupleIndex(compile,E,IDX,SE).
_expression(compile,E) :- direct_query(E).

%_se_value(val(T,V),val(T,V)) :- _expression(sugar,val(T,V)).
%_se_value(val(T,V),val(T,V)) :- _expression(compile,val(T,V)).

_se_value(val(T,V),val(T,V)) :- direct_query(val(T,V)).
_se_value(ref(T,R),ref(T,R)) :- direct_query(ref(T,R)).
_python_request(python(S),python(S)) :- direct_query(python(S)).

_se_value(lambda(VARS,ERES),val(function,lambda(VARS,ERES))) :- direct_query(lambda(VARS,ERES)).

_se_value(variable(X),V) :- _passed(compile,LBL,variable_define(X,E,C)), _se_value(C,val(bool,true)), _se_value(E,V).
_se_value(variable(X),bad) :- _expression(compile,variable(X)), #false : _passed(compile,_,variable_declare(X,D,C)), _se_value(C,val(bool,true)).


%%%%%%%%%%%%%%%%% tuples
_direct_tupleValuesAux(E,N,()) :- _expression(compile,E), _expression_tupleLength(compile,E,N).
_direct_tupleValuesAux(E,IDX,(V,VS)) :- _direct_tupleValuesAux(E,IDX+1,VS),
    _expression_tupleIndex(compile,E,IDX,ARG), _se_value(ARG,V).
_expression_sequenceTupleQuery(compile,L) :- _direct_tupleValuesAux(E,0,L).
_direct_tupleValues(E,TUPLE) :- _direct_tupleValuesAux(E,0,VS), _expression_sequenceTuple(compile,VS,TUPLE).
_se_value(E,TUPLE) :- _direct_tupleValues(E,TUPLE).
_isTuple(compile,TUPLE) :- _direct_tupleValues(E,TUPLE).

%%%%%%%%%%%%% blablablabla
_expression_dynamicTainted(bad) :- _expression(compile,bad).
_expression_dynamicTainted(EXPR) :- _expression(compile,EXPR), _expression_safeQuery(EXPR), _se_value(EXPR,bad).
_expression_dynamicTainted(EXPR) :- _expression(compile,EXPR), _expression_safeQuery(EXPR), _expression_tupleIndex(sugar,EXPR,IDX,F), _expression_dynamicTainted(F).
%_expression_dynamicTainted(EXPR) :- _expression(compile,EXPR), _expression_safeQuery(EXPR), _expression_operationIndex(sugar,EXPR,IDX,F), _expression_dynamicTainted(F), _expression_operationOperator(sugar,EXPR,OP), not _operator_recoverable(OP).
_expression_dynamicTainted(EXPR) :- _expression(compile,EXPR), _expression_safeQuery(EXPR), _expression_operationOperator(sugar,EXPR,OP), _expression_dynamicTainted(OP).
_se_value(EXPR,bad) :- _expression(compile,EXPR), _expression_safeQuery(EXPR), _expression_operationOperator(sugar,EXPR,OP), _expression_dynamicTainted(OP).
_se_value(EXPR,bad) :- _expression(compile,EXPR), _expression_safeQuery(EXPR), _expression_operationIndex(sugar,EXPR,IDX,F), _expression_dynamicTainted(F), _expression_operationOperator(sugar,EXPR,OP), not _operator_recoverable(OP).

_expression_contains_bad(EXPR) :- _se_value(EXPR,bad).
_expression_contains_bad(EXPR) :- _expression_tupleIndex(compile,EXPR,IDX,F), _expression_contains_bad(F).
_se_value(operation(OP,ARGS),bad) :-
    _expression(compile,operation(OP,ARGS)), _expression_operationIndex(compile,operation(OP,ARGS),IDX,ARG),
    _expression_contains_bad(ARG), not _operator_recoverable(OP), not _expression_safe(operation(OP,ARGS)).

%%%%%%%%%%%%%%%%% _computedIdx operators
_direct_queryOperation(operation(OP,ARGS)) :- direct_query(operation(OP,ARGS)), _expression_safe(operation(OP,ARGS)).
_direct_queryOperation(operation(OP,ARGS)) :- direct_query(operation(OP,ARGS)), _operator_recoverable(OP).
_direct_queryOperation(operation(OP,ARGS)) :- direct_query(operation(OP,ARGS)), not _operator_recoverable(OP),
    #false : _expression_operationIndex(compile,operation(OP,ARGS),IDX,ARG), _expression_contains_bad(ARG).
%_direct_queryOperation(operation(OP,ARGS)) :- direct_query(operation(OP,ARGS)), not _expression_safe(operation(OP,ARGS)), not _operator_recoverable(OP), not _direct_bad_operation(OP,ARGS).
%_direct_queryOperation(operation(OP,ARGS)) :- direct_query(operation(OP,ARGS)), not _operator_recoverable(OP), not _safe_bad(operation(OP,ARGS)). %% TODO: use static tainted instead
%_se_value(E,bad) :- _expression_dynamicTainted(E).
%_direct_queryOperation(operation(OP,ARGS)) :- direct_query(operation(OP,ARGS)), not _direct_bad_operation(OP,ARGS).
_computeIdx(E,OP) :- _direct_queryOperation(E), _expression_operationOperator(compile,E,OP).
_computeIdx(operation(EOP,ARGS),OP) :- direct_query(operation(EOP,ARGS)), _se_value(EOP,val(function,OP)).
_computeIdx(E,IDX,V) :- _computeIdx(E,OP), _expression_operationIndex(compile,E,IDX,ARG), _se_value(ARG,V).
_se_value(E,VO) :- _computedIdx(E,VO).

%%%%%%%%%%%%%%%%% lambda application
_direct_args_list_aux(E,N,()) :- _computeIdx(E,lambda(LARGS,SUB)), _expression_operationLength(compile,E,N).
_direct_args_list_aux(E,IDX,(V,VS)) :- _direct_args_list_aux(E,IDX+1,VS), _computeIdx(E,IDX,V).
_direct_args_list(E,VS) :- _direct_args_list_aux(E,0,VS).

_lambda_aux(E,RED) :- _computeIdx(E,lambda(VARS,ERES)),
    _direct_args_list(E,ARGS),
    valid(RED)=@pythonBetaReduction(ERES,VARS,ARGS).

direct_query(RED) :- _lambda_aux(E,RED).
_computedIdx(E,VO) :- _lambda_aux(E,RED), _se_value(RED,VO).

_direct_implode(V) :- _computeIdx(E,python(STR)), _computeIdx(E,IDX,V).
_direct_imploded_args_aux(E,IDX,()) :- _computeIdx(E,python(STR)), _expression_operationLength(compile,E,IDX).
_direct_imploded_args_aux(E,IDX,(IMP,L)) :- _direct_imploded_args_aux(E,IDX+1,L), _computeIdx(E,IDX,V),
    _direct_imploded(V,IMP), IMP != bad, #false : IMP=(BINDING,bad).

_python_request(E,operation(python(S),L)) :- _computeIdx(E,python(S)), _direct_imploded_args_aux(E,0,L).

_direct_resortToPython(operation(pythonExtract(PSTMT,PEXPR),ARGS)) :- _expression(compile,operation(pythonExtract(PSTMT,PEXPR),ARGS)).
_direct_implode(V) :- _direct_resortToPython(E), _computeIdx(E,IDX,V).
_direct_imploded_args_aux(E,N,()) :- _direct_resortToPython(E), _expression_operationLength(compile,E,N).
_python_request(operation(O,ARGS),operation(O,L)) :- _direct_resortToPython(operation(O,ARGS)), _direct_imploded_args_aux(operation(O,ARGS),0,L).

%%%%%%%%%%%%%%%%% bad
%_direct_bad_operation(OP,ARGS) :- direct_query(operation(OP,ARGS)), _se_value(ARG,bad), ARG=@pythonListElements(ARGS), not _expression_safe(operation(OP,ARGS)), not _operator_recoverable(OP).
%_direct_bad_operation(OP,ARGS) :- direct_query(operation(OP,ARGS)), _se_value(ARG,bad), ARG=@pythonListElements(ARGS), not _operator_recoverable(OP).
%_direct_bad_operation(OP,ARGS) :- direct_query(operation(OP,ARGS)), _se_value(OP,bad).
%_se_value(operation(OP,ARGS),bad) :- _direct_bad_operation(OP,ARGS).
%_se_value(bad,bad) :- direct_query(bad).
_se_value(bad,bad).
_direct_imploded(bad,bad) :- _direct_implode(bad).

%%%%%%%%%%%%%%%%% implode
_direct_imploded(val(T,V),val(T,V)) :- _direct_implode(val(T,V)), _type_representation(T,extensional).

_direct_implode(V) :- _direct_implode(variable(X)), _se_value(variable(X),V).
_direct_imploded(variable(X),W) :- _direct_implode(variable(X)), _se_value(variable(X),V), _direct_imploded(V,W).

_expression(implode,E) :- _direct_implode(E).
_direct_implode(X) :- _direct_implode(E), _expression_tupleIndex(implode,E,IDX,X).
_direct_implodeTupleAux(E,N,()) :- _direct_implode(E), _expression_tupleLength(implode,E,N).
_direct_implodeTupleAux(E,IDX,(V,L)) :- _direct_implodeTupleAux(E,IDX+1,L), _expression_tupleIndex(implode,E,IDX,X), _direct_imploded(X,V).
_expression_sequenceTupleQuery(implode,L) :- _direct_implodeTupleAux(E,0,L).
_direct_imploded(E,TUPLE) :- _direct_implodeTupleAux(E,0,L), _expression_sequenceTuple(implode,L,TUPLE).

_expression(implode,E) :- _direct_explode(E).
_direct_explode(X) :- _direct_explode(E), _expression_tupleIndex(implode,E,IDX,X).
_direct_exploded(V,V) :- _direct_explode(V), V=(bad;val(T,W)).
_direct_explodeTupleAux(E,N,()) :- _direct_explode(E), _expression_tupleLength(implode,E,N).
_direct_explodeTupleAux(E,IDX,(V,L)) :- _direct_explodeTupleAux(E,IDX+1,L), _expression_tupleIndex(implode,E,IDX,X), _direct_exploded(X,V).
_expression_sequenceTupleQuery(implode,L) :- _direct_explodeTupleAux(E,0,L).
_direct_exploded(E,TUPLE) :- _direct_explodeTupleAux(E,0,L), _expression_sequenceTuple(implode,L,TUPLE).
