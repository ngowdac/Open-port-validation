
OPEN PORT CONNECTIVITY VALIDATION AUTOMATION
EXECUTION GUIDE

Important:
The Open Port Configuration file must follow the standard template format and contain the required "ACLs" and "Nodes" worksheets with the expected column structure. Modifying worksheet names or column headers is not supported.


PREREQUISITES
-------------------------------------------------------------
1. Python 3.13 or above must be installed.
2. Required Python packages must be installed:

   pip download -r requirements.txt -d wheels/windows --python-version 3.13 --platform win_amd64 --only-binary=:all:

3. Ensure network connectivity exists between the execution
   system and all source servers.

4. Ensure SSH access is available to all source servers.

5. Ensure the osi_checkport utility is available on the
   source servers.

6. Update server connection details in servers.csv.

=============================================================
FOLDER STRUCTURE
=============================================================

OpenPortValidation/
|
|-- open_port_main.py
|-- setup_and_run.py
|-- servers.csv
|-- requirements.txt
|
|-- input/
|
|-- output/
|
|-- wheels/

=============================================================
STEP 1 - PLACE INPUT FILE
=============================================================

Copy the Open Port Configuration Excel workbook provided by
the customer into the input folder.

Example:

input/
└── open_port_configuration.xlsx

NOTE:
- File can have any name.
- Only one Excel file should be present in the input folder.
- Supported format: .xlsx

=============================================================
STEP 2 - VERIFY SERVER INVENTORY
=============================================================

Update servers.csv with the required server details.

Mandatory columns:

node_name
ip
username
password
target_user
root_pass
os

Example:

APP01,10.10.10.10,user1,password1,oracle,rootpwd,linux

=============================================================
STEP 3 - EXECUTE THE AUTOMATION
=============================================================

WINDOWS:

python setup_and_run.py

LINUX:

python setup_and_run.py

=============================================================
STEP 4 - AUTOMATION PROCESSING
=============================================================

The script performs the following actions automatically:

1. Detects the uploaded Excel workbook.
2. Reads Nodes worksheet.
3. Reads ACLs worksheet.
4. Loads server inventory from servers.csv.
5. Resolves source and destination node groups.
6. Generates all source-to-destination combinations.
7. Establishes SSH connection to source servers.
8. Switches to the configured target user.
9. Executes:

   osi_checkport <destination_host> <port>

10. Analyzes command response.
11. Determines connectivity status.
12. Generates CSV report.

=============================================================
STEP 5 - REVIEW OUTPUT REPORTS
=============================================================

Generated reports are available in:

output/

Example:

output/
├── connectivity_report_latest.csv
├── connectivity_report_20260819_103000.csv
├── connectivity_report_20260818_143500.csv
├── connectivity_report_20260817_112000.csv
└── connectivity_report_20260816_091500.csv

=============================================================
REPORT STATUS DEFINITIONS
=============================================================

OPEN
-------------------------------------------------------------
Connectivity validation successful.

Example:

CheckResult = PASS
Status      = OPEN

-------------------------------------------------------------

BLOCKED
-------------------------------------------------------------
Destination host/port is not reachable.

Example:

CheckResult = FAIL
Status      = BLOCKED

-------------------------------------------------------------

SERVER_NOT_FOUND
-------------------------------------------------------------
Source host does not exist in servers.csv.

Example:

CheckResult = APP01 not found in servers.csv

Status = SERVER_NOT_FOUND

-------------------------------------------------------------

LOGIN_FAILED
-------------------------------------------------------------
Authentication failed due to invalid credentials.

Example:

CheckResult = Credential validation failed

Status = LOGIN_FAILED

-------------------------------------------------------------

CONNECTION_FAILED
-------------------------------------------------------------
Unable to establish SSH session to source server.

Example:

CheckResult = Unable to login to source server

Status = CONNECTION_FAILED

-------------------------------------------------------------

ERROR
-------------------------------------------------------------
Unexpected execution error.

Example:

CheckResult =
Error during execution

Status =
ERROR

=============================================================
REPORT COLUMNS
=============================================================

Source
Destination
Protocol
Port
Purpose
CheckResult
Status

=============================================================
REPORT RETENTION POLICY
=============================================================

1. Latest report is always maintained:

   connectivity_report_latest.csv

2. Last 4 historical reports are retained.

3. Older reports are automatically deleted during
   subsequent executions.

=============================================================
SAMPLE EXECUTION FLOW
=============================================================

ACL Entry:

Source      : APP01
Destination : DB01
Protocol    : TCP
Port        : 1521

Automation Flow:

1. SSH Login to APP01
2. Switch to target user
3. Execute:

   osi_checkport DB01 1521

4. Parse response
5. Determine status
6. Write result to CSV report

Example Output:

Source,Destination,Protocol,Port,CheckResult,Status
APP01,DB01,TCP,1521,PASS,OPEN

=============================================================
END OF DOCUMENT
=============================================================
