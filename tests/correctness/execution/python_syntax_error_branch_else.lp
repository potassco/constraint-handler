execution_declare(branch_else,
    if(val(bool,true),
        assign("result",val(int,7)),
        statement_python("result = 1 +")),
    (),
    ("result",())).
