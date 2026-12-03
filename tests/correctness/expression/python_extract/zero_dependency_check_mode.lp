variable_declare(x,fromFacts).
variable_domain(x,val(int,(0;1))).

ensure(operation(eq,(variable(x),(val(int,1),())))).
check(operation(limp,(val(bool,true),(operation(pythonExtract("pass","__succeeds"),()),())))).
