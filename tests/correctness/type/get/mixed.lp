variable_declare(x,fromFacts).
variable_domain(x,val(int,42)).
variable_domain(x,val(string,"hello")).
variable_domain(x,operation(set_make,(val(int,1),(val(int,2),())))).
variable_domain(x,val(none,none)).

variable_define(kind,operation(type_get,(variable(x),()))).
variable_define(is_integer,operation(eq,(variable(kind),(val(type,int),())))).
variable_define(outcome,(variable(kind),variable(is_integer))).
