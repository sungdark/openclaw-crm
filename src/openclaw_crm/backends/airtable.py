from __future__ import annotations

import os
import json
from typing import Any
from dataclasses import dataclass

try:
    from pyairtable import Api, Table
    PYAIRTABLE_AVAILABLE = True
except ImportError:
    PYAIRTABLE_AVAILABLE = False

from openclaw_crm.sheets import SheetsBackend, SheetResult


@dataclass
class AirtableBackend(SheetsBackend):
    """
    Airtable backend for openclaw-crm.
    Uses pyairtable library to interact with Airtable API.
    
    Environment variables required:
    - AIRTABLE_API_KEY: Your Airtable personal access token
    - AIRTABLE_BASE_ID: Your Airtable base ID
    
    Or pass directly to constructor.
    """
    api_key: str | None = None
    base_id: str | None = None
    
    def __post_init__(self):
        self.api_key = self.api_key or os.getenv("AIRTABLE_API_KEY")
        self.base_id = self.base_id or os.getenv("AIRTABLE_BASE_ID")
        
        if not PYAIRTABLE_AVAILABLE:
            raise ImportError(
                "pyairtable is required for Airtable backend. "
                "Install with: pip install pyairtable"
            )
        
        if not self.api_key:
            raise ValueError("AIRTABLE_API_KEY environment variable not set")
        
        if not self.base_id:
            raise ValueError("AIRTABLE_BASE_ID environment variable not set")
        
        self.api = Api(self.api_key)
        self.base = self.api.base(self.base_id)
    
    def _get_table(self, table_name: str) -> Table:
        """Get Airtable table instance by name."""
        return self.base.table(table_name)
    
    def read(self, spreadsheet_id: str, range_: str) -> SheetResult:
        """
        Read records from Airtable.
        range_ format: "Table Name" or "Table Name!View Name"
        """
        try:
            # Parse range to get table and view
            if "!" in range_:
                table_name, view_name = range_.split("!", 1)
                table_name = table_name.strip("'\"")
                view_name = view_name.strip("'\"")
            else:
                table_name = range_.strip("'\"")
                view_name = None
            
            table = self._get_table(table_name)
            
            # Fetch records
            records = []
            if view_name:
                for record in table.iterate(view=view_name):
                    records.append({
                        "id": record["id"],
                        "fields": record["fields"],
                        "createdTime": record["createdTime"]
                    })
            else:
                for record in table.iterate():
                    records.append({
                        "id": record["id"],
                        "fields": record["fields"],
                        "createdTime": record["createdTime"]
                    })
            
            return SheetResult(
                success=True,
                data={"records": records}
            )
        except Exception as e:
            return SheetResult(
                success=False,
                data=None,
                error=f"Airtable read error: {str(e)}"
            )
    
    def append(self, spreadsheet_id: str, range_: str, values: list[list[str]]) -> SheetResult:
        """
        Append records to Airtable.
        values should be a list of lists where the first row is field names,
        and subsequent rows are values.
        """
        try:
            table_name = range_.strip("'\"")
            table = self._get_table(table_name)
            
            if not values:
                return SheetResult(
                    success=False,
                    data=None,
                    error="No values provided to append"
                )
            
            # First row is headers, rest are values
            headers = values[0]
            records = []
            
            for row in values[1:]:
                fields = {}
                for i, header in enumerate(headers):
                    if i < len(row):
                        fields[header] = row[i]
                if fields:
                    records.append(fields)
            
            if not records:
                return SheetResult(
                    success=False,
                    data=None,
                    error="No valid records to append"
                )
            
            # Batch create records (Airtable API limit 10 per request)
            created_records = []
            for i in range(0, len(records), 10):
                batch = records[i:i+10]
                response = table.batch_create(batch)
                created_records.extend([
                    {
                        "id": rec["id"],
                        "fields": rec["fields"],
                        "createdTime": rec["createdTime"]
                    }
                    for rec in response
                ])
            
            return SheetResult(
                success=True,
                data={"created_records": created_records}
            )
        except Exception as e:
            return SheetResult(
                success=False,
                data=None,
                error=f"Airtable append error: {str(e)}"
            )
    
    def update(self, spreadsheet_id: str, range_: str, values: list[list[str]]) -> SheetResult:
        """
        Update records in Airtable.
        values should be a list of lists where:
        - First row is headers (must include "id" field)
        - Subsequent rows are values with record ID and fields to update
        """
        try:
            table_name = range_.strip("'\"")
            table = self._get_table(table_name)
            
            if not values:
                return SheetResult(
                    success=False,
                    data=None,
                    error="No values provided to update"
                )
            
            headers = values[0]
            if "id" not in headers:
                return SheetResult(
                    success=False,
                    data=None,
                    error="Update requires 'id' column in values"
                )
            
            id_index = headers.index("id")
            updates = []
            
            for row in values[1:]:
                if len(row) <= id_index or not row[id_index]:
                    continue
                
                record_id = row[id_index]
                fields = {}
                
                for i, header in enumerate(headers):
                    if header == "id":
                        continue
                    if i < len(row):
                        fields[header] = row[i]
                
                if fields:
                    updates.append({
                        "id": record_id,
                        "fields": fields
                    })
            
            if not updates:
                return SheetResult(
                    success=False,
                    data=None,
                    error="No valid updates to apply"
                )
            
            # Batch update records (Airtable API limit 10 per request)
            updated_records = []
            for i in range(0, len(updates), 10):
                batch = updates[i:i+10]
                response = table.batch_update(batch)
                updated_records.extend([
                    {
                        "id": rec["id"],
                        "fields": rec["fields"],
                        "createdTime": rec["createdTime"]
                    }
                    for rec in response
                ])
            
            return SheetResult(
                success=True,
                data={"updated_records": updated_records}
            )
        except Exception as e:
            return SheetResult(
                success=False,
                data=None,
                error=f"Airtable update error: {str(e)}"
            )
