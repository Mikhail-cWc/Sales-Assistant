from .synthetic_dataset import SyntheticDataset


class _SyntheticBase:
    @property
    def source(self) -> str:
        return "synthetic"


class SyntheticNewsProvider(_SyntheticBase):
    async def fetch_seller_news_data(self, from_date: str) -> dict:
        return SyntheticDataset.seller_news(from_date)


class SyntheticContentProvider(_SyntheticBase):
    async def load_all_cards(self, limit: int = 100) -> list[dict]:
        _ = limit
        return SyntheticDataset.cards()


class SyntheticAnalyticsProvider(_SyntheticBase):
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
    ) -> dict:
        _ = (selected_period, past_period, brand_names, subject_ids, tag_ids, order_by)
        return SyntheticDataset.funnel_products(nm_ids=nm_ids, limit=limit, offset=offset)

    async def get_sales_funnel_products_history(
        self,
        selected_period: dict[str, str],
        nm_ids: list[int],
        aggregation_level: str = "day",
    ) -> dict:
        _ = (selected_period, aggregation_level)
        return SyntheticDataset.funnel_history(nm_ids=nm_ids)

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
    ) -> dict:
        _ = (current_period, past_period, subject_ids, brand_names, tag_ids, order_by)
        return SyntheticDataset.search_report(nm_ids=nm_ids, limit=limit, offset=offset)

    async def get_search_report_product_search_texts(
        self,
        nm_id: int,
        current_period: dict[str, str],
        limit: int = 20,
        offset: int = 0,
    ) -> dict:
        _ = current_period
        return SyntheticDataset.search_texts(nm_id=nm_id, limit=limit, offset=offset)

    async def get_search_report_product_orders(
        self,
        nm_id: int,
        search_texts: list[str],
        current_period: dict[str, str],
        limit: int = 20,
        offset: int = 0,
    ) -> dict:
        _ = current_period
        return SyntheticDataset.search_orders(
            nm_id=nm_id,
            search_texts=search_texts,
            limit=limit,
            offset=offset,
        )

    async def get_stocks_products(
        self,
        current_period: dict[str, str],
        nm_ids: list[int] | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> dict:
        _ = current_period
        return SyntheticDataset.stocks(nm_ids=nm_ids, limit=limit, offset=offset)

    async def create_warehouse_remains_task(self, date_from: str | None = None) -> str:
        _ = date_from
        return "synthetic-task-1"

    async def get_warehouse_remains_task_status(self, task_id: str) -> str:
        _ = task_id
        return "done"

    async def get_product_events_calendar(
        self,
        nm_id: int,
        start_date: str | None = None,
        end_date: str | None = None,
    ) -> dict:
        return SyntheticDataset.product_events_calendar(
            nm_id=nm_id,
            start_date=start_date,
            end_date=end_date,
        )

    async def get_warehouse_remains_task_download(self, task_id: str) -> bytes:
        _ = task_id
        rows = SyntheticDataset.warehouse_rows()
        lines = ["nmId,warehouseName,quantity,inWayToClient,inWayFromClient"]
        for row in rows:
            lines.append(
                ",".join(
                    [
                        row["nmId"],
                        row["warehouseName"],
                        row["quantity"],
                        row["inWayToClient"],
                        row["inWayFromClient"],
                    ]
                )
            )
        return ("\ufeff" + "\r\n".join(lines) + "\r\n").encode("utf-8")
