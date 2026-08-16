from __future__ import annotations

import unittest
from pathlib import Path

from fastapi import FastAPI

from app.backend.routes.portfolio import router


class WebPortfolioPerformanceOpenAPIRC1160aFix1Tests(unittest.TestCase):
    def test_route_uses_canonical_current_identity_dependency(self):
        source = Path("app/backend/routes/portfolio.py").read_text(
            encoding="utf-8"
        )
        self.assertIn(
            "identity: Annotated[CurrentIdentity, Depends(get_current_identity)]",
            source,
        )
        self.assertNotIn(
            "identity: Annotated[AuthenticatedIdentity, Depends(authenticated_user)]",
            source,
        )

    def test_openapi_can_be_generated(self):
        app = FastAPI()
        app.include_router(router)
        schema = app.openapi()
        self.assertIn("openapi", schema)

    def test_performance_operation_is_present_in_openapi(self):
        app = FastAPI()
        app.include_router(router)
        schema = app.openapi()
        operation = schema["paths"]["/api/v1/portfolio/performance"]["get"]
        self.assertEqual(
            operation["operationId"],
            "portfolio.performance",
        )


if __name__ == "__main__":
    unittest.main()
