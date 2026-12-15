_set_assign(variable(X),E) :- _passed(compile,LBL,set_assign(X,E,C)), _se_value(C,val(bool,true)).
_se_value(variable(X),ref(set,variable(X))) :- _passed(compile,LBL,variable_declare(X,set,C)), _se_value(C,val(bool,true)).

direct_query(E) :- _set_assign(X,E).
_set_candidate(R,V) :- _set_assign(R,E), _se_value(E,V).

%%%%%%%%%%%%%%%%% cardinality
_computedIdx(E,val(int,N)) :- _computeIdx(E,cardinality), _computeIdx(E,0,ref(set,SET)),
    N = #count { V : _set_contains(SET,V) }.

%%%%%%%%%%%%%%%%% set_declare set_assign set_value

direct_query(operation(eq,(V1,(V2,())))) :-
    _set_candidate(EX,V1), _set_candidate(EX,V2), V1 < V2.
_set_contains(EX,V1) :-
    _set_candidate(EX,V1),
    #false : _set_candidate(EX,V2), _se_value(operation(eq,(V2,(V1,()))),val(bool,true)), V2 < V1.

%%%%%%%%%%%%%%%%% set_isin set_notin
direct_query(operation(eq,(V1,(V2,())))) :- _computeIdx(E,(set_isin;set_notin)), _computeIdx(E,0,V1), _computeIdx(E,1,ref(set,S)),
    _set_contains(S,V2).

_computedIdx(E,val(bool,true)) :- _computeIdx(E,set_isin), _computeIdx(E,0,V1), _computeIdx(E,1,ref(set,S)),
    _set_contains(S,V2), _se_value(operation(eq,(V1,(V2,()))),val(bool,true)).

_computedIdx(E,val(bool,false)) :- _computeIdx(E,set_isin), _computeIdx(E,0,V1), _computeIdx(E,1,ref(set,S)),
    #false : _set_contains(S,V2), _se_value(operation(eq,(V1,(V2,()))),val(bool,true)).

_computedIdx(E,val(bool,false)) :- _computeIdx(E,set_notin), _computeIdx(E,0,V1), _computeIdx(E,1,ref(set,S)),
    _set_contains(S,V2), _se_value(operation(eq,(V1,(V2,()))),val(bool,true)).

_computedIdx(E,val(bool,true)) :- _computeIdx(E,set_notin), _computeIdx(E,0,V1), _computeIdx(E,1,ref(set,S)),
    #false : _set_contains(S,V2), _se_value(operation(eq,(V1,(V2,()))),val(bool,true)).



%%%%%%%%%%%%%%%%% set_make
_se_value(operation(set_make,L),ref(set,operation(set_make,L))) :- direct_query(operation(set_make,L)).
_set_assign(operation(set_make,L),SE) :- direct_query(operation(set_make,L)), _expression_operationIndex(compile,operation(set_make,L),IDX,SE).

_se_value(set(L),ref(set,set(L))) :- direct_query(set(L)).
_set_assign(set(L),SE) :- direct_query(set(L)), SE=@pythonListElements(L).

%%%%%%%%%%%%%%%%% filter
%%% TODO

%%%%%%%%%%%%%%%%%% add
%%% TODO

%%%%%%%%%%%%%%%%% union inter diff
_se_value(operation(OP,L),ref(set,operation(OP,L))) :- direct_query(operation(OP,L)), OP = (diff;inter;union).
_set_candidate(operation(union,L),V) :- direct_query(operation(union,L)), _expression_operationIndex(compile,operation(union,L),IDX,SE), _se_value(SE,ref(set,ER)), _set_contains(ER,V).

direct_query(operation(eq,(VSMALL,(VBIG,())))) :- direct_query(operation((diff;inter),(S1,(S2,())))),
    _se_value(S1,ref(set,R1)), _se_value(S2,ref(set,R2)),
    _set_contains(R1,V1),
    _set_contains(R2,V2),
    (VSMALL,VBIG)=((V1,V2);(V2,V1)), VSMALL <= VBIG.

_set_candidate(operation(inter,(S1,(S2,()))),VSMALL) :- direct_query(operation(inter,(S1,(S2,())))),
    _se_value(S1,ref(set,R1)), _se_value(S2,ref(set,R2)),
    _set_contains(R1,V1),
    _set_contains(R2,V2), _se_value(operation(eq,(VSMALL,(VBIG,()))),val(bool,true)),
    (VSMALL,VBIG)=((V1,V2);(V2,V1)), VSMALL <= VBIG.

_set_candidate(operation(diff,(S1,(S2,()))),V1) :- direct_query(operation(diff,(S1,(S2,())))),
    _se_value(S1,ref(set,R1)), _se_value(S2,ref(set,R2)),
    _set_contains(R1,V1),
    #false : _set_contains(R2,V2), _se_value(operation(eq,(VSMALL,(VBIG,()))),val(bool,true)),
    (VSMALL,VBIG)=((V1,V2);(V2,V1)), VSMALL <= VBIG.

%%%%%%%%%%%%%%%%% Equality
direct_query(operation(eq,(ARG0,(ARG1,())))) :- _computeIdx(E,neq), _computeIdx(E,0,ARG0), _computeIdx(E,1,ARG1), (ARG0;ARG1)=ref(set,X).


_computedIdx(E,val(bool,NEQ)) :- _computeIdx(E,neq), _computeIdx(E,0,ARG0), _computeIdx(E,1,ARG1), (ARG0;ARG1)=ref(set,X),
    _se_value(operation(eq,(ARG0,(ARG1,()))),val(bool,EQ)),
    (EQ,NEQ)=((true,false);(false,true)).

_computedIdx(E,val(bool,true)) :- _computeIdx(E,eq), _computeIdx(E,0,ref(set,S1)), _computeIdx(E,1,ref(set,S2)),
    not _set_eqMissingEntry(E).

_computedIdx(E,val(bool,false)) :- _computeIdx(E,eq), _computeIdx(E,0,ref(set,R)), _computeIdx(E,1,val(T1,V1)), T1!=set.
_computedIdx(E,val(bool,false)) :- _computeIdx(E,eq), _computeIdx(E,0,val(T0,V0)), _computeIdx(E,1,ref(set,V1)), T0!=set.

_set_eqMissingEntry(E) :- _computeIdx(E,eq), _computeIdx(E,0,ref(set,S1)), _computeIdx(E,1,ref(set,S2)),
    _set_contains(S1,V1),
    #false : _set_contains(S2,V2), _se_value(operation(eq,(V1,(V2,()))),val(bool,true)).

_set_eqMissingEntry(E) :- _computeIdx(E,eq), _computeIdx(E,0,ref(set,S1)), _computeIdx(E,1,ref(set,S2)),
    _set_contains(S2,V2),
    #false : _set_contains(S1,V1), _se_value(operation(eq,(V1,(V2,()))),val(bool,true)).
_computedIdx(E,val(bool,false)) :- _set_eqMissingEntry(E).

direct_query(operation(eq,(V1,(V2,())))) :- _computeIdx(E,eq), _computeIdx(E,0,ref(set,S1)), _computeIdx(E,1,ref(set,S2)),
    _set_contains(S1,V1), _set_contains(S2,V2).

%%%%%%%%%%%%%%%%% Equality axioms

:- _se_value(operation(eq,(ref(set,X),(ref(set,X),()))),val(bool,false)). %%% reflexivity
:- _se_value(operation(eq,(ref(set,X),(ref(set,Y),()))),val(bool,true)),
   _se_value(operation(eq,(ref(set,Y),(ref(set,X),()))),val(bool,false)). %%% symmetry
:- _se_value(operation(eq,(ref(set,L1),(ref(set,R1),()))),val(bool,true)),
   _se_value(operation(eq,(ref(set,L2),(ref(set,R2),()))),val(bool,true)),
   _se_value(operation(eq,(ref(set,L3),(ref(set,R3),()))),val(bool,false)),
    X=(L1;R1), Y=(L1;R1),
    Y=(L2;R2), Z=(L2;R2),
    X=(L3;R3), Z=(L3;R3),
    X != Y, Y !=Z, X != Z. %%% transitivity

%%%%%%%%%%%%%%%%% Subset
direct_query(operation(eq,(V1,(V2,())))) :- _computeIdx(E,subset), _computeIdx(E,0,ref(set,S1)), _computeIdx(E,1,ref(set,S2)),
    _set_contains(S1,V1), _set_contains(S2,V2).

_computedIdx(E,val(bool,false)) :- _set_subsetMissingEntry(E).
_set_subsetMissingEntry(E) :- _computeIdx(E,subset), _computeIdx(E,0,ref(set,S0)), _computeIdx(E,1,ref(set,S1)),
%_computedIdx(E,val(bool,false)) :- _computeIdx(E,subset), _computeIdx(E,0,ref(set,S0)), _computeIdx(E,1,ref(set,S1)),
    _set_contains(S0,V0),
    #false : _set_contains(S1,V1), _se_value(operation(eq,(V0,(V1,()))),val(bool,true)).

_computedIdx(E,val(bool,true)) :- _computeIdx(E,subset), _computeIdx(E,0,ref(set,S0)), _computeIdx(E,1,ref(set,S1)),
    not _set_subsetMissingEntry(E).

_computedIdx(E,val(bool,false)) :- _computeIdx(E,subset), _computeIdx(E,0,val(T0,V0)), _computeIdx(E,1,val(T1,V1)),
    (T0;T1) != set, (T0;T1) = set.

%%%%%%%%%%%%%%%%%% Fold
%%% set_fold: a -> b -> b
_set_makeIndex(VM) :- _computeIdx(E,set_fold), _computeIdx(E,1,ref(set,VM)).
_set_foldStep(E,0,ACC) :- _computeIdx(E,set_fold), _computeIdx(E,2,ACC).


direct_query(operation(VO,(VI,(VB,())))) :- _computeIdx(E,set_fold), _computeIdx(E,0,val(function,VO)), _computeIdx(E,1,ref(set,VM)),
    _set_foldStep(E,I,VB), _set_index(VM,I,VI).

_set_foldStep(E,I+1,NEXT) :- _computeIdx(E,set_fold), _computeIdx(E,0,val(function,VO)), _computeIdx(E,1,ref(set,VM)),
    _set_foldStep(E,I,VB), _set_index(VM,I,VI),
    _se_value(operation(VO,(VI,(VB,()))),NEXT).

_computedIdx(E,VB) :- _computeIdx(E,set_fold), _computeIdx(E,1,ref(set,VM)),
    _set_foldStep(E,I,VB), _set_lastIndex(VM,I).



_set_index(EM,0,V) :- _set_makeIndex(EM),
    _set_contains(EM,V),
    #false : _set_contains(EM,V1), V1 < V.

_set_index(EM,I+1,V) :- _set_index(EM,I,V0),
    _set_contains(EM,V), V0 < V,
    #false : _set_contains(EM,V1), V0 < V1, V1 < V.

_set_lastIndex(EM,I+1) :- _set_index(EM,I,V),
    #false : _set_contains(EM,V1), V < V1.

_set_lastIndex(EM,0) :- _set_makeIndex(EM),
    #false : _set_contains(EM,V).

%%%%%%%%%%%%%%%%% _set_implode
_set_implode(REF) :- _direct_implode(ref(set,REF)).
_set_implode(REF) :- _direct_implode(E), _se_value(E,ref(set,REF)).
_direct_imploded(ref(set,REF),V) :- _direct_implode(ref(set,REF)), _set_imploded(REF,V).
_direct_imploded(E,V) :- _direct_implode(E), _se_value(E,ref(set,REF)), _set_imploded(REF,V).

_direct_implode(V) :- _set_implode(EM), _set_contains(EM,V).
_set_makeIndex(EM) :- _set_implode(EM).
_set_as_list_aux(EM,0,()) :- _set_implode(EM).
_set_as_list_aux(EM,IDX+1,(V,L)) :- _set_as_list_aux(EM,IDX,L), _set_index(EM,IDX,RV), _direct_imploded(RV,V).
_set_imploded(EM,set(L)) :- _set_as_list_aux(EM,IDX,L), _set_lastIndex(EM,IDX).

_direct_imploded(set(L),set(L)) :- _direct_implode(set(L)).

_set_explode_member(L,RV) :- _direct_explode(set(L)), RV=@pythonListElements(L).
_direct_explode(V) :- _set_explode_member(L,V).
_direct_exploded(set(L),ref(set,set(L))) :- _direct_explode(set(L)).
_set_contains(set(L),V) :- _set_explode_member(L,RV), _direct_exploded(RV,V).
_direct_imploded(ref(set,set(L)),set(L)) :- _direct_explode(set(L)).


%%%%%%%%%%%%%%%%% heuristic trick
direct_query(operation(eq,(V1,(V2,())))) :- _passed(compile,LBL1,set_assign(X,E1,C1)), _passed(compile,LBL2,set_assign(X,E2,C2)), _se_value(E1,V1), _se_value(E2,V2), V1 <= V2.
