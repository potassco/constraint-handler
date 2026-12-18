execution_declare(prg,assign(y,variable(x)),(x,()),(y,())).

variable_declare(execution_input(prg,x),fromFacts).
variable_domain(execution_input(prg,x),val(int,1),val(bool,false)).
