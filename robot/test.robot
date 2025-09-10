*** Settings ***
Library           DataDriver
Test Template     Login Test

*** Test Cases ***
# The test cases will be dynamically created based on the JSON file.
# No need to define individual test cases here.

*** Keywords ***
Login Test
    [Arguments]    ${Username}    ${Password}
    Log To Console    Logging in with username: ${Username} and password: ${Password}
    # Add your actual test logic here, e.g., interacting with the system under test.

*** Variables ***
# Specify the path to your JSON file.
${TEST DATA FILE}    ../test_data.json