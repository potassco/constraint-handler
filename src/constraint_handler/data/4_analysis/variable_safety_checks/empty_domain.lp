_empty_relevantSource(definition;fromFacts;open).
_empty_hasSource(X,fromFacts,C) :- _passed(sugar,LBL,variable_domain(X,E,C)).
_empty_hasSource(X,definition,C) :- _passed(sugar,LBL,variable_define(X,E,C)).
_empty_hasSource(X,open,C) :- _passed(sugar,LBL,variable_assign(X,E,C)).
_empty_hasSource(X,open,C) :- _passed(sugar,LBL,variable_choice(X,E,C)).
_empty_hasSource(X,open,C) :- _passed(sugar,LBL,variable_default(X,E,C,P)).

_empty_hasSource(X,SOURCE) :- _empty_hasSource(X,SOURCE,val(bool,true)).
_empty_hasSource(X,SOURCE) :- _empty_hasSource(X,SOURCE,C), _empty_hasSource(X,SOURCE,operation(lnot,(C,()))).

_empty_complement_aux(X,SOURCE,(),#sup) :- _passed(sugar,LBL,variable_declare(X,SOURCE,C)), _empty_relevantSource(SOURCE), not _empty_hasSource(X,SOURCE), not _empty_hasSource(X,SOURCE,C).
_empty_complement_aux(X,SOURCE,(C,L),C) :- _empty_complement_aux(X,SOURCE,L,E), _empty_hasSource(X,SOURCE,C), C < E, #false : _empty_hasSource(X,SOURCE,D), C < D, D < E.
_empty_complement(X,SOURCE,L) :- _empty_complement_aux(X,SOURCE,L,E), #false : _empty_hasSource(X,SOURCE,D), D < E.
_empty_condition(X,SOURCE,val(bool,true)) :- _empty_complement(X,SOURCE,()).
_empty_condition(X,SOURCE,operation(lnot,(E,()))) :- _empty_complement(X,SOURCE,(E,())).
_empty_condition(X,SOURCE,operation(lnot,(DISJ,()))) :- _empty_complement(X,SOURCE,(E0,(E1,L))), DISJ=operation(disj,(E0,(E1,L))).

% TODO: join C and E
ch_core(warning_raise(variable(emptyDomain),X,C),LBL) :- _passed(sugar,LBL,variable_declare(X,SOURCE,C)), _empty_condition(X,SOURCE,E).
_passed(correction(emptyDomain,add),LBL,variable_define(X,bad,E)) :- _passed(sugar,LBL,variable_declare(X,definition,C)), _empty_condition(X,definition,E).
_passed(correction(emptyDomain,add),LBL,variable_domain(X,bad,E)) :- _passed(sugar,LBL,variable_declare(X,fromFacts,C)), _empty_condition(X,fromFacts,E).
_passed(correction(emptyDomain,add),LBL,variable_assign(X,bad,E)) :- _passed(sugar,LBL,variable_declare(X,open,C)), _empty_condition(X,open,E).
