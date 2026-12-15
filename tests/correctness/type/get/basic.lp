phase_request(constantFolding,false).

variable_declare(quantity,fromFacts).
variable_domain(quantity,val(int,(7;9))).
variable_declare(label,fromFacts).
variable_domain(label,val(symbol,(alpha;beta))).

variable_define(integer_type,operation(type_get,(variable(quantity),()))).
variable_define(nested_type,operation(type_get,(variable(integer_type),()))).
variable_define(none_type,operation(type_get,(val(none,none),()))).
variable_define(symbol_type,operation(type_get,(variable(label),()))).
variable_define(bad_type,operation(type_get,(bad,()))).

variable_define(equal,operation(eq,(variable(integer_type),(val(type,int),())))).

variable_define(types,operation(set_make,(variable(integer_type),(variable(none_type),())))).
variable_define(set_type,operation(type_get,(variable(types),()))).

variable_define(multimap_type,operation(type_get,(MAP,()))) :-
	MAP = operation(multimap_make,((val(symbol,key),val(int,1)),())).
