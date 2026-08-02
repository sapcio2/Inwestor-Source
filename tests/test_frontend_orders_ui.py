from __future__ import annotations

import unittest

from fastapi.testclient import TestClient

from app.backend.application import create_app
from app.backend.config import BackendSettings


class FakeAPI:
    def close(self):
        pass


class FrontendOrdersUiTests(unittest.TestCase):
    def setUp(self):
        self.app = create_app(
            settings=BackendSettings(auth_required=False),
            api_factory=FakeAPI,
            initialize_runtime=False,
        )

    def test_orders_module_is_available(self):
        with TestClient(self.app) as client:
            response = client.get("/static/orders.js")
        self.assertEqual(response.status_code, 200)
        self.assertIn("class OrdersView", response.text)
        self.assertIn("[data-orders-sort]", response.text)
        self.assertIn("orders-status-filter", response.text)
        self.assertIn("order-status-${status.toLowerCase()}", response.text)

    def test_api_exports_orders_request(self):
        with TestClient(self.app) as client:
            response = client.get("/static/api.js")
        self.assertEqual(response.status_code, 200)
        self.assertIn("function getOrders()", response.text)
        self.assertIn('requestJson("/api/v1/orders")', response.text)
        self.assertIn("getOrders,", response.text)

    def test_app_loads_and_renders_orders(self):
        with TestClient(self.app) as client:
            response = client.get("/static/app.js")
        self.assertEqual(response.status_code, 200)
        self.assertIn('from "./orders.js"', response.text)
        self.assertIn("const ordersView = new OrdersView(document)", response.text)
        self.assertIn('["ordersData", getOrders()]', response.text)
        self.assertIn("ordersView.setData(state.ordersData)", response.text)
        self.assertIn("ordersView,", response.text)

    def test_index_contains_orders_view_filters_and_table(self):
        with TestClient(self.app) as client:
            response = client.get("/")
        self.assertEqual(response.status_code, 200)
        for marker in (
            'data-view-target="orders-view"',
            'id="orders-view"',
            'id="orders-search"',
            'id="orders-status-filter"',
            'id="orders-account-filter"',
            'id="orders-side-filter"',
            'id="orders-items-body"',
            'data-orders-sort="created_at"',
            'id="orders-reserved-total"',
        ):
            self.assertIn(marker, response.text)

    def test_styles_include_orders_layout(self):
        with TestClient(self.app) as client:
            response = client.get("/static/styles.css")
        self.assertEqual(response.status_code, 200)
        self.assertIn(".orders-summary-grid", response.text)
        self.assertIn(".orders-toolbar", response.text)
        self.assertIn(".orders-table", response.text)
        self.assertIn(".order-status-active", response.text)
        self.assertIn(".order-side-buy", response.text)
