%%%%%%%%%%%%%%%%% logic
_operator_declared(O) :- operator_declare(O,_,_).
_operator_declared(O) :- operator_declare_variadic(O,_,_,_).
_operator_safe(O) :- _operator_declared(O), not _operator_unsafe(O).

_operator_variadic(OP) :- operator_declare_variadic(OP,T,RT,N).
_operator_variadicAccepts(OP,T) :- operator_declare_variadic(OP,T,RT,1).
_operator_variadicEmptyReturns(OP,RT) :- operator_declare_variadic(OP,T,RT,1).

%%%%%%%%%%%%%%%%% bool
operator_declare((eq;neq),(T1,(T2,())),bool) :- _type(T1), _type(T2), (T1;T2)=none.
operator_declare_variadic((lxor;leqv),bool,bool,1).
operator_declare((lnot;snot;wnot),(bool,()),bool).
operator_declare(lnot,(none,()),none).
operator_declare((snot;wnot),(bool,()),none).
operator_declare_variadic((conj;disj),bool,bool,1).
_operator_recoverable((conj;disj)).
operator_declare(limp,(bool,(bool,())),bool).
_operator_recoverable(limp).

%%%%%%%%%%%%%%%%% conditionals
_operator_recoverable(getOrElse).
operator_declare(getOrElse,(T1,(T2,())),T1) :- _type(T1), _type(T2), T1 != none.
operator_declare(getOrElse,(none,(T,())),T) :- _type(T).
operator_declare(hasValue,(T,()),bool) :- _type(T).
_operator_recoverable(if).
operator_declare(if,(bool,(T,())),T) :- _type(T).
operator_declare(if,(bool,(T,())),none) :- _type(T).
operator_declare(if,(bot,(T,())),bot) :- _type(T).
operator_declare(if,(none,(T,())),none) :- _type(T).
_operator_recoverable(ite).
operator_declare(ite,(bool,(T1,(T2,()))),(T1;T2)) :- _type(T1), _type(T2).

%%%%%%%%%%%%%%%%% equality
operator_declare((eq;neq),(T,(T,())),bool) :- _type_extensionalEquality(T).
operator_declare((eq;neq),(T1,(T2,())),bool) :- T1 = (int;float), T2 = (int;float), T1 != T2.
operator_declare((eq;neq),((T1,(T2,()));(T2,(T1,()))),bool) :- T1 = (int;float), _type(T2), T2 != int, T2 != float, T2 != none.
operator_declare((leq;lt;geq;gt),(T,(T,())),bool) :- _type_extensionalOrder(T).

_operator_unsafe(int_div;float_div;sqrt;acos;asin;mod;pow).
%_operator_unsafe(cos;sin;tan;ceil;floor;int_from_float). % can produce bad on non-finite arguments.

%%%%%%%%%%%%%%%%% float
operator_declare_variadic((add;mult),float,float,2).

operator_declare(OP,((int;float),()),float) :- OP=(sqrt;cos;sin;tan;acos;asin;atan).
operator_declare((abs;minus),(float,()),float).
operator_declare(ceil,(float,()),int).
operator_declare(floor,(float,()),int).
operator_declare(float_from_int,(int,()),float).
operator_declare(int_from_float,(float,()),int).
operator_declare(OP,(T1,(T2,())),float) :- T1=(int;float), T2=(int;float), (T1,T2) != (int,int), OP=(sub;float_div;mod;pow;max;min).
operator_declare(float_div,(int,(int,())),float).
operator_declare((leq;lt;geq;gt),(T1,(T2,())),bool) :- T1=(int;float), T2=(int;float), (T1,T2) != (int,int).
operator_declare((eq;neq),(float,(float,())),bool).

%%%%%%%%%%%%%%%%% int
operator_declare_variadic((add;mult),bool,int,1).
operator_declare_variadic((add;mult),int,int,1).
operator_declare_variadic((add;mult),bool,int,1).
_operator_recoverable(mult).
operator_declare((sub;pow),(int,(int,())),int).
_operator_recoverable(pow).
operator_declare(int_div,((int;float),((int;float),())),int).
operator_declare(mod,(int,(int,())),int).
operator_declare((abs;ceil;floor;minus),(int,()),int).

%%%%%%%%%%%%%%%%% multimap
operator_declare_variadic(multimap_make,(K,V),multimap,1) :- _type(K), _type(V).
operator_declare(multimap_find,(T1,(multimap,())),set) :- _type(T1).
operator_declare((countKeys;countEntries;sumIntEntries),(multimap,()),int).
operator_declare((eq;neq),(multimap,(multimap,())),bool).
operator_declare(multimap_isin,(T1,(multimap,())),bool) :- _type(T1).
operator_declare(multimap_fold,(function((V,(B,())),B),(multimap,(B,()))),B) :- _type(V), _type(B).
operator_declare(multimap_fold_i,(function((K,(V,(B,()))),B),(multimap,(B,()))),B) :- _type(K), _type(V), _type(B).

%%%%%%%%%%%%%%%%% set
operator_declare(cardinality,(set,()),int).
operator_declare((set_isin;set_notin),(T1,(set,())),bool) :- _type(T1).
operator_declare_variadic(set_make,T,set,1) :- _type(T).
operator_declare(diff,(set,(set,())),set).
operator_declare_variadic((union;inter),T,set,1) :- _type(T).
operator_declare((eq;neq),(set,(set,())),bool).
operator_declare(subset,(set,(set,())),bool).
operator_declare(set_fold,(function((TSET,(TACC,())),TACC),(set,(TACC,()))),TACC) :- _type(TSET), _type(TACC).

%%%%%%%%%%%%%%%%% string
operator_declare(length,(string,()),int).
operator_declare(concat,(string,(string,())),string).

%%%%%%%%%%%%%%%%% type
operator_declare(type_get,(T,()),type) :- _type(T).
