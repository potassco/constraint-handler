%%% raises warning undeclared but does not appear in the answer set
set_assign(b,val(string,"good bye")).
set_assign(b,operation(int_div,(val(int,4),(val(int,0),())))).

warning_ignore(variable(undeclared)).
