from __future__ import annotations
from dataclasses import dataclass
import unittest
from fastapi.testclient import TestClient
from app.backend.application import create_app
from app.backend.config import BackendSettings

@dataclass
class Task:
    task_id: str
    name: str
    status: str
    created_at: str = ""
    started_at: str = ""
    finished_at: str = ""
    error: str = ""

class FakeTaskQueue:
    def list_records(self, limit=25):
        return [Task("1","Import","RUNNING"),Task("2","Scan","SUCCESS"),Task("3","Backup","FAILED",error="boom")][:limit]

class FakeAPI:
    def health(self): return {"database":"OK","schema_version":405,"plugins":7}
    def order_list(self, **filters):
        return {"total":3,"active_count":1,"reserved_total":1250.0,
                "items":[{"id":1,"status":"ACTIVE"},{"id":2,"status":"EXECUTED"},{"id":3,"status":"CANCELLED"}]}
    def close(self): pass

class WebDashboardSummaryTests(unittest.TestCase):
    def setUp(self):
        self.app=create_app(settings=BackendSettings(auth_required=False),api_factory=FakeAPI,initialize_runtime=False)
        self.app.state.task_queue=FakeTaskQueue()
    def test_summary_aggregates_backend_state(self):
        with TestClient(self.app) as client:
            response=client.get("/api/v1/dashboard/summary")
        self.assertEqual(response.status_code,200)
        data=response.json()
        self.assertEqual(data["backend"]["database"],"OK")
        self.assertEqual(data["websocket"]["connections"],0)
        self.assertEqual(data["tasks"]["running"],1)
        self.assertEqual(data["orders"]["executed"],1)
        self.assertEqual(data["orders"]["reserved_total"],1250.0)
    def test_summary_is_in_openapi(self):
        operation=self.app.openapi()["paths"]["/api/v1/dashboard/summary"]["get"]
        self.assertEqual(operation["operationId"],"dashboard.web_summary")
