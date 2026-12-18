
import argparse
import json
import asyncio
import re
from pathlib import Path
from agent import run_agent

BASE = Path(__file__).resolve().parent


def normalize(text):
    return re.sub(r"\s+", "", str(text))


async def evaluate(output):
    questions = json.loads(
        (BASE / "data/evaluation.json").read_text(
            encoding="utf-8"
        )
    )

    correct = 0
    results = []

    for item in questions:
        print(f"\n===== 第 {item['id']} 題 =====")

        try:
            answer = await run_agent(
                item["question"]
                + " 僅回答政策問題，不要建立退貨單。"
            )

            answer = str(answer)

            answer_ok = (
                normalize(item["expected"])
                in normalize(answer)
            )

            source_ok = item["source"] in answer

            passed = answer_ok and source_ok

        except Exception as e:
            answer = str(e)
            passed = False

        if passed:
            correct += 1

        results.append({
            "id": item["id"],
            "question": item["question"],
            "expected": item["expected"],
            "source": item["source"],
            "answer": answer,
            "passed": passed
        })

        print("評估結果：", "PASS" if passed else "FAIL")

        await asyncio.sleep(5)

    accuracy = correct / len(questions) * 100

    print("\n========== 評估結果 ==========")
    print(f"總題數：{len(questions)}")
    print(f"正確題數：{correct}")
    print(f"正確率：{accuracy:.1f}%")

    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps({
            "accuracy": accuracy,
            "results": results
        }, ensure_ascii=False, indent=2),
        encoding="utf-8"
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output", type=Path, default=BASE / "docs/evidence/eval_after.json"
    )
    args = parser.parse_args()
    asyncio.run(evaluate(args.output))
