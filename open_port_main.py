import os
import shutil
import pandas as pd
import paramiko
import time
from itertools import product
from datetime import datetime

# ==========================================================
# FOLDERS
# ==========================================================

INPUT_FOLDER = "input"
OUTPUT_FOLDER = "output"

STANDARD_OPENPORT_FILE = "Open_Port_Configuration.xlsx"
SERVERS_FILE = "servers.csv"

os.makedirs(INPUT_FOLDER, exist_ok=True)
os.makedirs(OUTPUT_FOLDER, exist_ok=True)

# ==========================================================
# LOCATE CUSTOMER EXCEL FILE
# ==========================================================

excel_files = [

    f for f in os.listdir(INPUT_FOLDER)

    if (
        f.lower().endswith(".xlsx")
        and not f.startswith("~$")
    )
]

if not excel_files:

    raise Exception(
        f"No Excel file found inside {INPUT_FOLDER}"
    )

source_excel = os.path.join(
    INPUT_FOLDER,
    excel_files[0]
)

OPENPORT_FILE = os.path.join(
    INPUT_FOLDER,
    STANDARD_OPENPORT_FILE
)

if os.path.abspath(source_excel) != os.path.abspath(OPENPORT_FILE):

    shutil.copy2(
        source_excel,
        OPENPORT_FILE
    )

print(
    f"Using configuration file : {OPENPORT_FILE}"
)

# ==========================================================
# FIND HEADER ROW
# ==========================================================

def find_header_row(
    excel_file,
    sheet_name,
    search_text
):

    df = pd.read_excel(
        excel_file,
        sheet_name=sheet_name,
        header=None,
        dtype=str,
        engine="openpyxl"
    )

    for idx, row in df.iterrows():

        values = [

            str(v).strip().lower()

            for v in row.tolist()

            if pd.notna(v)

        ]

        if search_text.lower() in values:
            return idx

    raise Exception(
        f"Cannot locate header in sheet {sheet_name}"
    )

# ==========================================================
# LOAD SERVERS
# ==========================================================

print("=" * 80)
print("OPEN PORT VALIDATION")
print("=" * 80)

servers_df = pd.read_csv(SERVERS_FILE)

servers = {}

for _, row in servers_df.iterrows():

    servers[
        str(row["node_name"]).strip().upper()
    ] = {
        "ip": str(row["ip"]).strip(),
        "username": str(row["username"]).strip(),
        "password": str(row["password"]).strip(),
        "target_user": str(row["target_user"]).strip(),
        "root_pass": str(row["root_pass"]).strip(),
        "os": str(row["os"]).strip().lower()
    }

print(f"Loaded {len(servers)} servers")

# ==========================================================
# LOAD NODES SHEET
# ==========================================================

nodes_header = find_header_row(
    OPENPORT_FILE,
    "Nodes",
    "Nodes/Groups"
)

nodes_df = pd.read_excel(
    OPENPORT_FILE,
    sheet_name="Nodes",
    header=nodes_header,
    engine="openpyxl"
)

nodes_df.columns = (
    nodes_df.columns
    .astype(str)
    .str.strip()
)

group_mapping = {}

for _, row in nodes_df.iterrows():

    try:

        group_name = str(
            row["Nodes/Groups"]
        ).strip()

        members = str(
            row["IPs and/or defined nodes"]
        ).strip()

        if (
            group_name.lower() == "nan"
            or
            members.lower() == "nan"
        ):
            continue

        group_mapping[group_name.lower()] = [

            x.strip().upper()

            for x in members.split(",")

            if x.strip()

        ]

    except Exception:
        pass

print(f"Loaded {len(group_mapping)} groups")

# ==========================================================
# LOAD ACL SHEET
# ==========================================================

acl_header = find_header_row(
    OPENPORT_FILE,
    "ACLs",
    "Source"
)

acls_df = pd.read_excel(
    OPENPORT_FILE,
    sheet_name="ACLs",
    header=acl_header,
    engine="openpyxl"
)

acls_df.columns = (
    acls_df.columns
    .astype(str)
    .str.strip()
)

print("\nACL Columns:")
print(acls_df.columns.tolist())

# ==========================================================
# RESOLVE GROUPS
# ==========================================================

def resolve_nodes(name):

    name = str(name).strip()

    if name.lower() in group_mapping:
        return group_mapping[name.lower()]

    return [name.upper()]

# ==========================================================
# PARSE CHECK RESULT
# ==========================================================

def parse_osi_result(output):

    output = output.lower()

    success_patterns = [
        "response(1)",
        "response( 1 )",
        "responded"
    ]

    for pattern in success_patterns:

        if pattern in output:
            return "PASS"

    return "FAIL"

# ==========================================================
# SSH VALIDATION
# ==========================================================

def linux_check(
    server_info,
    destination,
    port
):

    ssh = None

    try:

        print(
            f"\nConnecting to "
            f"{server_info['ip']}"
        )

        ssh = paramiko.SSHClient()

        ssh.set_missing_host_key_policy(
            paramiko.AutoAddPolicy()
        )

        ssh.connect(
            hostname=server_info["ip"],
            username=server_info["username"],
            password=server_info["password"],
            timeout=30,
            banner_timeout=30,
            auth_timeout=30
        )

        shell = ssh.invoke_shell()

        time.sleep(3)

        while shell.recv_ready():
            shell.recv(65535)

        shell.send(
            f"sudo su - {server_info['target_user']}\n"
        )

        time.sleep(3)

        output = ""

        while shell.recv_ready():

            output += shell.recv(
                65535
            ).decode(errors="ignore")

        if "password" in output.lower():

            shell.send(
                server_info["root_pass"] + "\n"
            )

            time.sleep(3)

        shell.send("whoami\n")

        time.sleep(2)

        while shell.recv_ready():
            shell.recv(65535)

        command = (
            f"osi_checkport "
            f"{destination} "
            f"{port}"
        )

        print(f"Executing : {command}")

        shell.send(command + "\n")

        result = ""

        end_time = time.time() + 20

        while time.time() < end_time:

            if shell.recv_ready():

                result += shell.recv(
                    65535
                ).decode(errors="ignore")

            time.sleep(1)

        print(result)

        ssh.close()

        return parse_osi_result(result)

    except Exception as ex:

        error_msg = str(ex)

        print(
            f"ERROR : {error_msg}"
        )

        if (
            "Authentication failed" in error_msg
            or
            "AuthenticationException" in error_msg
            or
            "Authentication" in error_msg
        ):

            return "Credential validation failed"

        return "Unable to login to source server"

    finally:

        try:

            if ssh:
                ssh.close()

        except:
            pass

# ==========================================================
# EXECUTE CHECK
# ==========================================================

def execute_check(
    source_node,
    destination_node,
    port
):

    source_node = source_node.upper()

    if source_node not in servers:

        msg = (
            f"{source_node} not found in servers.csv"
        )

        print(msg)

        return msg

    return linux_check(
        servers[source_node],
        destination_node,
        port
    )

# ==========================================================
# STATUS
# ==========================================================

def determine_status(check_result):

    if check_result == "PASS":
        return "OPEN"

    if (
        "not found in servers.csv"
        in check_result
    ):
        return "SERVER_NOT_FOUND"

    if (
        check_result
        == "Credential validation failed"
    ):
        return "LOGIN_FAILED"

    if (
        check_result
        == "Unable to login to source server"
    ):
        return "CONNECTION_FAILED"

    if check_result == "FAIL":
        return "BLOCKED"

    return "ERROR"

# ==========================================================
# PROCESS ACLS
# ==========================================================

results = []

for _, row in acls_df.iterrows():

    try:

        source = str(
            row["Source"]
        ).strip()

        destination = str(
            row["Destination"]
        ).strip()

        protocol = str(
            row["Protocol"]
        ).strip()

        port = int(
            row["Port"]
        )

        purpose = str(
            row["Purpose"]
        ).strip()

        source_nodes = resolve_nodes(source)
        destination_nodes = resolve_nodes(destination)

        for src, dst in product(
            source_nodes,
            destination_nodes
        ):

            print("\n" + "=" * 80)
            print(
                f"Checking {src} -> {dst}:{port}"
            )
            print("=" * 80)

            check_result = execute_check(
                src,
                dst,
                port
            )

            status = determine_status(
                check_result
            )

            results.append({

                "Source": src,
                "Destination": dst,
                "Protocol": protocol,
                "Port": port,
                "Purpose": purpose,
                "CheckResult": check_result,
                "Status": status

            })

    except Exception as ex:

        print(
            f"Skipping row : {str(ex)}"
        )

# ==========================================================
# GENERATE REPORT
# ==========================================================

report_df = pd.DataFrame(results)

timestamp = datetime.now().strftime(
    "%Y%m%d_%H%M%S"
)

historical_file = os.path.join(
    OUTPUT_FOLDER,
    f"connectivity_report_{timestamp}.csv"
)

latest_file = os.path.join(
    OUTPUT_FOLDER,
    "connectivity_report_latest.csv"
)

report_df.to_csv(
    historical_file,
    index=False
)

report_df.to_csv(
    latest_file,
    index=False
)

# ==========================================================
# KEEP ONLY LAST 4 HISTORICAL REPORTS
# ==========================================================

history_files = [

    f for f in os.listdir(OUTPUT_FOLDER)

    if (
        f.startswith("connectivity_report_")
        and
        f.endswith(".csv")
        and
        "latest" not in f.lower()
    )
]

history_files.sort(reverse=True)

files_to_delete = history_files[4:]

for file_name in files_to_delete:

    try:

        os.remove(
            os.path.join(
                OUTPUT_FOLDER,
                file_name
            )
        )

        print(
            f"Deleted old report: {file_name}"
        )

    except Exception as ex:

        print(
            f"Unable to remove {file_name}: "
            f"{str(ex)}"
        )

# ==========================================================
# SUMMARY
# ==========================================================

print("\n" + "=" * 80)
print("REPORT GENERATED")
print(f"Latest Report : {latest_file}")
print(f"Archive Report: {historical_file}")
print("=" * 80)

if not report_df.empty:

    print("\nSUMMARY")

    print(
        report_df["Status"]
        .value_counts()
    )