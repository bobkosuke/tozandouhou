import subprocess
import urllib.request
import json
import sys
import os
import shutil

MODEL_NAME = "llama3:latest"
PROJECT_DIR = os.path.expanduser("~/Documents/hp-projects/tozandouhou")
NEWS_FILE = os.path.join(PROJECT_DIR, "news.qd")

def ask_ollama(prompt):
    url = "http://localhost:11434/api/generate"
    data = {
        "model": MODEL_NAME,
        "prompt": prompt,
        "stream": False
    }
    req = urllib.request.Request(
        url,
        data=json.dumps(data).encode("utf-8"),
        headers={"Content-Type": "application/json"}
    )
    with urllib.request.urlopen(req) as response:
        result = json.loads(response.read().decode("utf-8"))
        return result["response"].strip()

def build_and_deploy():
    os.chdir(PROJECT_DIR)
    print("QuarkdownでHTMLをビルド中...")
    subprocess.run(["quarkdown", "c", "index.qd", "-o", "docs"], check=True)

    src = os.path.join(PROJECT_DIR, "docs", "登山道法研究会", "index.html")
    dst = os.path.join(PROJECT_DIR, "docs", "index.html")
    if os.path.exists(src):
        shutil.copy2(src, dst)

    print("GitHubへプッシュ中...")
    subprocess.run(["git", "add", "news.qd", "docs/"], check=True)
    subprocess.run(["git", "commit", "-m", "ニュースをOllamaで自動更新"], check=True)
    subprocess.run(["git", "push"], check=True)
    print("完了しました！1〜2分後にGitHub Pagesへ反映されます。")

def main():
    if len(sys.argv) < 2:
        print('使い方: python3 update_news.py "追加したいニュースの内容"')
        sys.exit(1)

    instruction = sys.argv[1]

    with open(NEWS_FILE, "r", encoding="utf-8") as f:
        current_news = f.read().strip()

    prompt = f"""あなたは登山道法研究会のホームページ管理アシスタントです。
以下の現在のニュース一覧（Markdown箇条書き）に対して、ユーザーの指示を反映した新しいニュース一覧だけを出力してください。

【ルール】
1. 新しいニュースが上になるように配置すること。
2. 最大10件までとし、11件目以降の古いものは削除すること。
3. フォーマットは必ず `- **YYYY-MM-DD**：内容` の形式にすること。
4. 挨拶や解説などの余計な文章は一切出力せず、箇条書きのリストのみを出力すること。

【現在のニュース一覧】
{current_news}

【ユーザーの指示】
{instruction}
"""

    print("Ollamaでニュース記事を生成中...")
    new_news = ask_ollama(prompt)

    lines = [line for line in new_news.splitlines() if line.strip().startswith("- ")]
    if not lines:
        print("エラー: Ollamaの出力形式が正しくありませんでした。出力内容:\n", new_news)
        sys.exit(1)

    lines = lines[:10]
    final_content = "\n".join(lines) + "\n"

    with open(NEWS_FILE, "w", encoding="utf-8") as f:
        f.write(final_content)

    print("\n--- 更新後の news.qd ---")
    print(final_content)
    print("------------------------\n")

    build_and_deploy()

if __name__ == "__main__":
    main()
