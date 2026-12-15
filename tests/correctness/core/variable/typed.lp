variable_declare(integer,fromFacts).
variable_domain(integer,val(int,(1;2))).
variable_declare(boolean,boolDomain).
variable_declare(conditional,definition,variable(boolean)).
variable_define(conditional,val(int,7)).
variable_declare(floating,definition).
variable_define(floating,val(float,float("1.5"))).
variable_declare(string,definition).
variable_define(string,val(string,"text")).
variable_declare(optional_value,definition).
variable_define(optional_value,val(none,none)).
variable_declare(empty_set,set).
variable_declare(defined_set,set).
set_assign(defined_set,val(int,1)).
variable_declare(failed,definition).
variable_define(failed,bad).
variable_declare(inactive,definition,val(bool,false)).
variable_define(inactive,val(int,7)).
variable_declare(dynamic,fromFacts).
variable_domain(dynamic,(val(int,3);val(string,"three"))).

type_query(boolean,bool;conditional,int;defined_set,set;dynamic,int;dynamic,string;
		   empty_set,set;floating,float;inactive,int;integer,int;optional_value,none;string,string).
bool_evaluate(operation(eq,(operation(type_get,(variable(X),())),(val(type,T),())))) :- type_query(X,T).
variable_typed(X,T) :- bool_evaluated(operation(eq,(operation(type_get,(variable(X),())),(val(type,T),()))),val(bool,true)).
not_typed(X) :- type_query(X,T), not variable_typed(X,_).
