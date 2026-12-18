variable_declare(x,definition,val(bool,false)).
variable_define(x,val(bool,false),val(bool,false)).
bool_evaluate(
         operation(set_isin,
            (variable(x),
            (operation(set_make,(val(bool,true),())),()))),()).
