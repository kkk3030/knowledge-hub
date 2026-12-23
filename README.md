# [Knowledge Hub](https://kkk3030.github.io/knowledge-hub/)

技術記事や公式発表を新着順に読める日本語ポータルです。キーワード、カテゴリ、配信元、タグを組み合わせて検索できます。タイトルを選ぶと原文が開きます。

## 更新と公開

[GitHub Actions](https://github.com/kkk3030/knowledge-hub/actions/workflows/collect.yml) で毎時7分・37分に収集を予定しています。実行時刻は混雑などで遅れる場合があります。main へのコード更新と Run workflow でも実行できます。Pages の Source は GitHub Actions を指定します。

公開日時が分かる記事は直近72時間、日時不明の記事は末尾に表示します。各配信元の先頭50件から重複を除き、最大300件を掲載します。本文は転載しません。取得失敗時は成功分だけを掲載し、失敗した配信元を表示します。全件失敗または記事が0件の場合は公開を停止して前回の内容を維持します。

## 開発

Python 3.12 と curl 8.4 以降を使います。リポジトリ直下で次を実行してください。

```sh
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python -m unittest
python main.py
python -m http.server 8000 --directory dist
```

http://localhost:8000/ で確認できます。APIキーやデータベースは不要です。

[配信元設定](config/sources.json) の url に公開RSS・AtomのHTTPS URL、または repository に GitHub の owner/repo を指定します。追加時は利用条件を確認してください。リダイレクトは追跡しません。enabled を false にすると収集を停止します。

[システム要件定義書 v0.1](docs/requirements.md)
