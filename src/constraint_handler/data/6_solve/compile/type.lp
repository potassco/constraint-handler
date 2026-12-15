_computedIdx(E,val(type,T)) :- _computeIdx(E,type_get), _computeIdx(E,0,val(T,V)).
_computedIdx(E,val(type,T)) :- _computeIdx(E,type_get), _computeIdx(E,0,ref(T,V)).
_computedIdx(E,val(type,set)) :- _computeIdx(E,type_get), _computeIdx(E,0,set).
