import ast
import os

files = [
    'api/app.py',
    'api/model_loader.py',
    'src/training/train_nhanes_2007_2018.py',
    'src/ingestion/build_nhanes_cohort.py',
]

for f in files:
    path = os.path.join('C:/Users/Lalit/OneDrive/Desktop/TY/EDI/Project/Corvus/Corvus', f)
    try:
        with open(path, 'r', encoding='utf-8') as fh:
            tree = ast.parse(fh.read())
        funcs = [n for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))]
        untyped = []
        for func in funcs:
            has_return = func.returns is not None
            args_typed = all(arg.annotation for arg in func.args.args if arg.arg != 'self')
            if not has_return or not args_typed:
                untyped.append(func.name)
        if untyped:
            print(f'{f}: {len(untyped)} functions without type hints: {untyped[:5]}')
    except Exception as e:
        print(f'{f}: ERROR - {e}')