#!/usr/bin/env python3
"""
Example usage of Airtable backend for openclaw-crm.

1. Install dependencies: pip install openclaw-crm pyairtable
2. Set environment variables:
   export AIRTABLE_API_KEY="your_personal_access_token"
   export AIRTABLE_BASE_ID="your_base_id"
3. Run this example.
"""

import os
from openclaw_crm.sheets import set_backend, read_sheet, append_sheet, update_sheet
from openclaw_crm.backends.airtable import AirtableBackend

# Initialize Airtable backend
airtable_backend = AirtableBackend(
    api_key=os.getenv("AIRTABLE_API_KEY"),
    base_id=os.getenv("AIRTABLE_BASE_ID")
)

# Set as the default backend
set_backend(airtable_backend)

# Example 1: Read all records from "Pipeline" table
print("Reading Pipeline records...")
result = read_sheet("", "Pipeline")
if result.success:
    print(f"Found {len(result.data['records'])} records")
    for record in result.data['records'][:3]:  # Show first 3
        print(f"  - {record['fields'].get('Client', 'Unnamed')}: {record['fields'].get('Budget', '0')}")
else:
    print(f"Error: {result.error}")

# Example 2: Append a new deal
print("\nAppending new deal...")
append_result = append_sheet(
    "", 
    "Pipeline",
    [
        ["Client", "Budget", "Stage", "Source"],
        ["Test Corp", "5000", "lead", "referral"]
    ]
)
if append_result.success:
    new_record = append_result.data['created_records'][0]
    print(f"Created record: {new_record['id']}")
    record_id = new_record['id']
else:
    print(f"Error: {append_result.error}")
    record_id = None

# Example 3: Update an existing record
if record_id:
    print("\nUpdating deal stage...")
    update_result = update_sheet(
        "",
        "Pipeline",
        [
            ["id", "Stage"],
            [record_id, "qualifying"]
        ]
    )
    if update_result.success:
        print(f"Updated record: {update_result.data['updated_records'][0]['id']}")
    else:
        print(f"Error: {update_result.error}")
