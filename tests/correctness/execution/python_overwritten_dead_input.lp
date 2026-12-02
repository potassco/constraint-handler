phase_request(type_check,true).

execution_declare(dead_python_tmp,
    seq2(
        statement_python("tmp = object()"),
        statement_python("tmp = 0\ny = tmp + 1")
    ),
    (),
    ("y",())).
