"""Wybrane duże spółki technologiczne notowane w USA."""

from app.data.watchlist_groups.models import (
    GroupCompany,
    GroupDefinition,
)


TECHNOLOGY = GroupDefinition(
    name="Technology",
    companies=(
        GroupCompany("AAPL", "Apple", "USA", "USD"),
        GroupCompany("MSFT", "Microsoft", "USA", "USD"),
        GroupCompany("NVDA", "NVIDIA", "USA", "USD"),
        GroupCompany("AVGO", "Broadcom", "USA", "USD"),
        GroupCompany("ORCL", "Oracle", "USA", "USD"),
        GroupCompany("CRM", "Salesforce", "USA", "USD"),
        GroupCompany("ADBE", "Adobe", "USA", "USD"),
        GroupCompany("AMD", "Advanced Micro Devices", "USA", "USD"),
        GroupCompany("QCOM", "Qualcomm", "USA", "USD"),
        GroupCompany("TXN", "Texas Instruments", "USA", "USD"),
        GroupCompany("CSCO", "Cisco Systems", "USA", "USD"),
        GroupCompany("IBM", "IBM", "USA", "USD"),
        GroupCompany("INTC", "Intel", "USA", "USD"),
        GroupCompany("AMAT", "Applied Materials", "USA", "USD"),
        GroupCompany("MU", "Micron Technology", "USA", "USD"),
        GroupCompany("NOW", "ServiceNow", "USA", "USD"),
        GroupCompany("PANW", "Palo Alto Networks", "USA", "USD"),
        GroupCompany("PLTR", "Palantir Technologies", "USA", "USD"),
        GroupCompany("CRWD", "CrowdStrike", "USA", "USD"),
        GroupCompany("INTU", "Intuit", "USA", "USD"),
    ),
)
