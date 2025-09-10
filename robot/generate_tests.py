import json

with open('tests.json') as f:
    tests = json.load(f)

with open('generated_tests.robot', 'w') as f:
    f.write("*** Settings ***\nLibrary    MyLibrary.py\n\n*** Test Cases ***\n")
    for test in tests:
        f.write(f"{test['test_name']}\n")
        args = "    ".join(str(arg) for arg in test['args'])
        f.write(f"    ${'result'}=    {test['keyword']}    {args}\n")
        f.write(f"    Should Be Equal    ${'result'}    {test['expected']}\n\n")

print("generated_tests.robot created!")
