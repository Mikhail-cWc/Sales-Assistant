from typing import Any, Literal, Protocol

WBDataSource = Literal["prod", "synthetic"]


class SourceAwareProvider(Protocol):
    @property
    def source(self) -> WBDataSource: ...


class NewsProvider(SourceAwareProvider, Protocol):
    async def fetch_seller_news_data(self, from_date: str) -> dict[str, Any]: ...


class ContentProvider(SourceAwareProvider, Protocol):
    async def load_all_cards(self, limit: int = 100) -> list[dict[str, Any]]: ...


class AnalyticsProvider(SourceAwareProvider, Protocol):
    async def get_sales_funnel_products(
        self,
        selected_period: dict[str, str],
        past_period: dict[str, str] | None = None,
        nm_ids: list[int] | None = None,
        brand_names: list[str] | None = None,
        subject_ids: list[int] | None = None,
        tag_ids: list[int] | None = None,
        order_by: dict | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> dict[str, Any]: ...

    async def get_sales_funnel_products_history(
        self,
        selected_period: dict[str, str],
        nm_ids: list[int],
        aggregation_level: str = "day",
    ) -> dict[str, Any]: ...

    async def get_search_report(
        self,
        current_period: dict[str, str],
        past_period: dict[str, str] | None = None,
        nm_ids: list[int] | None = None,
        subject_ids: list[int] | None = None,
        brand_names: list[str] | None = None,
        tag_ids: list[int] | None = None,
        order_by: dict | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> dict[str, Any]: ...

    async def get_search_report_product_search_texts(
        self,
        nm_id: int,
        current_period: dict[str, str],
        limit: int = 20,
        offset: int = 0,
    ) -> dict[str, Any]: ...

    async def get_search_report_product_orders(
        self,
        nm_id: int,
        search_texts: list[str],
        current_period: dict[str, str],
        limit: int = 20,
        offset: int = 0,
    ) -> dict[str, Any]: ...

    async def get_stocks_products(
        self,
        current_period: dict[str, str],
        nm_ids: list[int] | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> dict[str, Any]: ...

    async def create_warehouse_remains_task(self, date_from: str | None = None) -> str: ...

    async def get_warehouse_remains_task_status(self, task_id: str) -> str: ...

    async def get_warehouse_remains_task_download(self, task_id: str) -> bytes: ...

    async def get_product_events_calendar(
        self,
        nm_id: int,
        start_date: str | None = None,
        end_date: str | None = None,
    ) -> dict[str, Any]: ...
