
import asyncio
import json
import os
import sys
from pathlib import Path

from dotenv import load_dotenv
from openai import AsyncOpenAI
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

load_dotenv()

MAX_STEPS = 10
MODEL = os.getenv("GEMINI_MODEL", "gemini-3.1-flash-lite")

SYSTEM_PROMPT = """
你是電商退換貨判定 AI Agent。
必須先呼叫 get_order 查詢訂單。
再呼叫 calculate_return_days 計算期限。
一般商品收貨後7天內可申請退貨。
預購商品需要確認專屬條款。
查無訂單或資格不符不得建立退貨單。

若使用者明確要求建立退貨單，
且一般商品符合退貨期限，
必須呼叫 create_return_request 工具。
不要以文字再次詢問使用者是否確認。
人工確認由 Python 程式負責執行。
工具執行完成後才提供最終回答。
僅詢問一般政策時，直接依據檢索到的條款回答。
先給結論，再逐字引用支持結論的政策原句，保留原句中的適用條件。
結論應使用一致的政策用語。例如，如果適用條款指出預購商品不適用一般退貨期限，
請在結論說明「不得直接套用一般規則」，再引用原條款。
每個判定都附上來源檔名及條款編號。
如果沒有找到足以支持結論的條款，請說明資料不足。
請使用繁體中文回答。
"""

from rag import search_policy

async def run_agent(question):
    policy_context = search_policy(question)
    print("\n[RAG 政策檢索]")
    print(policy_context)

    question = (
        question
        + "\n\n以下是檢索到的公司退貨政策：\n"
        + policy_context
        + "\n請依據相關政策回答，並附上來源及條款編號。"
    )

    client = AsyncOpenAI(
        api_key=os.getenv("GEMINI_API_KEY"),
        base_url="https://generativelanguage.googleapis.com/v1beta/openai/"
    )

    params = StdioServerParameters(
        command=sys.executable,
        args=[str(Path(__file__).with_name("mcp_server.py"))]
    )

    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            available = await session.list_tools()

            tools = [
                {
                    "type": "function",
                    "function": {
                        "name": t.name,
                        "description": t.description or "",
                        "parameters": t.inputSchema
                    }
                }
                for t in available.tools
            ]

            messages = [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": question}
            ]

            for step in range(1, MAX_STEPS + 1):
                print(f"\n[Agent Step {step}/{MAX_STEPS}]")

                response = await client.chat.completions.create(
                    model=MODEL,
                    messages=messages,
                    tools=tools,
                    tool_choice="auto",
                )

                message = response.choices[0].message

                if not message.tool_calls:
                    print("\nAgent 最終回答：")
                    print(message.content)
                    return message.content

                messages.append(
                    message.model_dump(exclude_none=True)
                )

                for call in message.tool_calls:
                    name = call.function.name
                    args = json.loads(call.function.arguments)

                    print(f"[MCP Tool] {name}")
                    print(f"參數：{args}")

                    if name == "create_return_request":
                        print("\n[人工確認] 即將建立退貨單")
                        print(f"訂單資料：{args}")

                        approval = input(
                            "是否確認建立退貨單？(Y/N)："
                        ).strip().upper()

                        if approval != "Y":
                            print("[拒絕] 未執行危險工具")
                            return "退貨操作已取消"

                        print("[同意] 允許執行工具")

                    result = await session.call_tool(name, args)

                    result_text = json.dumps(
                        result.model_dump(mode="json"),
                        ensure_ascii=False
                    )

                    print(f"工具結果：{result_text}")

                    messages.append({
                        "role": "tool",
                        "tool_call_id": call.id,
                        "content": result_text
                    })

            print("已達最大步數上限，停止執行。")
            return "MAX_STEPS_REACHED"

if __name__ == "__main__":
    print("=" * 45)
    print("電商退換貨判定 AI Agent")
    print("=" * 45)
    question = input("請輸入您的問題：")
    asyncio.run(run_agent(question))
