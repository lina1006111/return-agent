import json
from pathlib import Path
from uuid import uuid4
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("Return Agent")
BASE = Path(__file__).resolve().parent

@mcp.tool()
def get_order(order_id: str) -> dict:
    """依照訂單編號查詢訂單"""
    orders = json.loads(
        (BASE / "data/orders.json").read_text(encoding="utf-8")
    )
    for order in orders:
        if order["order_id"] == order_id:
            return order
    return {"error": "查無訂單"}

@mcp.tool()
def calculate_return_days(order_id: str) -> dict:
    """計算一般商品剩餘退貨天數"""
    order = get_order(order_id)
    if "error" in order:
        return order
    days = order["days_since_received"]
    return {
        "days_since_received": days,
        "general_days_remaining": max(0, 7 - days),
        "within_general_period": 0 <= days <= 7,
        "note": "一般期限不代表最終退貨資格"
    }

@mcp.tool()
def create_return_request(order_id: str) -> dict:
    """建立模擬退貨單，Agent 必須先取得人工確認"""
    order = get_order(order_id)
    if "error" in order:
        return order
    record = {
        "return_id": "R-" + uuid4().hex[:8],
        "order_id": order_id,
        "status": "待人工審核"
    }
    with (BASE / "data/returns.jsonl").open(
        "a", encoding="utf-8"
    ) as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")
    return record

if __name__ == "__main__":
    mcp.run(transport="stdio")
