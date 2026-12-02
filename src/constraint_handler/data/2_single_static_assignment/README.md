### Input predicates

_passed(defaultArgs,LBL,execution_declare/5).
_main_solverIdentifiers/1.

### Intermediate predicates

_execution_inputVar/4.
_execution_ou_proj/2.
_execution_outputVar/4.
_statement_query/3.
_statement_querySSA/4.
_statement_expressionQuery/1.
_statement_expressionWellformed/1.
_statement_changes/2.
_statement_context/3.
_statement_expressionUses/2.
_statement_liveIn/2.
_statement_liveOut/2.
_statement_variableName/1.
_statement_pythonName/1.
_statement_condition/2.
_statement_countVars/2.
_statement_definedLatest/2.
_statement_ensure/2.
_statement_hasContext/2.
_statement_indexedVar/3.
_statement_introduce/3.
_statement_latest/3.
_statement_pythonInputMap/2.
_statement_pythonInputMapAux/3.
_statement_pythonInputVar/2.
_statement_pythonVarsResult/3.
_expression(defaultArgs,E).
_expression_context/4.
_expression_contextualized/3.
_expression_contextualizedOperationAux/4.
_expression_contextualizedTupleAux/4.
_expression_querySSA/3.
_expression_operationIndex/4.
_expression_operationLength/3.
_expression_sequence(defaultArgs,LIST).
_expression_sequenceIndex(defaultArgs,LIST,IDX,X).
_expression_sequenceLength(defaultArgs,LIST,N).
_expression_tupleIndex/4.
_expression_tupleLength/3.

### Output predicates

_execution_inputVar(LBL,PRG,X,execution_input(PRG,X)).
_execution_outputVar(LBL,PRG,X,execution_output(PRG,X)).
_passed(ssa,LBL,variable_define/3).
_passed(ssa,LBL,variable_declare/3).
_passed(ssa,LBL,check/1).
_variable(ssa,execution_input/2).
_warning/3.
