#!/bin/bash
set -e

REPO_URL="https://github.com/maruchiyo-yamaokaya/kobai-monthly-report-generator.git"

# .appフォルダが無ければ初回セットアップ
if [ ! -d ".app" ]; then
    echo "=== 初回セットアップを実行しています ==="
    echo

    echo "GitHubリポジトリをcloneしています..."
    if ! git clone "$REPO_URL" .app; then
        echo
        echo "エラー: git cloneに失敗しました。"
        echo "Git がインストールされているか、リポジトリURLが正しいか確認してください。"
        exit 1
    fi

    echo "依存関係をインストールしています..."
    if ! uv sync --project .app; then
        echo
        echo "エラー: uv syncに失敗しました。"
        echo "uv がインストールされているか確認してください。"
        exit 1
    fi

    echo
    echo "=== セットアップ完了 ==="
    echo
else
    # 2回目以降: 最新版に更新
    echo "=== 最新版を確認しています ==="
    if ! git -C .app pull; then
        echo
        echo "警告: 更新の取得に失敗しました。前回のバージョンで実行します。"
    fi
    uv sync --project .app --quiet
    echo
fi

uv run --project .app python .app/main.py
